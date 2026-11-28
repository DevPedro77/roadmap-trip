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

Atalhos via `make` (não precisa ativar o venv):

```bash
make setup      # cria a DLQ e aplica os atributos na fila — rode uma vez
make consumer   # sobe o consumidor
make producer DIAS=5 CRIANCAS=2 ATIVIDADE=jiujitsu
make sync       # versão síncrona
make test       # suíte de testes
```

Ou manualmente, ativando o venv uma vez por sessão de terminal:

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
| `AWS_ACCESS_KEY_ID` | Para o fluxo SQS | Credencial IAM (ou use `aws configure`) |
| `AWS_SECRET_ACCESS_KEY` | Para o fluxo SQS | Credencial IAM (ou use `aws configure`) |
| `VISIBILITY_TIMEOUT` | Não (padrão: `180`) | Segundos que a mensagem fica invisível |
| `LLM_TIMEOUT` | Não (padrão: `120`) | Teto da chamada ao LLM; precisa ser < `VISIBILITY_TIMEOUT` |
| `MODELO` | Não (padrão: `gpt-5.4-mini`) | Modelo da OpenAI |
| `LOG_LEVEL` | Não (padrão: `INFO`) | `DEBUG` mostra os ciclos de fila vazia |

## Estrutura

```
roadmap-trip/
├── Makefile           # atalhos: make test / consumer / producer / setup
├── main.py            # fluxo síncrono (referência para comparação)
├── app/
│   ├── config.py      # valida o ambiente na partida; cliente SQS
│   ├── llm.py         # PromptTemplate + ChatOpenAI — fonte única
│   ├── pedido.py      # validação do corpo da mensagem
│   ├── log.py         # logging com timestamp
│   ├── producer.py    # enfileira o pedido
│   └── consumer.py    # consome, gera o roteiro, salva
├── scripts/
│   └── setup_queue.py # cria a DLQ e aplica atributos (idempotente)
├── tests/             # 22 testes, nenhum toca a rede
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

## Operação

**Configuração da fila.** Rode `make setup` uma vez. Ele é idempotente e aplica:

| Atributo | Valor |
|----------|-------|
| `VisibilityTimeout` | `180` |
| `ReceiveMessageWaitTimeSeconds` | `20` (long polling na fila) |
| `MessageRetentionPeriod` | 14 dias |
| `RedrivePolicy` | DLQ `<fila>-dlq`, `maxReceiveCount=3` |

**Classificação de erro no consumidor.** É o que impede desperdício de dinheiro:

| Tipo | Exemplo | O que acontece |
|------|---------|----------------|
| Permanente | JSON inválido, campo faltando, `dias` fora da faixa | Validado **antes** da chamada ao LLM, então as retentativas são gratuitas. Após 3, vai para a DLQ |
| Transitório | OpenAI fora, rede, disco cheio | Mensagem volta para a fila após o visibility timeout |

**Inspecionar a DLQ:**

```bash
aws sqs receive-message \
  --queue-url $(aws sqs get-queue-url --queue-name roadmap-trip-dlq --query QueueUrl --output text) \
  --max-number-of-messages 10
```

**Encerrar o consumidor.** `Ctrl+C` ou `SIGTERM` terminam o ciclo atual antes de sair, em vez de abortar no meio de um processamento. A espera é de até 20s (o long polling).

**Guardrails de custo.** Nenhum deles é automático — configure uma vez:

- **AWS Budgets** com alerta em $1. O free tier não corta nada sozinho, só para de descontar.
- **Limite de gasto na OpenAI**, em *Settings → Limits*.
- Não deixe `make consumer` rodando à toa: ocioso, gera ~130 mil requests/mês (13% do free tier do SQS).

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
