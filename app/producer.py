"""Produtor: coloca um pedido de roteiro na fila e termina na hora."""
import json
import sys
import uuid

from app.config import QUEUE_URL, sqs


def enviar_pedido(dias: int, criancas: int, atividade: str) -> str:
    pedido_id = str(uuid.uuid4())[:8]

    # A mensagem carrega a INTENCAO (os parametros), nunca o resultado.
    corpo = {
        "id": pedido_id,
        "dias": dias,
        "criancas": criancas,
        "atividade": atividade,
    }

    sqs.send_message(QueueUrl=QUEUE_URL, MessageBody=json.dumps(corpo))
    return pedido_id


def main() -> None:
    dias = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    criancas = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    atividade = sys.argv[3] if len(sys.argv) > 3 else "comida"

    pedido_id = enviar_pedido(dias, criancas, atividade)

    print(f"Pedido {pedido_id} enfileirado.")
    print(f"  {dias} dias | {criancas} criança(s) | {atividade}")
    print(f"\nResultado vai aparecer em: roteiros/{pedido_id}.md")


if __name__ == "__main__":
    main()
