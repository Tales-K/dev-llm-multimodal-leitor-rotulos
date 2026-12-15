"""Leitor de rótulos (Trabalho Orientado): leitura da foto e conversa sobre o produto.

A interface (app/leitor_rotulos.py) só chama estas duas funções:
- ler_rotulo: foto(s) -> Rotulo validado pelo Pydantic + avisos das regras (src/validacao.py);
- perguntar: responde a uma pergunta sobre o rótulo lido, lembrando da conversa.

Memória: completa. As conversas sobre um rótulo são curtas (poucas perguntas sobre a mesma foto) e a foto
precisa continuar no contexto; na Prática 4, a janela perdeu a imagem a partir da quarta pergunta e o modelo
inventou a resposta. Para limitar o custo, a foto vai reduzida (LADO_CONVERSA) e a conversa tem um teto de turnos.
"""
import json

from src.cliente import chamar_modelo
from src.esquemas import Rotulo
from src.midia import mensagem
from src.prompts import carregar
from src.validacao import conferir_rotulo

VERSAO_PROMPT = "rotulo_v2"     # escolhida pela avaliação (avaliacao/avaliar_rotulos.py)
LADO_LEITURA = 1024             # px do lado maior na leitura: letras pequenas dos ingredientes
LADO_CONVERSA = 768             # px na conversa: a foto vai de novo a cada pergunta
MAX_TURNOS = 8                  # teto de perguntas guardadas por rótulo


def ler_rotulo(imagens, versao=VERSAO_PROMPT, lado_max=LADO_LEITURA, etiqueta="leitor", usar_cache=True):
    """Lê uma ou mais fotos do mesmo produto (frente, verso, tampa) e devolve (rotulo, avisos, resposta)."""
    sistema, usuario = carregar(versao)
    rotulos_img = [f"Foto {i + 1} do mesmo produto" for i in range(len(imagens))] if len(imagens) > 1 else None
    r = chamar_modelo(mensagem(usuario, imagens, rotulos=rotulos_img, lado_max=lado_max), esquema=Rotulo,
                      sistema=sistema, max_tokens=1500, etiqueta=etiqueta, usar_cache=usar_cache,
                      temperatura=0)
    return r.conteudo, conferir_rotulo(r.conteudo), r


MODELO_TEXTO = "openai/gpt-oss-120b"   # alternativa comparada: OCR local + modelo que só lê texto
_ocr = None


def texto_ocr(caminho):
    """Texto da foto pelo OCR local (RapidOCR, roda na CPU, sem custo de API), uma linha por trecho achado."""
    global _ocr
    if _ocr is None:
        from rapidocr_onnxruntime import RapidOCR    # import tardio: só a avaliação usa
        _ocr = RapidOCR()
    resultado, _ = _ocr(str(caminho))
    return "\n".join(trecho[1] for trecho in (resultado or []))


def ler_rotulo_ocr(imagens, versao=VERSAO_PROMPT, modelo=MODELO_TEXTO, etiqueta="leitor-ocr", usar_cache=True):
    """Mesma saída de ler_rotulo, mas a foto vira texto no OCR local e o modelo recebe só esse texto."""
    sistema, usuario = carregar(versao)
    blocos = [f"[Foto {i + 1}]\n{texto_ocr(c)}" for i, c in enumerate(imagens)]
    pedido = (f"{usuario}\n\nVocê não recebe a imagem: abaixo está o texto que um OCR extraiu da(s) foto(s), "
              "na ordem em que aparece, às vezes com palavras coladas ou letras trocadas.\n\n" + "\n\n".join(blocos))
    r = chamar_modelo(pedido, esquema=Rotulo, sistema=sistema, max_tokens=1500, etiqueta=etiqueta,
                      usar_cache=usar_cache, temperatura=0, forcar_modelo=modelo)
    return r.conteudo, conferir_rotulo(r.conteudo), r


def _abertura(imagens, rotulo):
    """Primeiro turno da conversa: as fotos e os campos já extraídos (o modelo não precisa reler tudo)."""
    campos = json.dumps(rotulo.model_dump(), ensure_ascii=False)
    return {"role": "user", "content": mensagem(f"Rótulo enviado pelo usuário. Campos já extraídos: {campos}",
                                                imagens, lado_max=LADO_CONVERSA)}


def perguntar(pergunta, imagens, rotulo, turnos, etiqueta="leitor-conversa"):
    """turnos: lista de (pergunta, resposta) anteriores. Devolve a Resposta do cliente."""
    sistema, _ = carregar("rotulo_conversa_v1")
    historico = [_abertura(imagens, rotulo),
                 {"role": "assistant", "content": "Certo, estou vendo o rótulo. Qual é a sua dúvida?"}]
    for p, resp in turnos[-MAX_TURNOS:]:
        historico += [{"role": "user", "content": p}, {"role": "assistant", "content": resp}]
    return chamar_modelo(pergunta, sistema=sistema, historico=historico, max_tokens=700, etiqueta=etiqueta)
