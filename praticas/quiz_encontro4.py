"""Entrega do Encontro 4: identificação, Trabalho Orientado, quiz e as decisões do seu RAG.

Preencha os campos abaixo e rode:
    python praticas/quiz_encontro4.py
As perguntas estão em praticas/QUIZ4.md.
"""

ALUNO = "Tales Rodrigo Ferreira Kerschner e Tiago Rafael Ferreira Kerschner"   # seu nome completo
MATRICULA = ""        # opcional

# Trabalho Orientado: que documentos e imagens do seu domínio você pretende usar? (não precisa tê-los indexado)
# ex.: "laudos de vistoria em PDF (texto + fotos) e fotos de fachadas, sem dados pessoais"
DOCUMENTOS = ("Fichas técnicas e manuais de produtos em PDF, com tabelas de especificações e de informação "
              "nutricional, e as fotos de rótulos e etiquetas que nós mesmos tiramos, sem dados pessoais.")

RESPOSTAS = {
    1: "b",   # a, b, c ou d
    2: "c",
    3: "a",
    4: "c",
    5: "b",
    6: "d",
    7: "a",
    8: "b",
    9: "b",
    10: "c",
}

# As decisões do seu RAG, em uma ou duas frases cada (vão para o relatório final):
# CHUNK: tamanho e sobreposição escolhidos, e por quê
CHUNK = ("Ficamos com o padrão do projeto, 800 caracteres e 150 de sobreposição. Com 300 caracteres a busca "
         "piorou na Prática 9: o MRR da léxica caiu de 0,91 para 0,83 e o acerto@1 nas perguntas de figura, "
         "de 1,00 para 0,60.")
# BUSCA: léxica, semântica ou híbrida, e o resultado da sua avaliação (acerto@k)
BUSCA = ("Léxica (BM25). Nos manuais da Vortina ela achou mais páginas certas: acerto@1 de 0,83, acerto@5 de 1,00 "
         "e MRR de 0,91, contra 0,71, 0,96 e 0,80 da híbrida e 0,42, 0,83 e 0,62 da semântica; como os rótulos "
         "têm muitos códigos, lotes e nomes exatos, vamos repetir a medida com as nossas perguntas antes de fechar.")
# FIGURAS: suas imagens: descrição pelo modelo, CLIP, as duas ou nenhuma? Por quê?
FIGURAS = ("Descrição pelo modelo de visão: sem ela a pergunta da luz laranja ficou sem resposta, e com ela a "
           "figura certa veio em primeiro em todas as perguntas de figura. Nas fotos de rótulos o que importa "
           "(ingredientes, tabela nutricional, validade) é texto impresso que só existe nos pixels, e o CLIP "
           "compara a aparência geral da imagem sem ler o que está escrito nela.")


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
