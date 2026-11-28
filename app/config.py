"""Configuracao: valida o ambiente na partida e expoe o cliente SQS."""
import os

import boto3
from dotenv import load_dotenv

load_dotenv()


def _obrigatoria(nome: str, ajuda: str) -> str:
    valor = os.getenv(nome)
    if not valor:
        raise SystemExit(f"Variavel {nome} ausente no .env\n  -> {ajuda}")
    return valor


# Validado na importacao: falha na partida com mensagem clara, em vez de
# estourar um traceback obscuro no meio do processamento.
OPENAI_API_KEY = _obrigatoria(
    "OPENAI_API_KEY", "pegue em https://platform.openai.com/api-keys"
)
QUEUE_URL = _obrigatoria(
    "SQS_QUEUE_URL", "Console SQS > sua fila > campo URL"
)

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

# Tempo que a mensagem fica invisivel para outros consumidores apos ser lida.
# Precisa ser MAIOR que LLM_TIMEOUT, senao a mensagem reaparece na fila
# enquanto ainda esta sendo processada -> trabalho duplicado e pago duas vezes.
VISIBILITY_TIMEOUT = int(os.getenv("VISIBILITY_TIMEOUT", "180"))

# Long polling: espera ate 20s por uma mensagem em vez de responder vazio
# imediatamente. Reduz drasticamente o numero de requests cobrados.
WAIT_TIME_SECONDS = 20

# Teto da chamada ao LLM. Tem que ser menor que VISIBILITY_TIMEOUT.
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "120"))

MODELO = os.getenv("MODELO", "gpt-5.4-mini")
PASTA_SAIDA = os.getenv("PASTA_SAIDA", "roteiros")

if LLM_TIMEOUT >= VISIBILITY_TIMEOUT:
    raise SystemExit(
        f"LLM_TIMEOUT ({LLM_TIMEOUT}s) precisa ser menor que "
        f"VISIBILITY_TIMEOUT ({VISIBILITY_TIMEOUT}s), senao a mensagem "
        "reaparece na fila durante o processamento."
    )

sqs = boto3.client("sqs", region_name=AWS_REGION)
