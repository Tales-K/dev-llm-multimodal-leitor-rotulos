"""Leitor de rótulos de produtos (Trabalho Orientado), em Gradio Blocks.

A pessoa envia a foto de um rótulo (ou até 3 fotos do mesmo produto) e vê o que o sistema entendeu: os campos
extraídos, os avisos (vencido, alergênicos, leitura duvidosa) e o custo da chamada. Depois pode fazer perguntas
sobre o produto, por texto ou por voz, e a conversa lembra das perguntas anteriores.

Toda a lógica está em src/rotulos.py; esta tela só orquestra.

Como rodar, a partir da pasta raiz do projeto:
    python app/leitor_rotulos.py
e abra o endereço que aparecer no terminal (normalmente http://127.0.0.1:7860).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import gradio as gr  # noqa: E402
from pydantic import ValidationError  # noqa: E402

from src.audio import transcrever  # noqa: E402
from src.config import PASTA_DADOS, PROVEDORES  # noqa: E402
from src.contexto import eh_imagem  # noqa: E402
from src.rotulos import ler_rotulo, perguntar  # noqa: E402
from src.uso import custo  # noqa: E402

MAX_FOTOS = PROVEDORES["groq"]["max_imagens"]
EXEMPLOS = sorted((PASTA_DADOS / "rotulos").glob("*.jp*g"))[:4]
ICONES = {"erro": "⛔", "alerta": "⚠️", "revisar": "🔎", "info": "ℹ️"}
NOMES = {"produto": "Produto", "marca": "Marca", "validade": "Validade", "lote": "Lote",
         "conteudo_liquido": "Conteúdo líquido", "gluten": "Glúten", "lactose": "Lactose",
         "alergicos_contem": "Alérgicos: contém", "alergicos_pode_conter": "Pode conter", "alto_em": "Alto em",
         "porcao": "Porção", "energia_kcal_porcao": "kcal por porção", "ingredientes": "Ingredientes"}


def _linha_consumo(r):
    return (f"`{r.modelo}` · {r.tok_entrada} tokens de entrada · {r.tok_saida} de saída · {r.latencia:.1f} s · "
            f"US$ {custo(r.provedor, r.tok_entrada, r.tok_saida):.5f}" + (" · do cache" if r.do_cache else ""))


def _tabela(rotulo):
    """Os campos lidos, em linguagem de gente: é o que o sistema entendeu da foto."""
    dados = rotulo.model_dump()
    linhas = ["| Campo | Lido na foto |", "| --- | --- |"]
    for chave, nome in NOMES.items():
        valor = dados.get(chave)
        if isinstance(valor, list):
            valor = ", ".join(valor)
        linhas.append(f"| {nome} | {valor if valor not in (None, '') else '—'} |")
    return "\n".join(linhas)


def ler(arquivos):
    """Botão 'Ler rótulo'. Devolve: fotos, avisos, tabela, JSON, consumo, estado e conversa zerada."""
    arquivos = [a for a in (arquivos or [])]
    if not arquivos:
        raise gr.Error("Envie a foto de um rótulo antes de clicar em Ler rótulo.", title="Nenhuma foto")
    if not all(eh_imagem(a) for a in arquivos):
        raise gr.Error("Formato não suportado. Envie fotos em JPG, PNG ou WEBP.", title="Arquivo inválido")
    if len(arquivos) > MAX_FOTOS:
        gr.Warning(f"O modelo aceita até {MAX_FOTOS} fotos por vez; usei só as {MAX_FOTOS} primeiras.",
                   title="Atenção")
        arquivos = arquivos[:MAX_FOTOS]
    try:
        rotulo, avisos, r = ler_rotulo(arquivos)
    except ValidationError:
        raise gr.Error("O modelo respondeu fora do formato esperado, mesmo depois de duas correções. "
                       "Tente de novo ou envie uma foto mais nítida.", title="Leitura falhou")
    except RuntimeError as erro:
        raise gr.Error(f"Não foi possível falar com o modelo agora (sem internet, cota esgotada ou serviço fora "
                       f"do ar). Detalhe: {erro}", title="Modelo indisponível")

    texto_avisos = "\n".join(f"- {ICONES[n]} {t}" for n, t in avisos) or "- ✅ Nenhum aviso para este rótulo."
    nao_e_rotulo = any(n == "erro" for n, _ in avisos)
    if nao_e_rotulo:
        gr.Warning("A foto não foi lida como rótulo.", title="Atenção")
    estado = {"imagens": arquivos, "rotulo": rotulo.model_dump(), "turnos": [], "custo": custo(
        r.provedor, r.tok_entrada, r.tok_saida)}
    return (arquivos, "### Avisos\n" + texto_avisos, "" if nao_e_rotulo else _tabela(rotulo), rotulo.model_dump(),
            "Leitura: " + _linha_consumo(r), estado, [])


def conversar(pergunta, audio, estado, chat):
    """Botão 'Perguntar'. A pergunta pode vir escrita ou gravada (é transcrita e mostrada antes da resposta)."""
    from src.esquemas import Rotulo
    if not estado:
        raise gr.Error("Leia um rótulo antes de fazer perguntas.", title="Sem rótulo")
    pergunta = (pergunta or "").strip()
    if audio:
        try:
            fala = transcrever(audio)
        except RuntimeError as erro:
            raise gr.Error(f"Não consegui transcrever o áudio. {erro}", title="Erro na transcrição")
        pergunta = f"{pergunta} {fala}".strip()
        gr.Info(f"Você disse: «{fala}»")
    if not pergunta:
        raise gr.Error("Escreva ou grave uma pergunta.", title="Pergunta vazia")
    try:
        r = perguntar(pergunta, estado["imagens"], Rotulo(**estado["rotulo"]), estado["turnos"])
    except RuntimeError as erro:
        raise gr.Error(f"Não foi possível falar com o modelo agora. Detalhe: {erro}", title="Modelo indisponível")
    estado["turnos"].append((pergunta, r.conteudo))
    estado["custo"] += custo(r.provedor, r.tok_entrada, r.tok_saida)
    chat = (chat or []) + [{"role": "user", "content": pergunta}, {"role": "assistant", "content": r.conteudo}]
    consumo = f"Última pergunta: {_linha_consumo(r)}  \nTotal deste rótulo: US$ {estado['custo']:.5f}"
    return "", None, estado, chat, consumo


with gr.Blocks(title="Leitor de rótulos") as demo:
    gr.Markdown("# Leitor de rótulos\nEnvie a foto do rótulo de um produto (até 3 fotos do mesmo produto: frente, "
                "verso, tampa). O sistema mostra o que leu, avisa sobre validade e alergênicos e responde a "
                "perguntas. **Confira sempre na embalagem:** a leitura pode errar. As fotos vão para a API do Groq; "
                "não envie imagens com dados pessoais.")
    estado = gr.State(None)
    with gr.Row():
        with gr.Column(scale=1):
            arquivos = gr.File(label="Fotos do rótulo", file_count="multiple", file_types=["image"], type="filepath")
            botao_ler = gr.Button("Ler rótulo", variant="primary")
            if EXEMPLOS:
                gr.Examples([[[str(e)]] for e in EXEMPLOS], inputs=[arquivos], label="Exemplos")
            fotos = gr.Gallery(label="Fotos enviadas", height=300, columns=3, object_fit="contain")
        with gr.Column(scale=1):
            avisos = gr.Markdown()
            tabela = gr.Markdown()
            with gr.Accordion("JSON validado pelo Pydantic", open=False):
                json_rotulo = gr.JSON()
            consumo_leitura = gr.Markdown()
    gr.Markdown("## Perguntas sobre o produto")
    chat = gr.Chatbot(label="Conversa", height=320)
    with gr.Row():
        pergunta = gr.Textbox(label="Pergunta", placeholder="Ex.: tem leite? Quantas calorias tem uma porção?",
                              scale=3)
        audio = gr.Audio(label="ou grave a pergunta", sources=["microphone", "upload"], type="filepath", scale=2)
    botao_perguntar = gr.Button("Perguntar", variant="primary")
    consumo_chat = gr.Markdown()

    botao_ler.click(ler, inputs=[arquivos],
                    outputs=[fotos, avisos, tabela, json_rotulo, consumo_leitura, estado, chat], api_name="ler")
    entradas, saidas = [pergunta, audio, estado, chat], [pergunta, audio, estado, chat, consumo_chat]
    botao_perguntar.click(conversar, inputs=entradas, outputs=saidas, api_name="perguntar")
    pergunta.submit(conversar, inputs=entradas, outputs=saidas, api_name=False)


if __name__ == "__main__":
    demo.launch(theme=gr.themes.Soft(primary_hue="green"))
