"""Configura a fila para producao: DLQ + atributos corretos.

Idempotente: pode rodar quantas vezes quiser.

    python -m scripts.setup_queue
"""
import json

from app.config import QUEUE_URL, VISIBILITY_TIMEOUT, WAIT_TIME_SECONDS, sqs
from app.log import configurar

log = configurar("setup")

MAX_RECEBIMENTOS = 3


def nome_da_fila(url: str) -> str:
    return url.rsplit("/", 1)[-1]


def garantir_dlq(nome_principal: str) -> str:
    """Cria a DLQ se nao existir e devolve o ARN dela."""
    nome_dlq = f"{nome_principal}-dlq"

    # create-queue e idempotente quando os atributos batem.
    url = sqs.create_queue(
        QueueName=nome_dlq,
        Attributes={"MessageRetentionPeriod": "1209600"},  # 14 dias
    )["QueueUrl"]

    arn = sqs.get_queue_attributes(
        QueueUrl=url, AttributeNames=["QueueArn"]
    )["Attributes"]["QueueArn"]

    log.info("DLQ pronta: %s", nome_dlq)
    return arn


def main() -> None:
    nome = nome_da_fila(QUEUE_URL)
    log.info("configurando fila: %s", nome)

    arn_dlq = garantir_dlq(nome)

    sqs.set_queue_attributes(
        QueueUrl=QUEUE_URL,
        Attributes={
            "VisibilityTimeout": str(VISIBILITY_TIMEOUT),
            "ReceiveMessageWaitTimeSeconds": str(WAIT_TIME_SECONDS),
            "MessageRetentionPeriod": "1209600",
            "RedrivePolicy": json.dumps(
                {
                    "deadLetterTargetArn": arn_dlq,
                    "maxReceiveCount": MAX_RECEBIMENTOS,
                }
            ),
        },
    )

    atual = sqs.get_queue_attributes(
        QueueUrl=QUEUE_URL, AttributeNames=["All"]
    )["Attributes"]

    log.info("pronto:")
    for chave in (
        "VisibilityTimeout",
        "ReceiveMessageWaitTimeSeconds",
        "MessageRetentionPeriod",
        "RedrivePolicy",
    ):
        log.info("  %s = %s", chave, atual.get(chave))


if __name__ == "__main__":
    main()
