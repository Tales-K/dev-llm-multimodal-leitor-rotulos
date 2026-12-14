"""Testes das regras do leitor de rótulos (src/validacao.py), sem chamar o modelo.

Rodar da raiz do projeto: python testes/test_validacao_rotulo.py (ou python -m pytest testes, se tiver o pytest)
"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.esquemas import Rotulo  # noqa: E402
from src.validacao import conferir_rotulo  # noqa: E402

HOJE = datetime(2026, 12, 14)


def rotulo(**campos):
    base = dict(eh_rotulo=True, produto="Biscoito", marca=None, validade=None, lote=None, gluten=None, lactose=None,
                conteudo_liquido=None, porcao=None, energia_kcal_porcao=None,
                ingredientes=[], alergicos_contem=[], alergicos_pode_conter=[], alto_em=[])
    return Rotulo(**(base | campos))


def niveis(avisos):
    return [n for n, _ in avisos]


def test_imagem_que_nao_e_rotulo():
    assert niveis(conferir_rotulo(rotulo(eh_rotulo=False), HOJE)) == ["erro"]


def test_vencido_e_vence_em_breve():
    assert "alerta" in niveis(conferir_rotulo(rotulo(validade="10/12/2026"), HOJE))
    assert "alerta" in niveis(conferir_rotulo(rotulo(validade="18/12/2026"), HOJE))
    assert "alerta" not in niveis(conferir_rotulo(rotulo(validade="18/03/2027"), HOJE))


def test_validade_so_com_mes_vale_ate_o_fim_do_mes():
    assert "alerta" not in niveis(conferir_rotulo(rotulo(validade="03/2027"), HOJE))
    assert "alerta" in niveis(conferir_rotulo(rotulo(validade="11/2026"), HOJE))


def test_alergenico_nos_ingredientes_sem_declaracao():
    r = rotulo(ingredientes=["farinha de trigo enriquecida", "açúcar", "soro de leite"], alergicos_contem=["trigo"])
    textos = " ".join(t for _, t in conferir_rotulo(r, HOJE))
    assert "leite" in textos and "citam trigo" not in textos


def test_gluten_contraditorio():
    r = rotulo(ingredientes=["farinha de aveia"], gluten="não contém")
    assert any("glúten" in t for n, t in conferir_rotulo(r, HOJE) if n == "revisar")


if __name__ == "__main__":
    testes = [f for nome, f in sorted(globals().items()) if nome.startswith("test_")]
    for t in testes:
        t()
        print("ok ", t.__name__)
    print(f"{len(testes)} testes passaram")
