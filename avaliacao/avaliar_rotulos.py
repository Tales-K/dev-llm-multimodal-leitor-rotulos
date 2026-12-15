"""Avaliação do leitor de rótulos: conjunto de teste, acerto por campo, tokens, latência e custo.

O conjunto de teste fica em avaliacao/casos.json: cada caso tem as fotos (em dados/rotulos/) e os campos
esperados, conferidos à mão na embalagem. Só os campos presentes em "esperado" são comparados.

Configurações comparadas (CONFIGS): versão do prompt, tamanho da imagem enviada e, como alternativa de modelo,
OCR local (RapidOCR) seguido de um modelo só de texto (gpt-oss-120b no Groq).

Como rodar, a partir da raiz do projeto:
    python avaliacao/avaliar_rotulos.py              # roda todas as configurações
    python avaliacao/avaliar_rotulos.py --rascunho   # lê as fotos com a v2 e grava avaliacao/casos_rascunho.json,
                                                     # para servir de ponto de partida do gabarito (corrigir à mão!)
    python avaliacao/avaliar_rotulos.py --config v2-1024            # só uma configuração
    python avaliacao/avaliar_rotulos.py --so-resumo --excluir a,b   # refaz o resumo sem chamar o modelo
Saídas: avaliacao/resultados/detalhe_<config>.csv (caso a caso) e avaliacao/resultados/resumo.md (tabela por configuração).
"""
import argparse
import csv
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pydantic import ValidationError  # noqa: E402

from src.config import PASTA_DADOS  # noqa: E402
from src.rotulos import ler_rotulo, ler_rotulo_ocr  # noqa: E402
from src.uso import custo  # noqa: E402

PASTA = Path(__file__).resolve().parent
FOTOS = PASTA_DADOS / "rotulos"
SAIDA = PASTA / "resultados"

# (nome, versão do prompt, lado maior da imagem em px; None = OCR local + modelo de texto, sem imagem)
CONFIGS = [("v1-1024", "rotulo_v1", 1024), ("v2-1024", "rotulo_v2", 1024), ("v2-768", "rotulo_v2", 768),
           ("ocr+gpt-oss", "rotulo_v2", None)]
CAMPOS = ["eh_rotulo", "produto", "marca", "ingredientes", "alergicos_contem", "alergicos_pode_conter", "gluten",
          "lactose", "alto_em", "validade", "lote", "conteudo_liquido", "porcao", "energia_kcal_porcao"]


def norm(texto):
    """Minúsculas, sem acento e sem pontuação, para comparar o que o modelo leu com o gabarito."""
    texto = unicodedata.normalize("NFD", str(texto).lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", texto).strip()


def igual_texto(lido, esperado):
    if esperado is None or lido is None:
        return lido == esperado
    a, b = norm(lido).replace(" ", ""), norm(esperado).replace(" ", "")
    return a == b or (len(b) >= 3 and b in a) or (len(a) >= 3 and a in b)


def igual_lista(lido, esperado):
    """Mesmos itens, em qualquer ordem: cada esperado aparece em algum lido e a quantidade bate."""
    lido = [norm(x) for x in (lido or [])]
    esperado = [norm(x) for x in (esperado or [])]
    return len(lido) == len(esperado) and all(any(e in l or l in e for l in lido) for e in esperado)


def cobertura(lido, esperado, minimo=0.8):
    """Ingredientes: acerta se pelo menos 80% dos esperados aparecem na lista lida (listas longas, letras miúdas)."""
    if not esperado:
        return not lido
    texto = " | ".join(norm(x) for x in (lido or []))
    return sum(norm(e) in texto for e in esperado) / len(esperado) >= minimo


def quantidade(texto):
    """'3 g (1 ½ unidades)' -> '3g': a porção é comparada pela quantidade e pela unidade, sem a medida caseira."""
    m = re.match(r"\s*([\d.,]+)\s*(kg|g|ml|l)\b", str(texto).lower())
    return m and m.group(1).replace(",", ".") + m.group(2)


def acertou(campo, lido, esperado):
    if campo == "porcao" and lido is not None and esperado is not None:
        return quantidade(lido) == quantidade(esperado) and quantidade(lido) is not None
    if campo == "ingredientes":
        return cobertura(lido, esperado)
    if campo in ("alergicos_contem", "alergicos_pode_conter", "alto_em"):
        return igual_lista(lido, esperado)
    if campo == "energia_kcal_porcao":
        return (lido is None and esperado is None) or (lido is not None and esperado is not None
                                                       and abs(lido - esperado) <= max(1, 0.02 * esperado))
    if campo in ("eh_rotulo", "gluten", "lactose", "validade"):
        return lido == esperado
    return igual_texto(lido, esperado)


def avaliar(casos, nome, versao, lado):
    linhas = []
    for caso in casos:
        fotos = [str(FOTOS / f) for f in caso["fotos"]]
        inicio = time.time()
        try:
            if lado is None:
                rotulo, _, r = ler_rotulo_ocr(fotos, versao=versao, etiqueta=f"aval-{nome}", usar_cache=False)
            else:
                rotulo, _, r = ler_rotulo(fotos, versao=versao, lado_max=lado, etiqueta=f"aval-{nome}",
                                          usar_cache=False)
            lido, tok_in, tok_out, erro = rotulo.model_dump(), r.tok_entrada, r.tok_saida, ""
            gasto = custo(r.provedor, tok_in, tok_out, r.modelo)
        except (ValidationError, RuntimeError) as e:
            lido, tok_in, tok_out, erro, gasto = {}, 0, 0, type(e).__name__, 0.0
        latencia = time.time() - inicio
        for campo, esperado in caso["esperado"].items():
            ok = bool(lido) and acertou(campo, lido.get(campo), esperado)
            linhas.append(dict(config=nome, caso=caso["id"], campo=campo, acerto=int(ok),
                               esperado=json.dumps(esperado, ensure_ascii=False),
                               lido=json.dumps(lido.get(campo), ensure_ascii=False) if lido else erro,
                               tok_entrada=tok_in, tok_saida=tok_out, latencia_s=round(latencia, 2),
                               custo_usd=round(gasto, 6)))
        print(f"[{nome}] {caso['id']}: {sum(l['acerto'] for l in linhas if l['caso'] == caso['id'])}"
              f"/{len(caso['esperado'])} campos · {latencia:.1f} s")
    return linhas


def resumir(linhas, casos):
    """Tabela em Markdown: acerto por campo e por caso, tokens, latência e custo médios por leitura."""
    nomes = list(dict.fromkeys(l["config"] for l in linhas))
    campos = [c for c in CAMPOS if any(l["campo"] == c for l in linhas)]
    out = ["| Campo | " + " | ".join(nomes) + " |", "| --- |" + " --- |" * len(nomes)]
    for campo in campos:
        celulas = []
        for n in nomes:
            sel = [l["acerto"] for l in linhas if l["config"] == n and l["campo"] == campo]
            celulas.append(f"{sum(sel)}/{len(sel)}")
        out.append(f"| {campo} | " + " | ".join(celulas) + " |")
    extras = {"Acerto geral (campos)": [], "Casos 100% corretos": [], "Tokens de entrada por leitura": [],
              "Tokens de saída por leitura": [], "Latência média (s)": [], "Custo por leitura (US$)": []}
    for n in nomes:
        sel = [l for l in linhas if l["config"] == n]
        por_caso = {}
        for l in sel:
            por_caso.setdefault(l["caso"], []).append(l)
        um = [v[0] for v in por_caso.values()]
        extras["Acerto geral (campos)"].append(f"{sum(l['acerto'] for l in sel) / len(sel):.1%}")
        extras["Casos 100% corretos"].append(f"{sum(all(x['acerto'] for x in v) for v in por_caso.values())}"
                                             f"/{len(por_caso)}")
        extras["Tokens de entrada por leitura"].append(f"{sum(l['tok_entrada'] for l in um) / len(um):.0f}")
        extras["Tokens de saída por leitura"].append(f"{sum(l['tok_saida'] for l in um) / len(um):.0f}")
        extras["Latência média (s)"].append(f"{sum(l['latencia_s'] for l in um) / len(um):.1f}")
        extras["Custo por leitura (US$)"].append(f"{sum(l['custo_usd'] for l in um) / len(um):.5f}")
    for rotulo, valores in extras.items():
        out.append(f"| **{rotulo}** | " + " | ".join(valores) + " |")
    return "\n".join(out)


def rascunho(casos_fotos):
    """Lê cada foto com a v2 e grava o resultado como gabarito provisório, para ser corrigido à mão.

    Grava a cada produto e pula os que já estão no arquivo: se a execução parar no meio, basta rodar de novo.
    """
    arquivo = PASTA / "casos_rascunho.json"
    saida = json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else []
    feitos = {c["id"] for c in saida}
    for caso in casos_fotos:
        if caso["id"] in feitos:
            continue
        rotulo, _, _ = ler_rotulo([str(FOTOS / f) for f in caso["fotos"]], etiqueta="aval-rascunho")
        saida.append({"id": caso["id"], "fotos": caso["fotos"], "esperado": rotulo.model_dump()})
        arquivo.write_text(json.dumps(saida, ensure_ascii=False, indent=2), encoding="utf-8")
        print("lido:", caso["id"], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rascunho", action="store_true", help="gera casos_rascunho.json a partir das fotos")
    ap.add_argument("--config", help="roda só uma configuração (ex.: v2-1024)")
    ap.add_argument("--so-resumo", action="store_true", help="só refaz resumo.md com os CSVs já gravados")
    ap.add_argument("--casos", help="refaz só estes casos (ids separados por vírgula) e troca as linhas no CSV")
    ap.add_argument("--excluir", default="", help="casos (ids separados por vírgula) deixados fora do resumo, "
                                                   "ex.: leituras perdidas por limite de cota do provedor")
    args = ap.parse_args()
    if args.rascunho:
        fotos = sorted(p.name for p in FOTOS.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
        grupos = {}                       # biscoito.jpg e biscoito_2.jpg são o mesmo produto: um caso só
        for f in fotos:
            grupos.setdefault(re.sub(r"_\d+$", "", Path(f).stem), []).append(f)
        rascunho([{"id": produto, "fotos": lista} for produto, lista in grupos.items()])
        sys.exit()
    casos = json.loads((PASTA / "casos.json").read_text(encoding="utf-8"))
    SAIDA.mkdir(exist_ok=True)
    for nome, versao, lado in CONFIGS:      # cada configuração grava o próprio CSV: uma falha não perde as outras
        if (not args.config or args.config == nome) and not args.so_resumo:
            arquivo = SAIDA / f"detalhe_{nome}.csv"
            if args.casos:                   # ex.: refazer casos que falharam por limite de cota do provedor
                ids = set(args.casos.split(","))
                linhas = [l for l in csv.DictReader(open(arquivo, encoding="utf-8")) if l["caso"] not in ids]
                linhas += avaliar([c for c in casos if c["id"] in ids], nome, versao, lado)
            else:
                linhas = avaliar(casos, nome, versao, lado)
            with open(arquivo, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(linhas[0]))
                w.writeheader()
                w.writerows(linhas)
    linhas = []                              # o resumo junta todas as configurações já avaliadas
    excluidos = set(filter(None, args.excluir.split(",")))
    casos = [c for c in casos if c["id"] not in excluidos]
    for nome, _, _ in CONFIGS:
        arquivo = SAIDA / f"detalhe_{nome}.csv"
        if arquivo.exists():
            for l in csv.DictReader(open(arquivo, encoding="utf-8")):
                if l["caso"] in excluidos:
                    continue
                try:                         # recalcula o acerto: todas as configurações com o mesmo critério
                    l["acerto"] = int(acertou(l["campo"], json.loads(l["lido"]), json.loads(l["esperado"])))
                except json.JSONDecodeError:  # leitura que falhou: no lugar do valor está o nome do erro
                    l["acerto"] = 0
                l.update(acerto=int(l["acerto"]), tok_entrada=int(l["tok_entrada"]), tok_saida=int(l["tok_saida"]),
                         latencia_s=float(l["latencia_s"]), custo_usd=float(l["custo_usd"]))
                linhas.append(l)
    tabela = resumir(linhas, casos)
    nota = f"\nFora do resumo: {', '.join(sorted(excluidos))}.\n" if excluidos else ""
    (SAIDA / "resumo.md").write_text(f"# Resultado da avaliação ({len(casos)} casos)\n{nota}\n{tabela}\n",
                                     encoding="utf-8")
    print("\n" + tabela)
