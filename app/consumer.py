"""Consumidor: tira pedidos da fila, gera o roteiro e salva em roteiros/."""
import json
from pathlib import Path

from app.config import (
    PASTA_SAIDA,
    QUEUE_URL,
    VISIBILITY_TIMEOUT,
    WAIT_TIME_SECONDS,
    sqs,
)
from app.llm import gerar_roteiro

SAIDA = Path(PASTA_SAIDA)


def processar(pedido: dict) -> None:
    destino = SAIDA / f"{pedido['id']}.md"

    # Idempotencia: SQS Standard entrega "pelo menos uma vez", entao a mesma
    # mensagem pode chegar duas vezes. Se o roteiro ja existe, nao gasta
    # outra chamada na OpenAI.
    if destino.exists():
        print(f"  [{pedido['id']}] ja processado, ignorando")
        return

    print(f"  [{pedido['id']}] chamando o LLM...")
    roteiro = gerar_roteiro(
        dias=pedido["dias"],
        criancas=pedido["criancas"],
        atividade=pedido["atividade"],
    )

    SAIDA.mkdir(exist_ok=True)
    destino.write_text(roteiro)
    print(f"  [{pedido['id']}] salvo em {destino}")


def main() -> None:
    print(f"Consumidor ativo. Long polling de {WAIT_TIME_SECONDS}s.")
    print("Ctrl+C para parar.\n")

    while True:
        resposta = sqs.receive_message(
            QueueUrl=QUEUE_URL,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=WAIT_TIME_SECONDS,
            VisibilityTimeout=VISIBILITY_TIMEOUT,
        )

        mensagens = resposta.get("Messages", [])
        if not mensagens:
            print("fila vazia")
            continue

        for mensagem in mensagens:
            pedido = json.loads(mensagem["Body"])
            print(f"recebido: {pedido['id']}")

            try:
                processar(pedido)
            except Exception as erro:
                # Nao apaga a mensagem: ela volta para a fila depois do
                # visibility timeout e outra tentativa acontece.
                print(f"  [{pedido['id']}] FALHOU: {erro}")
                continue

            # So apaga depois do sucesso. Esse delete e o "confirmei".
            sqs.delete_message(
                QueueUrl=QUEUE_URL,
                ReceiptHandle=mensagem["ReceiptHandle"],
            )
            print(f"  [{pedido['id']}] removido da fila")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nconsumidor parado")
