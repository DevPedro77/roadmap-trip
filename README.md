# roadmap-trip

> Gerador de roteiros de viagem com LLM, em duas versões: síncrona e assíncrona via fila SQS.

## O que é

Projeto de estudo com dois fluxos sobre a mesma lógica de geração de roteiro:

- **Síncrono** (`main.py`) — pede e espera. Simples, e você fica parado 20–60s aguardando a OpenAI.
- **Assíncrono** (`app/producer.py` + `app/consumer.py`) — o produtor enfileira o pedido no SQS e retorna na hora; um consumidor separado processa quando puder.

O segundo existe para praticar os conceitos de fila (visibility timeout, idempotência, reentrega) com uma latência real, que a chamada ao LLM fornece de graça.

Não é aplicação de produção.

## Pré-requisitos

- Python 3.12 (3.15 **não** funciona — `faiss-cpu` ainda não publica wheels para ela)
- Chave de API da OpenAI com crédito ativo
- Para o fluxo assíncrono: conta AWS, uma fila SQS e credenciais locais configuradas

## Instalação

```bash
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Crie o `.env` a partir do exemplo e preencha os valores:

```bash
cp .env.example .env
```

> ⚠️ **Atenção:** `.env` está no `.gitignore`. Nunca comite sua chave.

Para o fluxo assíncrono, configure também as credenciais AWS:

```bash
aws configure
```

> 💡 **Dica:** use um usuário IAM com `AmazonSQSFullAccess`, não a access key da conta root.

## Uso

Ative o venv uma vez por sessão de terminal:

```bash
source venv/bin/activate
```

### Versão síncrona

```bash
python main.py
```

Imprime o prompt montado e o roteiro. Os parâmetros ficam no topo de `main.py`.

### Versão assíncrona (SQS)

Dois terminais. No primeiro, o consumidor, que fica aguardando:

```bash
python -m app.consumer
```

No segundo, envie pedidos:

```bash
python -m app.producer 5 2 jiujitsu
python -m app.producer           # usa os padrões: 7 dias, 1 criança, comida
```

O produtor devolve um `id` imediatamente. O roteiro aparece em `roteiros/{id}.md` quando o consumidor terminar.

| Argumento | Posição | Padrão | Descrição |
|-----------|---------|--------|-----------|
| `dias` | 1º | `7` | Duração da viagem |
| `criancas` | 2º | `1` | Quantidade de crianças |
| `atividade` | 3º | `comida` | Interesse que guia as sugestões |

## Variáveis de Ambiente

| Variável | Obrigatória | Descrição |
|----------|-------------|-----------|
| `OPENAI_API_KEY` | Sim | Chave da API da OpenAI |
| `SQS_QUEUE_URL` | Para o fluxo SQS | URL da fila (Console SQS → sua fila → campo *URL*) |
| `AWS_REGION` | Não (padrão: `us-east-1`) | Região da fila |

## Estrutura

```
roadmap-trip/
├── main.py            # fluxo síncrono (referência para comparação)
├── app/
│   ├── llm.py         # PromptTemplate + ChatOpenAI — fonte única
│   ├── config.py      # cliente SQS e parâmetros da fila
│   ├── producer.py    # enfileira o pedido
│   └── consumer.py    # consome, gera o roteiro, salva
├── docs/              # vazio — reservado para PDFs de uma etapa RAG futura
├── roteiros/          # saída gerada (não versionado)
├── requirements.txt
├── .env               # não versionado
└── .env.example
```

`main.py` e `app/consumer.py` chamam o mesmo `app/llm.py`. Ajuste o prompt em um lugar só.

## Parâmetros da fila

Definidos em `app/config.py`, e são os dois que mais importam:

| Parâmetro | Valor | Por quê |
|-----------|-------|---------|
| `VISIBILITY_TIMEOUT` | `180` | Precisa ser maior que a latência do LLM. Com os 30s padrão do SQS, a mensagem reaparece na fila durante o processamento e o roteiro é gerado (e pago) duas vezes |
| `WAIT_TIME_SECONDS` | `20` | Long polling. Sem isso o consumidor gera muito mais requests cobrados |

## Notas de desenvolvimento

**Modelo usado:** `gpt-5.4-mini`. Alternativas validadas nesta conta: `gpt-4o-mini`, `gpt-4o`, `gpt-4.1`. Já `gpt-3.5-turbo` foi descontinuado e retorna `model_not_found`. Para listar os modelos disponíveis:

```bash
python -c "
from dotenv import load_dotenv; import os
from openai import OpenAI
load_dotenv()
print('\n'.join(sorted(m.id for m in OpenAI(api_key=os.getenv('OPENAI_API_KEY')).models.list())))
"
```

**Custo da fila:** o free tier do SQS é de 1 milhão de requests/mês e é permanente. Mas *empty receive também conta*: um consumidor ocioso com long polling de 20s gera cerca de 130 mil requests por mês. Não deixe `app/consumer.py` rodando quando não estiver usando.

**Dependências ainda não usadas:** `faiss-cpu`, `pypdf` e `langchain-community` estão instalados mas não aparecem no código. São a base da etapa de RAG planejada (indexar PDFs em `docs/` e usar como contexto).

**Autocomplete no VS Code:** o Pylance precisa apontar para o venv do projeto. Se a pasta aberta no editor for a pai (`IA-agents/`), rode ⌘⇧P → *Python: Select Interpreter* e escolha `./roadmap-trip/venv/bin/python`.
