# Desafio Machine Learning / AI

## Assistente de IA para Inventário de GPUs

Aplicação conversacional desenvolvida para o desafio técnico. O assistente permite consultar, em português, os modelos de GPU de uma infraestrutura simulada, a quantidade disponível de cada modelo e a memória por unidade.

O usuário pode fazer perguntas como “Quais GPUs temos?”, “Existem duas A100 disponíveis?” ou “Qual modelo tem menos memória por GPU?”. A aplicação lê o inventário no SQLite e envia esses dados ao IBM Granite, que interpreta a pergunta e gera a resposta exibida no Streamlit.

## Demonstração

**[Abrir o assistente no Streamlit](https://SEU-APP.streamlit.app/)**

### Tela inicial

![Tela inicial do Assistente de IA para Inventário de GPUs](docs/images/tela-inicial.png)

### Exemplo de consulta

![Chat mostrando a NVIDIA RTX 4090 como o modelo com menos memória, com 24 GB por GPU](docs/images/consulta-memoria.png)

## O que o sistema consulta

O inventário contém **5 modelos e 19 GPUs**. Cada registro representa um modelo. Neste cenário simulado, todas as unidades cadastradas são consideradas disponíveis.

| Modelo | Unidades disponíveis | Memória por GPU |
|---|---:|---:|
| NVIDIA A100 | 4 | 80 GB |
| NVIDIA L40S | 6 | 48 GB |
| NVIDIA RTX 4090 | 3 | 24 GB |
| NVIDIA H100 | 2 | 80 GB |
| NVIDIA A40 | 4 | 48 GB |

O assistente pode listar modelos, consultar quantidades e memória, verificar se há unidades suficientes e responder a perguntas que combinam critérios. Por exemplo, **“Quais modelos têm pelo menos 48 GB por GPU e mais de 4 unidades?”** corresponde à **NVIDIA L40S**, com **48 GB por unidade e 6 unidades disponíveis**.

## Como funciona

```mermaid
sequenceDiagram
    actor U as Usuário
    participant A as Streamlit e Python
    participant D as SQLite
    participant M as watsonx.ai com Granite

    U->>A: Envia a pergunta
    A->>D: Consulta o inventário
    D-->>A: Retorna os cinco registros
    A->>A: Calcula os totais e prepara o JSON
    A->>M: Envia instruções, inventário e conversa recente
    M-->>A: Retorna a resposta em português
    A-->>U: Exibe a resposta no chat
```

1. O **Streamlit** recebe a pergunta e mantém o histórico da conversa na sessão.
2. O **Python** executa uma consulta fixa em modo somente leitura no **SQLite**. A consulta busca o nome do modelo, a quantidade e a memória por GPU.
3. O Python calcula o total de modelos e unidades, transforma o inventário em JSON e envia os dados, as instruções e as mensagens recentes em uma chamada ao **watsonx.ai**.
4. O **IBM Granite** interpreta a pergunta e gera a resposta com os dados fornecidos. O Streamlit exibe a resposta e a registra no histórico da sessão.

Em **“Qual GPU tem menos memória?”**, por exemplo, o SQLite devolve os cinco modelos. O Granite interpreta “menos memória” como uma comparação de `memoria_gb`, identifica **24 GB** como o menor valor e associa esse valor à **NVIDIA RTX 4090**. Para perguntas sobre o total de GPUs, o modelo recebe a soma já calculada pelo Python.

## Decisões de arquitetura

| Decisão | Motivo |
|---|---|
| **Python** | Integra o SQLite, o SDK do watsonx.ai e a interface do chat em uma aplicação pequena. |
| **Streamlit** | Permite criar a interface e manter o histórico da sessão diretamente em Python. |
| **SQLite** | Armazena o inventário em um arquivo local e dispensa um servidor de banco de dados. O chat acessa o banco em modo somente leitura. |
| **IBM Granite via watsonx.ai** | Usa um modelo pré-treinado para interpretar perguntas em português e gerar respostas com os dados fornecidos. A execução do modelo acontece na IBM Cloud. |
| **Inventário completo como contexto** | Com cinco registros, uma única leitura fornece ao modelo os dados necessários para listagens, comparações e perguntas de acompanhamento. |
| **Totais calculados em Python** | A contagem de modelos e a soma das unidades vêm diretamente dos registros, o que reduz a dependência de aritmética gerada pelo modelo. |

Na primeira abordagem, usei **Text-to-SQL**. O modelo gerava uma consulta SQL a cada pergunta, e variações com o mesmo sentido às vezes produziam saídas que o aplicativo não conseguia executar. Na versão final, o Python faz uma consulta fixa e envia todo o inventário ao Granite. Assim, **“Quais GPUs existem na infraestrutura?”** e **“Quais GPUs temos?”** passam pelo mesmo fluxo, com uma leitura do SQLite e uma chamada ao modelo por mensagem.

Como o inventário é lido a cada pergunta, uma alteração nos registros pode aparecer na resposta seguinte sem retreinar o Granite.

## Prompt e comportamento do assistente

O prompt de sistema combina instruções de comportamento com o inventário atualizado. Alguns trechos usados na aplicação:

> Responda à última mensagem do usuário em português brasileiro. Entenda abreviações, erros de digitação e formas diferentes de pedir a mesma coisa. Use o histórico recente para entender referências como “e a H100?”.

> Use o inventário desta mensagem de sistema como fonte dos dados. Cada registro representa um modelo. A quantidade indica unidades disponíveis na simulação. A memória é em GB por unidade. Para perguntas sobre totais, use os valores de `total_modelos` e `total_unidades` fornecidos no contexto.

> Se faltar um critério que mude a resposta, faça uma pergunta curta para esclarecer. Se um dado não estiver disponível, explique qual informação falta.

Por exemplo, **“Qual tem menos?”** pode exigir que o assistente pergunte se a pessoa quer comparar **unidades disponíveis** ou **memória por GPU**.

## IBM Granite, watsonx.ai e IBM Cloud

O **IBM Granite** é o modelo de linguagem. O **watsonx.ai** é o serviço que executa o modelo, e a **IBM Cloud** hospeda esse serviço. Ao chamar `modelo.chat()`, o Python envia a pergunta e o contexto ao watsonx.ai e recebe o texto gerado pelo Granite.

| Variável | Para que serve |
|---|---|
| `WATSONX_URL` | Define o endereço regional do watsonx.ai que recebe a solicitação. |
| `WATSONX_API_KEY` | Autentica a aplicação na IBM Cloud. |
| `WATSONX_PROJECT_ID` | Identifica o projeto do watsonx.ai associado à chamada. |
| `WATSONX_MODEL_ID` | Seleciona o modelo que gera a resposta. Neste projeto, `ibm/granite-4-h-small`. |

## Como executar localmente

### Pré-requisitos

- Python 3.11 ou 3.12.
- Um projeto watsonx.ai com acesso ao modelo indicado.
- Uma chave de API da IBM Cloud com acesso ao projeto.

### 1. Instalar as dependências

Na pasta do repositório, execute no Linux ou macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### 2. Configurar o acesso ao watsonx.ai

Crie um arquivo `.env` na mesma pasta do `app.py` e preencha com os dados do seu projeto. O exemplo usa a região de Dallas (`us-south`).

```dotenv
WATSONX_URL=https://us-south.ml.cloud.ibm.com
WATSONX_PROJECT_ID=seu_id_do_projeto
WATSONX_API_KEY=sua_chave_da_ibm_cloud
WATSONX_MODEL_ID=ibm/granite-4-h-small
```

Mantenha o `.env` fora do Git. Para hospedagem no Streamlit Community Cloud, configure essas variáveis nos **Secrets** do aplicativo.

### 3. Criar o inventário e iniciar o chat

```bash
python entrada_sqlite.py
python -m streamlit run app.py
```

Abra a URL local exibida pelo Streamlit no terminal.

## Estrutura do projeto

| Arquivo | Responsabilidade |
|---|---|
| `app.py` | Interface do chat, histórico da sessão, leitura do inventário e integração com o Granite. |
| `entrada_sqlite.py` | Criação do banco `inventario.db` e cadastro dos cinco modelos. |
| `consulta_sqlite.py` | Abertura do banco em modo somente leitura e execução da consulta. |
| `requirements.txt` | Dependências da aplicação. |
| `.gitignore` | Exclusão de arquivos locais, como `.env`, `.venv` e `inventario.db`. |
| `docs/images/` | Capturas da tela inicial e do chat em funcionamento. |

## Exemplos de validação

| Pergunta | Resultado esperado |
|---|---|
| Quais GPUs temos? | A100, L40S, RTX 4090, H100 e A40. |
| Quais GPUs existem na infraestrutura? | Os mesmos cinco modelos, com redação livre. |
| Quantos modelos de GPU temos? | 5 modelos. |
| Quantas GPUs temos no total? | 19 unidades. |
| Existem duas A100 disponíveis? | Sim. Há 4 A100 disponíveis na simulação. |
| Qual modelo tem menos unidades? | NVIDIA H100, com 2 unidades. |
| Qual GPU tem menos memória por unidade? | NVIDIA RTX 4090, com 24 GB por GPU. |
| Quais capacidades de memória estão disponíveis? | 24 GB, 48 GB e 80 GB por GPU. |
| Tem uma A100 livre amanhã às 14h? | O inventário não contém dados de disponibilidade futura. |

## Escopo e limitações

A disponibilidade é simulada a partir das quantidades cadastradas. O inventário descreve modelos, quantidades e memória por GPU. Perguntas sobre reservas futuras, preços ou desempenho exigem dados que não fazem parte dessa base.

Os totais são calculados pelo Python. Filtros, comparações e a redação final dependem da interpretação do Granite. Para validar uma resposta, confira os valores com a tabela do inventário ou use os resultados esperados da seção anterior.