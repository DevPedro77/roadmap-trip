"""Consumidor: tira pedidos da fila, gera o roteiro e salva em disco."""
import os
import signal
import tempfile
from pathlib import Path
from types import FrameType

from app.config import (
    PASTA_SAIDA,
    QUEUE_URL,
    VISIBILITY_TIMEOUT,
    WAIT_TIME_SECONDS,
    sqs,
)
from app.llm import gerar_roteiro
from app.log import configurar
from app.pedido import Pedido, PedidoInvalido

log = configurar("consumer")
SAIDA = Path(PASTA_SAIDA)

_parar = False


def _pedir_parada(signum: int, _frame: FrameType | None) -> None:
    """Termina o ciclo atual antes de sair, em vez de abortar no meio."""
    global _parar
    _parar = True
    log.info("sinal %s recebido, encerrando apos o ciclo atual", signum)


def salvar(pedido_id: str, roteiro: str) -> Path:
    """Escreve de forma atomica.

    Sem isso, um crash no meio da escrita deixaria um arquivo parcial que a
    checagem de idempotencia leria como "ja processado".
    """
    SAIDA.mkdir(exist_ok=True)
    destino = SAIDA / f"{pedido_id}.md"

    fd, temporario = tempfile.mkstemp(dir=SAIDA, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as fh:
            fh.write(roteiro)
            fh.flush()
            os.fsync(fh.fileno())
        # mkstemp cria com 0600; alinha com o padrao de arquivo comum.
        os.chmod(temporario, 0o644)
        os.replace(temporario, destino)
    except BaseException:
        Path(temporario).unlink(missing_ok=True)
        raise

    return destino


def processar(pedido: Pedido) -> None:
    destino = SAIDA / f"{pedido.id}.md"

    # Idempotencia: SQS Standard entrega "pelo menos uma vez", entao a mesma
    # mensagem pode chegar duas vezes. Se o roteiro ja existe, nao gasta
    # outra chamada na OpenAI.
    if destino.exists():
        log.info("[%s] ja processado, ignorando", pedido.id)
        return

    log.info(
        "[%s] gerando: %sd / %s criancas / %s",
        pedido.id, pedido.dias, pedido.criancas, pedido.atividade,
    )
    roteiro = gerar_roteiro(pedido.dias, pedido.criancas, pedido.atividade)
    caminho = salvar(pedido.id, roteiro)
    log.info("[%s] salvo em %s (%d bytes)", pedido.id, caminho, len(roteiro))


def _apagar(recibo: str) -> None:
    sqs.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=recibo)


def ciclo() -> int:
    """Um receive. Devolve quantas mensagens foram tratadas."""
    resposta = sqs.receive_message(
        QueueUrl=QUEUE_URL,
        MaxNumberOfMessages=1,
        WaitTimeSeconds=WAIT_TIME_SECONDS,
        VisibilityTimeout=VISIBILITY_TIMEOUT,
        AttributeNames=["ApproximateReceiveCount"],
    )

    mensagens = resposta.get("Messages", [])
    for mensagem in mensagens:
        tentativa = mensagem.get("Attributes", {}).get(
            "ApproximateReceiveCount", "?"
        )

        try:
            pedido = Pedido.de_json(mensagem["Body"])
        except PedidoInvalido as erro:
            # Erro permanente: retentar nao resolve. Nao apaga — a DLQ
            # recolhe depois do maxReceiveCount e a mensagem fica guardada
            # para inspecao.
            log.error("mensagem invalida (tentativa %s): %s", tentativa, erro)
            continue

        try:
            processar(pedido)
        except Exception:
            # Erro transitorio (OpenAI fora, rede, disco). Nao apaga: a
            # mensagem volta pra fila depois do visibility timeout.
            log.exception(
                "[%s] falhou na tentativa %s, voltara para a fila",
                pedido.id, tentativa,
            )
            continue

        # Esse delete e o "confirmei". So acontece apos o sucesso.
        _apagar(mensagem["ReceiptHandle"])
        log.info("[%s] removido da fila", pedido.id)

    return len(mensagens)


def main() -> None:
    signal.signal(signal.SIGINT, _pedir_parada)
    signal.signal(signal.SIGTERM, _pedir_parada)

    log.info(
        "consumidor ativo | long polling %ss | visibility %ss",
        WAIT_TIME_SECONDS, VISIBILITY_TIMEOUT,
    )

    while not _parar:
        try:
            if ciclo() == 0:
                log.debug("fila vazia")
        except Exception:
            # Falha no proprio SQS: loga e continua. O long polling de 20s
            # ja serve de intervalo entre tentativas.
            log.exception("erro ao consultar a fila")

    log.info("consumidor encerrado")


if __name__ == "__main__":
    main()
