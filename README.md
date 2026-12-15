# Leitor de rótulos de produtos

Trabalho Orientado da disciplina Desenvolvimento de Aplicações Interativas com LLMs Multimodais (PUC Minas, pós-graduação em IA Generativa e Aplicações com LLMs).

Integrantes: Tales Rodrigo Ferreira Kerschner e Tiago Rafael Ferreira Kerschner.

A pessoa envia a foto do rótulo de um produto (até 3 fotos do mesmo produto) e o aplicativo mostra o que leu: nome, marca, ingredientes, declaração de alérgicos, glúten, lactose, lupa frontal "alto em", validade, lote, conteúdo líquido e calorias por porção. Regras simples avisam quando o produto está vencido ou perto de vencer, e quando a leitura parece contraditória (por exemplo, trigo nos ingredientes sem trigo na declaração de alérgicos). Depois a pessoa pode fazer perguntas sobre o produto, escritas ou gravadas, e a conversa lembra das perguntas anteriores.

O modelo é o `qwen/qwen3.8-27b` no Groq, com visão. A transcrição de voz usa o `whisper-large-v3-turbo`, também no Groq.

## Como rodar do zero

1. Instale o Python 3.10 ou mais novo.
2. Na pasta do projeto, crie e ative um ambiente virtual e instale as dependências:

   ```
   python -m venv .venv
   source .venv/bin/activate          # no Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Copie `.env.example` para `.env` e preencha `GROQ_API_KEY` com uma chave do Groq (https://console.groq.com/keys). A chave fica só no `.env`, que não vai para o GitHub.
4. Rode a interface e abra o endereço que aparecer no terminal (normalmente http://127.0.0.1:7860):

   ```
   python app/leitor_rotulos.py
   ```

5. Para rodar os testes das regras e a avaliação do conjunto de teste:

   ```
   python testes/test_validacao_rotulo.py
   python avaliacao/avaliar_rotulos.py
   ```

   A avaliação chama o modelo uma vez por produto e por configuração. No plano gratuito do Groq a cota diária do modelo com visão acaba antes do fim; para rodar uma configuração só, use `--config v2-1024`. O resultado fica em `avaliacao/resultados/resumo.md`.

## Telas

Leitura de uma margarina a partir de três fotos, com o aviso de produto vencido:

![Leitura com aviso de vencimento](relatorio/telas/leitura.png)

Pergunta sobre o produto lido:

![Conversa sobre o rótulo](relatorio/telas/conversa.png)

Erro tratado quando a leitura é pedida sem foto:

![Erro sem foto](relatorio/telas/erro_sem_foto.png)

## Arquivos do leitor de rótulos

| Arquivo | O que faz |
| --- | --- |
| `app/leitor_rotulos.py` | Interface em Gradio: envio das fotos, campos lidos, avisos, conversa e custo |
| `src/rotulos.py` | Lê o rótulo (`ler_rotulo`) e responde perguntas sobre ele (`perguntar`), com memória completa |
| `src/esquemas.py` | Classe `Rotulo` (Pydantic) e a normalização da validade |
| `src/rotulos.py` (`ler_rotulo_ocr`) | Alternativa avaliada: OCR local (RapidOCR) e modelo só de texto |
| `src/validacao.py` | `conferir_rotulo`: validade, alergênicos e glúten contraditórios |
| `prompts/rotulo_v1.md`, `prompts/rotulo_v2.md` | Prompts de leitura versionados; o cabeçalho da v2 diz o que mudou |
| `prompts/rotulo_conversa_v1.md` | Prompt da conversa sobre o rótulo |
| `dados/rotulos/` | Fotos de rótulos tiradas por nós, sem dados pessoais |
| `avaliacao/casos.json` | Conjunto de teste: fotos e campos esperados, conferidos na embalagem |
| `avaliacao/avaliar_rotulos.py` | Mede acerto por campo, tokens, latência e custo de cada configuração, inclusive a alternativa com OCR local e `gpt-oss-120b` |
| `testes/test_validacao_rotulo.py` | Testes das regras, sem chamar o modelo |
| `relatorio/` | Relatório do trabalho, diagrama da arquitetura e prints das telas |
| `REGISTRO_IA.md` | Registro do uso de assistentes de IA |

## Origem do código

O projeto parte do projeto-modelo das aulas (pasta `projeto-multimodal` fornecida pelo professor Maurício Rodrigues da Silva), que já trazia o cliente com retentativa, cache, provedor reserva e registro de custo, a leitura de prompts versionados, a preparação de imagens, a transcrição de voz e as práticas dos Encontros 2 a 4. O leitor de rótulos acrescenta os arquivos da tabela acima. As práticas e a documentação das aulas continuam abaixo.

# Material das aulas (base do projeto)

Modelo de projeto da disciplina (PUC Minas). Ele começa no Encontro 2 e cresce a cada encontro até virar o seu Trabalho Orientado.

**Encontro 3:** memória de conversa, streaming, PDFs, voz e as primeiras interfaces em Gradio e Streamlit (pasta `app/`), com uma prévia do Pydantic AI.

**Encontro 4:** RAG multimodal: PDFs viram trechos de texto, tabelas e figuras; busca léxica, semântica e híbrida no Chroma; respostas com citações; avaliação da busca e das respostas; o mesmo RAG em LangChain, LlamaIndex e Pydantic AI.

## Estrutura

```
projeto-multimodal/
├── .env.example      nomes das chaves, sem valores (copie para .env)
├── .gitignore        mantém .env, logs e dados privados fora do GitHub
├── requirements.txt  pacotes do projeto
├── AGENTS.md         regras do projeto para o GitHub Copilot e outros agentes
├── REGISTRO_IA.md    registro do uso de assistentes de IA (exigido no trabalho)
├── src/
│   ├── config.py     provedores, modelos, preços e leitura das chaves
│   ├── cliente.py    chamar_modelo, chamar_modelo_stream e transcrever
│   ├── contexto.py   memória da conversa: nenhuma, completa, janela ou resumo
│   ├── documentos.py PDFs: texto extraído ou página como imagem
│   ├── audio.py      transcrição e síntese de fala
│   ├── midia.py      imagens: redução, recorte, marcas, cupons de exemplo
│   ├── esquemas.py   classes Pydantic das respostas
│   ├── validacao.py  regras de negócio
│   ├── prompts.py    leitura dos prompts versionados
│   ├── ingestao.py   PDF vira trechos: texto, tabelas e figuras (Encontro 4)
│   ├── embeddings.py texto e imagens viram vetores (modelo local ou Gemini)
│   ├── indice.py     Chroma + BM25: busca léxica, semântica e híbrida
│   ├── rag.py        figuras descritas, contexto com citações e resposta
│   ├── avaliacao_rag.py acerto@k, MRR e modelo juiz
│   └── uso.py        registro de tokens, latência e custo em logs/uso.csv
├── prompts/          prompts versionados (.md)
├── praticas/         scripts das aulas e os quizzes
├── app/              interfaces em Gradio (extrator, assistente) e Streamlit (extrator, chat)
├── notebooks/        plano B: as mesmas práticas no Colab
├── dados/exemplos/   imagens de teste (geradas pelos scripts)
├── dados/manuais/    PDFs da marca fictícia Vortina e perguntas.json (Encontro 4)
├── dados/indice/     índices do Chroma e figuras extraídas (criado pelas práticas; fora do Git)
└── logs/             uso.csv (criado na primeira chamada)
```

## Como o código se conecta

O caminho de uma chamada da Prática 1 (as outras práticas seguem a mesma ideia):

```
praticas/p1_nota_fiscal.py          o roteiro: chama cada peça na ordem
 │
 ├─1─► src/midia.py      mensagem()       imagem vira data URL (reduzida)
 ├─2─► src/prompts.py    carregar()       lê prompts/extracao_v1.md
 │
 ├─3─► src/cliente.py    chamar_modelo()  a única porta de saída para os modelos
 │        a. já está no cache? devolve
 │        b. escolhe o provedor (principal e reserva)      ◄── src/config.py
 │        c. envia com timeout ───────────────► Groq ou Gemini (API na internet)
 │        d. 429 ou 5xx? espera com jitter e tenta de novo
 │        e. esquema recusado? desce um nível de saída
 │        f. registra o uso                                ──► src/uso.py → logs/uso.csv
 │        g. valida com o esquema                          ◄── src/esquemas.py (NotaFiscal)
 │
 └─4─► src/validacao.py  conferir()       regras de negócio: segue ou revisão humana
```

Cada arquivo tem uma responsabilidade: para trocar de provedor, mexa só em `config.py`; para mudar o formato da resposta, só em `esquemas.py`; para uma regra nova, só em `validacao.py`.

### E no assistente (Encontro 3)

```
você digita, envia imagem, PDF ou áudio no navegador
 │
 ▼
app/assistente.py   responder(message, history, memoria, ler_em_voz)   a interface: só orquestra
 │
 ├─ áudio? ──► src/audio.py      transcrever()      ──► Whisper no Groq (outro endpoint)
 ├─ PDF?   ──► src/documentos.py preparar_pdf()     texto das páginas digitais, imagem das escaneadas
 ├─ history ─► src/contexto.py   ler_historico_gradio() e montar_historico()   o que reenviar
 │
 ├─► src/cliente.py  chamar_modelo_stream()  ──► provedor ──► pedaços de texto ──► yield na tela
 │
 └─ voz?   ──► src/audio.py      sintetizar()       ──► MP3 tocado na interface
```

A API não guarda nada entre uma chamada e outra: o histórico é reenviado a cada pergunta, e `src/contexto.py` decide quanto dele reenviar.

### E no RAG (Encontro 4)

```
INDEXAR (uma vez)                                         PERGUNTAR (a cada mensagem)
dados/manuais/*.pdf                                       pergunta
 │                                                         │
 ├─► src/ingestao.py  ler_pdf()                            ├─► src/indice.py  buscar(modo="hibrida")
 │     texto por página ──► dividir() ──► trechos          │     BM25 (palavras) + Chroma (significado), unidos por RRF
 │     tabelas em Markdown ─────────────► trechos          │
 │     figuras em PNG ──► src/rag.py descrever_figuras()   ├─► src/rag.py  montar_contexto()
 │                        (modelo de visão, com cache)     │     "[1] (manual.pdf, p. 2) ..." + imagens das figuras
 ├─► src/embeddings.py  embed_textos()                     │
 │     modelo local (fastembed) ou API do Gemini           ├─► src/cliente.py  chamar_modelo() ──► resposta com [1], [2]
 └─► src/indice.py  adicionar()  ──► dados/indice/chroma/  └─► fontes: documento e página de cada trecho
```

## Preparação (uma vez)

1. Instale o **Python 3.10 ou mais novo** e o **VS Code**, com as extensões **Python** e **GitHub Copilot**.
2. Abra a pasta do projeto no VS Code (**Arquivo > Abrir Pasta**) e abra o terminal (**Terminal > Novo Terminal**).
3. Crie e ative o ambiente virtual:

   | Sistema | Criar | Ativar |
   | --- | --- | --- |
   | Windows | `python -m venv .venv` | `.venv\Scripts\activate` |
   | macOS e Linux | `python3 -m venv .venv` | `source .venv/bin/activate` |

   No Windows, se a ativação for bloqueada, rode uma vez: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
4. Instale os pacotes: `pip install -r requirements.txt`
   Depois, no VS Code, **Ctrl+Shift+P > Python: Select Interpreter** e escolha o Python que tem `.venv` no caminho.
5. Copie `.env.example` para `.env` e preencha a sua chave (Groq ou Gemini).
6. Confira tudo: `python praticas/p0_primeira_chamada.py`

## Práticas do Encontro 2

Rode sempre a partir da pasta raiz do projeto, com o ambiente virtual ativado.

| Prática | Comando | O que mostra |
| --- | --- | --- |
| 0 | `python praticas/p0_primeira_chamada.py` | ambiente, chaves e a primeira chamada |
| 1 | `python praticas/p1_nota_fiscal.py` | nota fiscal em JSON validado e regras de negócio |
| 2 | `python praticas/p2_consumo.py` | tokens por resolução, registro de uso e projeção de custo |
| 3 | `python praticas/p3_prompts.py` | três prompts comparados em um conjunto de teste |

Para usar a sua própria foto na Prática 1: `python praticas/p1_nota_fiscal.py dados/minha_nota.jpg` (sem dados pessoais).

**Entrega:** preencha `praticas/quiz_encontro2.py` (nome, tema do Trabalho Orientado, quiz e justificativa da Prática 3), rode-o e envie **só esse arquivo** pelo portal.

## Práticas do Encontro 3

Se você já tinha o projeto do Encontro 2, rode de novo `pip install -r requirements.txt` (entraram `gradio`, `streamlit`, `pymupdf` e `edge-tts`).

| Prática | Comando | O que mostra |
| --- | --- | --- |
| 4 | `python praticas/p4_conversa.py` | a API não tem memória: 4 estratégias comparadas em tokens e no que o assistente lembra |
| 4 (livre) | `python praticas/p4_conversa.py --chat --estrategia janela` | conversa no terminal com streaming; `/imagem caminho`, `/memoria`, `/sair` |
| 5A | `python praticas/p5a_gradio_do_zero.py 1` (depois `2` e `3`) | Gradio do zero: Interface, ChatInterface ligado à API e Blocks com imagem; cada passo traz uma melhoria com solução |
| 5 | `python app/extrator.py` | interface em Gradio Blocks para o extrator de notas fiscais |
| 5B | `streamlit run app/extrator_streamlit.py` | o mesmo extrator em Streamlit: compare o modelo de execução e o `session_state` |
| 6 | `python app/assistente.py` | assistente multimodal com ChatInterface: imagem, PDF, áudio, memória, streaming e voz |
| Demo | `python praticas/demo_app_como_api.py` | o app em Gradio chamado como API (com o extrator rodando em outro terminal) |
| Apoio | `streamlit run app/chat_streamlit.py` | o chat de texto em Streamlit, com a memória no `session_state` |
| Demo | `python praticas/demo_pydantic_ai.py` | prévia do Pydantic AI: o extrator como agente com `output_type=NotaFiscal` (requer `pip install "pydantic-ai-slim[openai]"`) |

Os apps em Gradio abrem em `http://127.0.0.1:7860`; os em Streamlit, em `http://localhost:8501`. Para parar, **Ctrl+C** no terminal. A síntese de fala usa o `edge-tts`, gratuito e sem chave, bom para protótipos; a transcrição precisa da chave do Groq.

**Entrega do Encontro 3:** preencha `praticas/quiz_encontro3.py` (nome, tema, interface imaginada, quiz de 11 perguntas e estratégia de memória), rode-o e envie **só esse arquivo** pelo portal.

## Práticas do Encontro 4

Se você já tinha o projeto do Encontro 3, rode de novo `pip install -r requirements.txt` (entraram `chromadb`, `fastembed` e `rank-bm25`). Na primeira vez, o modelo de embeddings local é baixado (cerca de 220 MB) para a pasta `.modelos/`; depois, tudo roda sem internet e sem enviar os documentos para fora.

| Prática | Comando | O que mostra |
| --- | --- | --- |
| 6 | `python praticas/p6_ingestao.py` | um PDF vira trechos de texto, tabela e figura; três tamanhos de chunk; a sobreposição; o ponto cego das figuras (sem API) |
| 7 | `python praticas/p7_busca.py` | busca "na unha" com vetores; léxica x semântica x híbrida; o Chroma com filtro por metadados (sem API) |
| 8 | `python praticas/p8_rag.py` | RAG completo com figuras descritas e citações; a mesma pergunta sem as figuras; `--clip` busca figuras pela imagem; `--chat` conversa livre |
| 9 | `python praticas/p9_avaliar.py` | acerto@k e MRR por modo de busca e tipo de pergunta; `--tamanho 300` compara chunks; `--juiz 8` avalia respostas |
| App | `python app/assistente_rag.py` | assistente com fontes e figuras ao lado da resposta; aba para indexar os **seus** PDFs |
| Demo | `python praticas/demo_langchain.py` | o mesmo RAG em LangChain (instale os pacotes do comentário em `requirements.txt`) |
| Demo | `python praticas/demo_llamaindex.py` | o mesmo RAG em LlamaIndex |
| Demo | `python praticas/demo_pydantic_ai_rag.py` | a busca como ferramenta de um agente, com saída `RespostaComFontes` |

Os seus documentos: copie os PDFs para `dados/meus_documentos/` (a pasta fica fora do Git) e rode `python praticas/p8_rag.py --pasta dados/meus_documentos --indice meus --chat`, ou use a aba **Meus documentos** do app.

**Entrega do Encontro 4:** preencha `praticas/quiz_encontro4.py` (nome, documentos que pretende usar no Trabalho Orientado, quiz de 10 perguntas e as decisões de chunk, busca e figuras), rode-o e envie **só esse arquivo** pelo portal.

## Plano B

Se o ambiente local não funcionar, use `notebooks/Plano_B_Colab.ipynb` no Google Colab: ele roda os mesmos scripts, com as chaves nos Secrets do Colab.

## Segurança

- A chave nunca vai no código. Se vazar, apague-a no site do provedor e crie outra.
- Antes de cada `git commit`, confira que o `.env` não aparece em `git status`.
