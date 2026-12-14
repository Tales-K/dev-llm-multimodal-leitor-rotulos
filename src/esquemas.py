"""Esquemas Pydantic: o contrato da resposta do modelo (Encontro 2, bloco 2.1).

Cada classe vira um JSON Schema com Classe.model_json_schema() e é enviada ao provedor.
Na volta, Classe.model_validate(...) confere os campos e os tipos.
Campos "X | None" permitem que o modelo diga "não encontrei" (null), em vez de inventar.
"""
import re

from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator


# Nomes alternativos aceitos na leitura (validation_alias). Sem o JSON Schema (níveis 2 e 3 do cliente), o modelo
# às vezes escolhe outro nome de chave, como "items" ou "preco". Sem os aliases, o Pydantic ignoraria a chave
# desconhecida e a lista de itens viria vazia, sem nenhum erro. O nome principal continua sendo o primeiro.
class Item(BaseModel):
    model_config = ConfigDict(extra="forbid")   # chave desconhecida = erro de validação (nada some em silêncio)

    descricao: str = Field(description="descrição do produto, como aparece no cupom",
                           validation_alias=AliasChoices("descricao", "descrição", "produto", "nome"))
    valor: float | None = Field(description="valor total da linha do item em reais, número com ponto decimal",
                                validation_alias=AliasChoices("valor", "preco", "preço", "valor_item", "total"))


class NotaFiscal(BaseModel):
    # extra="forbid": se o modelo inventar uma chave (ex.: "itens_com_valor"), a validação falha e o cliente
    # devolve o erro ao modelo pedindo a correção (src/cliente.py), em vez de aceitar a nota sem itens.
    model_config = ConfigDict(extra="forbid")

    emitente: str | None = Field(description="nome do estabelecimento, como aparece no topo")
    data: str | None = Field(description="data da compra no formato DD/MM/AAAA, sem a hora")
    valor_total: float | None = Field(description="valor total em reais, número com ponto decimal")
    itens: list[Item] = Field(default_factory=list, description="todos os itens comprados, na ordem do cupom",
                              validation_alias=AliasChoices("itens", "items", "produtos"))

    @field_validator("data", mode="before")
    @classmethod
    def normalizar_data(cls, valor):
        """Aceita a data em formatos comuns e devolve sempre DD/MM/AAAA.

        Modelos às vezes devolvem a data com a hora ("06/01/2022 12:12:39"), no formato ISO ("2022-01-06")
        ou com outro separador ("06.01.2022"). O validador do Pydantic corrige o formato antes da validação;
        o conteúdo (se a data existe e faz sentido) continua sendo conferido em src/validacao.py.
        """
        if valor is None:
            return None
        texto = str(valor).strip()
        br = re.search(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})", texto)
        iso = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", texto)
        if iso:
            ano, mes, dia = iso.groups()
        elif br:
            dia, mes, ano = br.groups()
            if len(ano) == 2:
                ano = "20" + ano
        else:
            return None   # nada parecido com uma data (ex.: "data-nota-fiscal"): vira null e vai para revisão humana
        return f"{int(dia):02d}/{int(mes):02d}/{ano}"


# ---------------------------------------------------------------------------
# Encontro 4 · avaliação do RAG com um modelo como juiz
# ---------------------------------------------------------------------------

class AvaliacaoResposta(BaseModel):
    """Veredito do juiz sobre uma resposta do RAG (src/avaliacao_rag.py)."""
    correta: bool = Field(description="A resposta diz o mesmo que a referência")
    fiel: bool = Field(description="Tudo que a resposta afirma está apoiado nos trechos recuperados")
    citou: bool = Field(description="A resposta cita os trechos com números entre colchetes")
    justificativa: str = Field(description="Uma frase explicando o veredito")


# ---------------------------------------------------------------------------
# Trabalho Orientado · leitor de rótulos de produtos
# ---------------------------------------------------------------------------

MESES = {"jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6,
         "jul": 7, "ago": 8, "set": 9, "out": 10, "nov": 11, "dez": 12}


def normalizar_validade(valor):
    """Devolve a validade como DD/MM/AAAA ou MM/AAAA (muitos rótulos só trazem mês e ano), ou None.

    Aceita "12/03/27", "12.03.2027", "2027-03-12", "03/2027" e "MAR/2027". O lote e a fabricação costumam vir
    impressos ao lado da validade; o prompt pede só a validade, e aqui só se conserta o formato.
    """
    if valor is None:
        return None
    texto = str(valor).strip().lower()
    iso = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", texto)
    if iso:
        ano, mes, dia = iso.groups()
        return f"{int(dia):02d}/{int(mes):02d}/{ano}"
    completa = re.search(r"(\d{1,2})[/.\-\s](\d{1,2})[/.\-\s](\d{2,4})", texto)
    if completa:
        dia, mes, ano = completa.groups()
        ano = "20" + ano if len(ano) == 2 else ano
        return f"{int(dia):02d}/{int(mes):02d}/{ano}"
    mes_ano = re.search(r"\b(\d{1,2})[/.\-\s](\d{2,4})\b", texto)
    if mes_ano:
        mes, ano = mes_ano.groups()
        ano = "20" + ano if len(ano) == 2 else ano
        return f"{int(mes):02d}/{ano}"
    por_nome = re.search(r"\b(jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)[a-zç]*[/.\-\s]*(\d{2,4})\b", texto)
    if por_nome:
        mes, ano = por_nome.groups()
        ano = "20" + ano if len(ano) == 2 else ano
        return f"{MESES[mes]:02d}/{ano}"
    return None


class Rotulo(BaseModel):
    """O que o leitor de rótulos extrai de uma foto. Campo que não aparece na foto fica null ou lista vazia.

    Todos os campos são obrigatórios no esquema, inclusive as listas: com valor padrão, o modelo omitia as listas
    de ingredientes e alérgicos na saída estruturada e o Pydantic as preenchia vazias, sem erro.
    """
    model_config = ConfigDict(extra="forbid")

    eh_rotulo: bool = Field(description="true se a imagem mostra o rótulo ou a etiqueta de um produto com texto "
                                        "legível; false para qualquer outra imagem ou foto ilegível")
    produto: str | None = Field(description="nome do produto como aparece na embalagem, sem a marca")
    marca: str | None = Field(description="marca do produto")
    ingredientes: list[str] = Field(
        description="lista de ingredientes na ordem do rótulo, um por item")
    alergicos_contem: list[str] = Field(
        description="itens da declaração 'ALÉRGICOS: CONTÉM ...', um por item; vazia se a declaração não aparece")
    alergicos_pode_conter: list[str] = Field(
        description="itens de 'PODE CONTER ...' (contaminação cruzada)")
    gluten: Literal["contém", "não contém"] | None = Field(
        description="o que diz a frase obrigatória 'CONTÉM GLÚTEN' ou 'NÃO CONTÉM GLÚTEN'; null se não aparece")
    lactose: Literal["contém", "zero lactose", "baixo teor"] | None = Field(
        description="'CONTÉM LACTOSE', 'ZERO LACTOSE' ou 'BAIXO TEOR DE LACTOSE', se aparecer; senão null")
    alto_em: list[Literal["açúcar adicionado", "gordura saturada", "sódio"]] = Field(
        description="nutrientes marcados na lupa frontal 'ALTO EM ...'")
    validade: str | None = Field(description="data de validade, DD/MM/AAAA ou MM/AAAA se o rótulo só tem mês e ano")
    lote: str | None = Field(description="código do lote, se aparecer")
    conteudo_liquido: str | None = Field(description="peso ou volume líquido com a unidade, ex.: '500 g', '1 L'")
    porcao: str | None = Field(description="porção da tabela nutricional, ex.: '30 g (2 colheres de sopa)'")
    energia_kcal_porcao: float | None = Field(description="valor energético em kcal por porção, só o número")

    @field_validator("validade", mode="before")
    @classmethod
    def _validade(cls, valor):
        return normalizar_validade(valor)
