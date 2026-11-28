import pytest

from app.pedido import Pedido, PedidoInvalido

VALIDO = '{"id":"abc123","dias":3,"criancas":2,"atividade":"jiujitsu"}'


def test_aceita_pedido_valido():
    pedido = Pedido.de_json(VALIDO)
    assert pedido.id == "abc123"
    assert pedido.dias == 3
    assert pedido.criancas == 2
    assert pedido.atividade == "jiujitsu"


def test_ida_e_volta():
    pedido = Pedido(id="x1", dias=5, criancas=0, atividade="praia")
    assert Pedido.de_json(pedido.para_json()) == pedido


@pytest.mark.parametrize(
    "corpo",
    [
        "nao e json",
        "[]",
        "{}",
        '{"id":"a","dias":3,"criancas":1}',
        '{"id":"a","dias":"muitos","criancas":1,"atividade":"x"}',
        '{"id":"a","dias":0,"criancas":1,"atividade":"x"}',
        '{"id":"a","dias":999,"criancas":1,"atividade":"x"}',
        '{"id":"a","dias":3,"criancas":-1,"atividade":"x"}',
        '{"id":"","dias":3,"criancas":1,"atividade":"x"}',
        '{"id":"a","dias":3,"criancas":1,"atividade":"  "}',
    ],
)
def test_rejeita_invalidos(corpo):
    with pytest.raises(PedidoInvalido):
        Pedido.de_json(corpo)


@pytest.mark.parametrize("id_malicioso", ["../fora", "a/b", "../../etc/passwd"])
def test_rejeita_id_que_escapa_da_pasta(id_malicioso):
    corpo = (
        '{"id":"%s","dias":3,"criancas":1,"atividade":"x"}' % id_malicioso
    )
    with pytest.raises(PedidoInvalido):
        Pedido.de_json(corpo)
