"""Regras de negócio: a terceira camada de validação (Encontro 2, bloco 2.1).

O esquema garante o formato; estas regras conferem se os valores fazem sentido juntos.
Uma nota com qualquer problema vai para revisão humana.
"""
from datetime import datetime

from src.esquemas import NotaFiscal, Rotulo

LIMITE_REVISAO = 5000.00     # acima deste valor, alguém confere mesmo que tudo pareça certo
TOLERANCIA = 0.05            # diferença aceitável entre o total e a soma dos itens (arredondamentos)


def conferir(nota: NotaFiscal) -> list[str]:
    """Devolve a lista de problemas encontrados; lista vazia = a nota pode seguir automaticamente."""
    problemas = []
    if not nota.emitente:
        problemas.append("emitente não encontrado")
    if nota.valor_total is None:
        problemas.append("total não encontrado")
    try:
        data = datetime.strptime(nota.data or "", "%d/%m/%Y")
        if data > datetime.now():
            problemas.append("data no futuro")
        if data.weekday() >= 5:
            problemas.append("data em fim de semana: revisar")
    except ValueError:
        problemas.append("data ausente ou inválida")
    valores = [i.valor for i in nota.itens if i.valor is not None]
    if nota.valor_total is not None and valores and abs(sum(valores) - nota.valor_total) > TOLERANCIA:
        problemas.append(f"total ({nota.valor_total:.2f}) diferente da soma dos itens ({sum(valores):.2f})")
    if nota.valor_total is not None and nota.valor_total > LIMITE_REVISAO:
        problemas.append("valor alto: revisar")
    return problemas


# ---------------------------------------------------------------------------
# Trabalho Orientado · leitor de rótulos
# ---------------------------------------------------------------------------

DIAS_AVISO = 7     # validade a menos de uma semana: avisar

# Palavras que, na lista de ingredientes, indicam um alergênico que deveria estar na declaração "ALÉRGICOS: CONTÉM"
# (RDC 26/2015 da Anvisa). Serve para pegar uma leitura errada do modelo ou um rótulo incompleto.
ALERGENICOS = {
    "trigo": ["trigo"], "leite": ["leite", "soro de leite", "lactose", "manteiga", "creme de leite", "caseína"],
    "soja": ["soja"], "ovo": ["ovo"], "amendoim": ["amendoim"], "castanhas": ["castanha", "amêndoa", "avelã", "nozes"],
}
GLUTEN = ["trigo", "centeio", "cevada", "aveia", "malte"]


def _sem_acento(texto):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def _data_validade(validade):
    """'DD/MM/AAAA' vira o próprio dia; 'MM/AAAA' vira o último dia do mês (o produto vale até o fim do mês)."""
    import calendar
    if not validade:
        return None
    try:
        if validade.count("/") == 2:
            return datetime.strptime(validade, "%d/%m/%Y")
        mes, ano = (int(x) for x in validade.split("/"))
        return datetime(ano, mes, calendar.monthrange(ano, mes)[1])
    except ValueError:
        return None


def conferir_rotulo(r: Rotulo, hoje: datetime | None = None) -> list[tuple[str, str]]:
    """Devolve avisos (nível, texto). Níveis: 'erro' (não deu para ler), 'alerta' (o usuário precisa saber),
    'revisar' (a leitura do modelo pode estar errada: confira na embalagem) e 'info'."""
    hoje = hoje or datetime.now()
    avisos = []
    if not r.eh_rotulo:
        return [("erro", "A imagem não parece ser um rótulo legível. Envie uma foto mais próxima, sem reflexo, "
                         "mostrando o texto da embalagem.")]

    validade = _data_validade(r.validade)
    if r.validade and validade is None:
        avisos.append(("revisar", f"Validade lida como '{r.validade}', que não é uma data válida."))
    elif validade is None:
        avisos.append(("info", "Validade não aparece nesta foto. Ela costuma estar na tampa, no fundo ou na lateral."))
    elif validade.date() < hoje.date():
        avisos.append(("alerta", f"Produto vencido: a validade era {r.validade}."))
    elif (validade - hoje).days <= DIAS_AVISO:
        avisos.append(("alerta", f"Vence em breve: {r.validade}."))

    ingredientes = _sem_acento(" ; ".join(r.ingredientes))
    declarados = _sem_acento(" ; ".join(r.alergicos_contem))
    if r.ingredientes:
        for alergenico, palavras in ALERGENICOS.items():
            if any(_sem_acento(p) in ingredientes for p in palavras) and _sem_acento(alergenico) not in declarados:
                avisos.append(("revisar", f"Os ingredientes citam {alergenico}, mas a declaração 'ALÉRGICOS: CONTÉM' "
                                          "lida não inclui. Confira na embalagem."))
        if r.gluten == "não contém" and any(g in ingredientes for g in GLUTEN):
            avisos.append(("revisar", "O rótulo foi lido como 'não contém glúten', mas os ingredientes citam um "
                                      "cereal com glúten. Confira na embalagem."))
    if r.alergicos_contem:
        avisos.append(("info", "Contém alergênicos: " + ", ".join(r.alergicos_contem) + "."))
    if r.alto_em:
        avisos.append(("info", "Lupa frontal: alto em " + ", ".join(r.alto_em) + "."))
    return avisos
