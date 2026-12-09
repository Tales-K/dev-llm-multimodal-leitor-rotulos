"""Entrega do Encontro 4: identificação, Trabalho Orientado, quiz e as decisões do seu RAG.

Preencha os campos abaixo e rode:
    python praticas/quiz_encontro4.py
As perguntas estão em praticas/QUIZ4.md.
"""

ALUNO = ""            # seu nome completo
MATRICULA = ""        # opcional

# Trabalho Orientado: que documentos e imagens do seu domínio você pretende usar? (não precisa tê-los indexado)
DOCUMENTOS = ""       # ex.: "laudos de vistoria em PDF (texto + fotos) e fotos de fachadas, sem dados pessoais"

RESPOSTAS = {
    1: "",   # a, b, c ou d
    2: "",
    3: "",
    4: "",
    5: "",
    6: "",
    7: "",
    8: "",
    9: "",
    10: "",
}

# As decisões do seu RAG, em uma ou duas frases cada (vão para o relatório final):
CHUNK = ""            # tamanho e sobreposição escolhidos, e por quê
BUSCA = ""            # léxica, semântica ou híbrida, e o resultado da sua avaliação (acerto@k)
FIGURAS = ""          # suas imagens: descrição pelo modelo, CLIP, as duas ou nenhuma? Por quê?


if __name__ == "__main__":
    faltando = [q for q, r in RESPOSTAS.items() if str(r).strip().lower() not in ("a", "b", "c", "d")]
    decisoes = {"chunk": CHUNK, "busca": BUSCA, "figuras": FIGURAS}
    print("Aluno:", ALUNO or "NOME NÃO PREENCHIDO")
    print("Documentos do Trabalho Orientado:", DOCUMENTOS or "FALTANDO")
    print("Respostas:", {q: str(r).strip().lower() for q, r in RESPOSTAS.items()})
    for nome, valor in decisoes.items():
        print(f"Decisão sobre {nome}:", "preenchida" if valor.strip() else "FALTANDO")
    if faltando:
        print("Atenção, perguntas sem resposta válida:", faltando)
    elif ALUNO and DOCUMENTOS.strip() and all(v.strip() for v in decisoes.values()):
        print("Entrega completa. Envie só este arquivo, praticas/quiz_encontro4.py, pelo portal.")
