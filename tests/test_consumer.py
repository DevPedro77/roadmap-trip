from pathlib import Path

import pytest

from app import consumer
from app.pedido import Pedido

PEDIDO = Pedido(id="t1", dias=3, criancas=1, atividade="comida")


@pytest.fixture
def saida(tmp_path, monkeypatch):
    monkeypatch.setattr(consumer, "SAIDA", tmp_path)
    return tmp_path


def test_salvar_escreve_o_conteudo(saida):
    destino = consumer.salvar("t1", "roteiro aqui")
    assert destino.read_text() == "roteiro aqui"


def test_salvar_nao_deixa_temporario(saida):
    consumer.salvar("t1", "x")
    assert [p.name for p in saida.iterdir()] == ["t1.md"]


def test_salvar_falho_nao_cria_arquivo_parcial(saida, monkeypatch):
    def explode(*_args, **_kwargs):
        raise OSError("disco cheio")

    monkeypatch.setattr(consumer.os, "replace", explode)

    with pytest.raises(OSError):
        consumer.salvar("t1", "conteudo")

    # Nem o destino nem sobras temporarias.
    assert list(saida.iterdir()) == []


def test_processar_chama_o_llm_uma_vez(saida, monkeypatch):
    chamadas = []

    def falso_gerar(dias, criancas, atividade):
        chamadas.append((dias, criancas, atividade))
        return "roteiro gerado"

    monkeypatch.setattr(consumer, "gerar_roteiro", falso_gerar)

    consumer.processar(PEDIDO)
    assert chamadas == [(3, 1, "comida")]
    assert (saida / "t1.md").read_text() == "roteiro gerado"


def test_processar_e_idempotente(saida, monkeypatch):
    """Entrega duplicada do SQS nao deve gerar segunda chamada paga."""
    chamadas = []
    monkeypatch.setattr(
        consumer,
        "gerar_roteiro",
        lambda *a: chamadas.append(a) or "roteiro",
    )

    consumer.processar(PEDIDO)
    consumer.processar(PEDIDO)

    assert len(chamadas) == 1
