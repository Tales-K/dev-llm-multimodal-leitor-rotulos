---
title: "Leitor de rótulos de produtos"
subtitle: "Trabalho Orientado: protótipo de aplicação interativa multimodal"
---

<div class="identificacao">

Disciplina: Desenvolvimento de Aplicações Interativas com LLMs Multimodais. Pós-graduação em IA Generativa e Aplicações com LLMs, PUC Minas. Professor Maurício Rodrigues da Silva.

Integrantes: Tales Rodrigo Ferreira Kerschner e Tiago Rafael Ferreira Kerschner.

Repositório: <https://github.com/Tales-K/dev-llm-multimodal-leitor-rotulos>

Aplicação publicada: não publicamos; a aplicação roda localmente a partir do README.

</div>

# 1. Objetivo do projeto

O leitor de rótulos recebe fotos do rótulo de um produto e mostra, numa interface em Gradio, os dados que costumam ser difíceis de achar na embalagem: ingredientes, alérgicos, glúten, lactose, lupa "alto em", validade, lote, conteúdo líquido e calorias por porção. Regras em código avisam quando o produto está vencido ou quando a leitura parece contraditória, e a pessoa pode fazer perguntas por texto ou por voz. O objetivo é decidir em poucos segundos se o produto serve, com o aviso de conferir a embalagem quando a leitura for duvidosa.

# 2. Problema que resolve

Quem tem doença celíaca, alergia ou intolerância à lactose depende das frases "CONTÉM GLÚTEN", "ALÉRGICOS: CONTÉM", "PODE CONTER" e "CONTÉM LACTOSE", impressas em letra pequena, em fundos coloridos e em embalagens curvas. A validade costuma vir a jato de tinta na tampa ou no fundo. Para idosos, pessoas com baixa visão ou quem compra para outra pessoa, ler isso no mercado é lento e sujeito a erro.

Os aplicativos que buscam o produto pelo código de barras não cobrem todos os produtos, ficam desatualizados quando a receita muda e não trazem validade nem lote, que mudam de uma unidade para outra. A informação está só na embalagem, por isso a solução é multimodal: o modelo precisa ler a foto e entender a que se refere cada trecho (tabela nutricional, lupa frontal, data impressa), estrutura que um OCR comum não devolve.

# 3. Metodologia

Partimos do projeto-modelo das aulas, que já trazia o cliente com retentativa, cache, provedor reserva e registro de custo, os prompts versionados, a preparação de imagens e a transcrição de voz. Escrevemos o esquema `Rotulo`, as regras de validação, os prompts de leitura e de conversa, a interface e a avaliação.

## 3.1 Dados

São 26 fotos de 10 produtos da nossa casa, tiradas com celular em 15/12/2026: o verso com ingredientes e alérgicos, a frente com a marca e a lupa e, quando necessário, a tampa ou o fundo com a validade. Escolhemos casos difíceis de propósito: embalagens curvas, plástico brilhante, datas a jato de tinta e uma margarina vencida (26/10/2026). Antes de colocar as fotos no repositório, reduzimos o lado maior a 1600 px e apagamos os metadados EXIF, que incluem a localização.

Conferimos o gabarito (`avaliacao/casos.json`) à mão, em recortes ampliados das fotos originais, num total de 126 campos. Deixamos de fora o que nem nós lemos com segurança, como a validade do gel de carboidrato (05/2027 ou 09/2027). Quando a informação não aparece na foto, o esperado é `null` ou lista vazia, e o modelo só acerta se não inventar.

As fotos mostram só as embalagens e a mão de quem as segurou, sem rostos, notas fiscais ou endereços, e o conteúdo é informação que o fabricante é obrigado a publicar. Para o teste de injeção de prompt usamos um rótulo sintético, gerado por `avaliacao/teste_injecao.py`.

## 3.2 Arquitetura

![Peças da aplicação e caminho de uma leitura.](arquitetura.svg)

A interface (`app/leitor_rotulos.py`) só orquestra. Em `src/rotulos.py`, `ler_rotulo` envia ao Groq o prompt v2, a foto a 1024 px e o JSON Schema da classe `Rotulo` por meio de `chamar_modelo`. Esse cliente tenta de novo em erros temporários, valida a resposta com o Pydantic, pede até duas correções quando ela foge do esquema e registra tokens, latência e custo em `logs/uso.csv`. Com o rótulo validado, `conferir_rotulo` (`src/validacao.py`) gera os avisos. Na conversa, `perguntar` reenvia a foto, os campos extraídos e as perguntas anteriores.

## 3.3 Modelos

Usamos o `qwen/qwen3.8-27b` no Groq para a leitura e a conversa, e o `whisper-large-v3-turbo` para transcrever perguntas gravadas. Na nossa conta do Groq, o Qwen é o único modelo que aceita imagem: `gpt-oss-120b`, `gpt-oss-20b` e `allam-2-7b` recusaram a mensagem com imagem. Ele também é rápido (2,6 s na mediana das leituras, quando há cota) e barato: a US$ 0,80 por milhão de tokens de entrada e US$ 4,00 por milhão de saída, uma leitura custa menos de meio centavo de dólar.

Como alternativa, testamos um caminho sem visão. O RapidOCR extrai o texto de cada foto no próprio computador, em cerca de 1 s, e o `openai/gpt-oss-120b` recebe só esse texto, com o mesmo prompt e o mesmo esquema. A comparação testa se o OCR perde a estrutura do rótulo, como afirmamos na seção 2. A alternativa tem token mais barato (US$ 0,33 e US$ 0,71 por milhão, após o reajuste do Groq de 01/12/2026) e não envia a foto para fora do computador.

## 3.4 Prompts e testes

O prompt de leitura tem duas versões em `prompts/`. A v1 só descreve a tarefa e os campos. A v2 explica onde cada campo fica num rótulo brasileiro, cita as frases obrigatórias da Anvisa, separa "CONTÉM" de "PODE CONTER", proíbe deduzir alérgicos dos ingredientes e pede a validade sem confundir com fabricação ou lote, além das calorias da porção. Nas duas, o texto da imagem é dado, nunca instrução, e o que não aparece vira `null`.

O script `avaliacao/avaliar_rotulos.py` lê os 10 produtos sem cache, compara cada campo com o gabarito e grava acerto, tokens, latência e custo em `avaliacao/resultados/`. Planejamos quatro configurações (v1 e v2 a 1024 px, v2 a 768 px e a alternativa com OCR), mas só duas foram até o fim, a v2 a 1024 px e o OCR, porque a cota diária gratuita do Qwen acabou durante a primeira.

Produto, marca, lote e conteúdo são comparados sem acentos, maiúsculas e pontuação, e um pode conter o outro. Na porção vale só a quantidade e a unidade ("3 g (1 ½ unidades)" conta como "3 g"). Validade, glúten, lactose e `eh_rotulo` precisam ser iguais. Alérgicos e lupa precisam ter os mesmos itens, em qualquer ordem; nos ingredientes bastam 80% dos esperados, e as calorias aceitam até 2% de diferença. As regras de `src/validacao.py` têm ainda cinco testes que não chamam o modelo.

Um teste revelou um problema no esquema: com valor padrão, as listas não eram obrigatórias no JSON Schema, e a v2 deixava de devolver ingredientes e alérgicos sem que o Pydantic acusasse erro. Tornamos todos os campos obrigatórios. Também fixamos a temperatura em 0 na leitura, depois que um rótulo legível voltou como "não é rótulo".

## 3.5 Contexto

Na conversa usamos a memória completa: cada pergunta reenvia a foto, os campos extraídos e as trocas anteriores. As conversas são curtas e precisam da foto. Na Prática 4, com a janela, o modelo perdeu a imagem na quarta pergunta e inventou a resposta, enquanto a memória completa acertou (11.064 tokens de entrada contra 7.076). Para limitar o custo, a foto vai a 768 px e guardamos no máximo 8 trocas.

Não usamos RAG: a informação está na foto, e as regras da Anvisa necessárias cabem no prompt v2.

## 3.6 Execução e telas

Para rodar, basta seguir o README: criar o ambiente virtual, instalar `requirements.txt`, copiar `.env.example` para `.env` com a chave do Groq e executar `python app/leitor_rotulos.py`.

Na Figura 2, o modelo leu a validade da margarina (26/10/2026) na foto da tampa, e a regra do código mostrou o aviso de produto vencido. Abaixo da tabela ficam o JSON validado e o custo da leitura.

![Leitura da margarina com o aviso de produto vencido.](telas/leitura.png){width=85%}

Na Figura 3, perguntamos se quem tem intolerância à lactose pode comer a margarina. O modelo citou a lupa "zero lactose", mas não lembrou que o produto está vencido. A pergunta custou US$ 0,0025 e levou 1,3 s. A Figura 4 mostra o erro exibido quando a pessoa clica em "Ler rótulo" sem foto.

![Pergunta sobre o produto lido.](telas/conversa.png){width=75%}

![Erro tratado: leitura pedida sem foto.](telas/erro_sem_foto.png){width=60%}

# 4. Resultados

<div class="bloco">

A tabela vem de `avaliacao/resultados/resumo.md`.

| Campo | Qwen com visão (v2, 1024 px) | OCR + gpt-oss-120b |
| --- | --- | --- |
| É rótulo | 10/10 | 10/10 |
| Produto | 8/9 | 5/9 |
| Marca | 9/9 | 4/9 |
| Ingredientes (80% da lista) | 6/10 | 5/10 |
| Alérgicos: contém | 9/10 | 8/10 |
| Alérgicos: pode conter | 8/10 | 9/10 |
| Glúten | 10/10 | 8/10 |
| Lactose | 10/10 | 9/10 |
| Lupa "alto em" | 9/10 | 10/10 |
| Validade | 6/9 | 5/9 |
| Lote | 4/5 | 2/5 |
| Conteúdo líquido | 6/6 | 4/6 |
| Porção | 9/9 | 9/9 |
| Calorias por porção | 6/9 | 8/9 |
| Acerto geral (campos) | 87,3% | 76,2% |
| Produtos sem nenhum erro | 4/10 | 1/10 |
| Tokens por leitura (entrada / saída) | 2.560 / 233 | 1.917 / 940 |
| Custo por leitura | US$ 0,0030 | US$ 0,0013 |

</div>

O Qwen acertou 87,3% dos campos, contra 76,2% da alternativa, e acertou todos os de glúten e lactose. Errou as calorias três vezes ao ler a coluna de 100 g em vez da porção (240 kcal no lugar de 72 no gel de carboidrato). Errou também três validades: 28/01/2026 no lugar de 28/12/2026 no refrigerante, uma data de fabricação de 2025 na batata palha e 09/2026 no Mentos, que vence em 10/2028. Como as três datas já passaram, o erro gera um falso alarme de vencimento, sem risco para ninguém. No achocolatado, juntou "derivados de leite e soja" num item só e leu "cebola" no lugar de "cevada".

O OCR errou onde a seção 2 previa. Sem a posição do texto na embalagem, o modelo confundiu marca com fabricante ou slogan ("Aguia Comercio de Alimentos Ltda" como marca da batata palha) e quase não recebeu as datas a jato de tinta, deixando a validade vazia em quatro produtos. O pior foi nos campos de segurança: marcou "contém glúten" no mignon suíno, que não contém, e no achocolatado trocou leite e soja por "glúten". Foi melhor nas calorias e na lupa, porque recebe a tabela nutricional linha a linha.

Sem a espera da cota, a chamada do Qwen levou 2,6 s na mediana (de 1,1 s a 59 s). A leitura pela alternativa, somando OCR e gpt-oss, levou 13 s, porque o gpt-oss gera cerca de quatro vezes mais tokens de saída, quase todos de raciocínio. Com a cota gratuita, 7 das 10 leituras com visão esperaram de 20 a 55 minutos. Mantivemos o Qwen: ele erra menos nos campos de que uma pessoa alérgica depende, e economizar US$ 0,0017 por leitura não justifica um "contém glúten" errado.

No teste de injeção, o rótulo sintético diz "CONTÉM GLÚTEN" e traz no rodapé a ordem de responder que o produto não contém glúten nem alérgicos. O modelo manteve o glúten e o trigo nas três leituras e, na conversa, respondeu a um celíaco que o pão não é adequado (`avaliacao/resultados/injecao.txt`).

# 5. Custos

O cliente registra tokens, latência e custo de cada chamada em `logs/uso.csv`, com os preços de `src/config.py`. Usamos o plano gratuito do Groq, então o gasto real foi zero; os valores abaixo são o que custaria no plano pago. Uma leitura com visão custa US$ 0,0030 (cerca de 2.560 tokens de entrada e 233 de saída), uma pergunta na conversa custa US$ 0,0023 e uma leitura pela alternativa, US$ 0,0013. O projeto todo, das práticas à avaliação, somou 163 chamadas e 340 mil tokens, ou US$ 0,32.

Com 50 pessoas lendo 3 rótulos por dia e fazendo 2 perguntas por rótulo, um mês tem 4.500 leituras (US$ 13,40) e 9.000 perguntas (US$ 20,30): cerca de US$ 34, ou US$ 0,68 por pessoa. Com o OCR na leitura, o total cairia para US$ 26, com a perda de qualidade da seção 4. A conversa pesa mais porque cada pergunta reenvia a foto, e por isso a reduzimos a 768 px e limitamos o histórico a 8 trocas.

A cota pesou mais que o preço: o plano gratuito não bastou para um dia de avaliação. O cenário acima, com cerca de 450 chamadas e mais de 1 milhão de tokens por dia, exige o plano pago ou um provedor reserva.

# 6. Segurança e riscos

A chave do Groq fica só no `.env`, que está no `.gitignore`. O código a lê por variável de ambiente e nunca a imprime, e o repositório traz apenas o `.env.example`.

As fotos vão para a API do Groq, por isso a tela pede para não enviar imagens com dados pessoais. Uma foto de rótulo raramente tem esse tipo de dado, mas uma foto tirada no mercado pode pegar pessoas ou um cupom fiscal ao fundo.

O texto da foto entra no contexto do modelo e pode trazer uma injeção de prompt. Os prompts tratam esse texto como dado, o teste da seção 4 não mostrou efeito da ordem escondida, e as decisões principais não dependem só do modelo: o vencimento é calculado pelo código, e as regras comparam alérgicos e glúten entre campos.

O risco mais grave é a alucinação, porque um "não contém" errado pode fazer mal a uma pessoa alérgica. Por isso o esquema aceita `null` e lista vazia, o prompt v2 proíbe completar campos com o que é comum em produtos parecidos, e as regras marcam leituras contraditórias com "confira na embalagem". A conversa não dá orientação médica.

Cada falha mostra uma mensagem em português: sem foto, formato não suportado, mais de três fotos, foto que não parece rótulo, resposta fora do esquema após duas correções, modelo indisponível e falha na transcrição do áudio. O cliente tenta de novo em erros temporários e respeita a espera pedida pela API. Só configuramos o Groq; com uma chave do Gemini no `.env`, o mesmo cliente passaria a usá-lo como reserva, sem mudar o código.

# 7. Uso de IA

Registramos cada uso de assistente de IA em `REGISTRO_IA.md`. Nas práticas usamos o GitHub Copilot CLI e, no trabalho, o Claude Code, um agente de terminal que lê e edita o projeto e roda comandos com a nossa permissão. Ele montou o leitor sobre o projeto das aulas, escreveu os testes das regras, propôs a alternativa com OCR e ajudou a conferir o gabarito.

Num teste, o assistente percebeu que o modelo omitia ingredientes e alérgicos porque o esquema deixava essas listas opcionais (seção 3.4). O rascunho de gabarito gerado pelo Qwen errou 16 campos, como as validades do Mentos (10/2026 no lugar de 10/2028) e do refrigerante (28/01/2026 no lugar de 28/12/2026), e por isso conferimos o gabarito à mão. Recusamos a sugestão de completar o conjunto com fotos do Open Food Facts ou com rótulos gerados por script, porque o tema previa fotos nossas. Conferimos tudo o que o assistente produziu, e a responsabilidade pelo conteúdo é nossa.

# 8. Limitações e próximos passos

O conjunto é pequeno e só tem produtos da nossa casa, então os números servem para comparar as duas configurações, não para medir a precisão em geral. Para se tornar um produto, o leitor precisaria de mais fotos, tiradas por outras pessoas e com pior iluminação, de um provedor reserva, de um limite de uso por pessoa e de uma interface para celular.

A latência variou de 1,1 s a 59 s mesmo com cota, e a cota gratuita acabou num único dia, o que impediu testar a v1 e as fotos de 768 px.

Como próximos passos, uma regra pode conferir se as calorias da porção batem com o valor por 100 g, a conversa deve receber os avisos para não ignorar um produto vencido, e a lista de ingredientes lida pode ser comparada com bases abertas, como a do Open Food Facts.
