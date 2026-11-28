"""Produtor: coloca um pedido de roteiro na fila e termina na hora."""
import sys
import uuid

from app.config import QUEUE_URL, sqs
from app.log import configurar
from app.pedido import Pedido

log = configurar("producer")


def enviar_pedido(dias: int, criancas: int, atividade: str) -> str:
    # A mensagem carrega a INTENCAO (os parametros), nunca o resultado.
    # Validar aqui evita colocar lixo na fila.
    pedido = Pedido(
        id=str(uuid.uuid4())[:8],
        dias=dias,
        criancas=criancas,
        atividade=atividade,
    )
    corpo = pedido.para_json()
    Pedido.de_json(corpo)  # garante que o consumidor vai aceitar

    sqs.send_message(QueueUrl=QUEUE_URL, MessageBody=corpo)
    log.info(
        "[%s] enfileirado: %sd / %s criancas / %s",
        pedido.id, dias, criancas, atividade,
    )
    return pedido.id


def main() -> None:
    dias = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    criancas = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    atividade = sys.argv[3] if len(sys.argv) > 3 else "comida"

    pedido_id = enviar_pedido(dias, criancas, atividade)
    print(f"\nResultado vai aparecer em: roteiros/{pedido_id}.md")


if __name__ == "__main__":
    main()
