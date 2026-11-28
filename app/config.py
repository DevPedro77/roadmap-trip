"""Configuracao da fila SQS, compartilhada entre produtor e consumidor."""
import os

import boto3
from dotenv import load_dotenv

load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
QUEUE_URL = os.getenv("SQS_QUEUE_URL")

if not QUEUE_URL:
    raise SystemExit(
        "SQS_QUEUE_URL nao definida no .env\n"
        "Copie o valor em: Console SQS > sua fila > campo URL"
    )

# Tempo que a mensagem fica invisivel para outros consumidores apos ser lida.
# Precisa ser MAIOR que a latencia da chamada ao LLM, senao a mensagem
# reaparece na fila enquanto ainda esta sendo processada -> trabalho duplicado.
VISIBILITY_TIMEOUT = 180

# Long polling: espera ate 20s por uma mensagem em vez de responder vazio
# imediatamente. Reduz drasticamente o numero de requests cobrados.
WAIT_TIME_SECONDS = 20

# Onde o consumidor grava os roteiros prontos.
PASTA_SAIDA = "roteiros"

sqs = boto3.client("sqs", region_name=AWS_REGION)
