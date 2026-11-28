"""Validacao do corpo da mensagem.

Separado de proposito: a validacao roda ANTES da chamada ao LLM, entao
mensagem malformada nao gasta dinheiro em nenhuma das tentativas.
"""
import json
from dataclasses import dataclass


class PedidoInvalido(Exception):
    """Erro permanente: retentar nao resolve. Vai para a DLQ."""


@dataclass(frozen=True)
class Pedido:
    id: str
    dias: int
    criancas: int
    atividade: str

    @classmethod
    def de_json(cls, corpo: str) -> "Pedido":
        try:
            dados = json.loads(corpo)
        except json.JSONDecodeError as erro:
            raise PedidoInvalido(f"corpo nao e JSON valido: {erro}") from erro

        if not isinstance(dados, dict):
            raise PedidoInvalido("corpo deveria ser um objeto JSON")

        faltando = {"id", "dias", "criancas", "atividade"} - dados.keys()
        if faltando:
            raise PedidoInvalido(f"campos ausentes: {sorted(faltando)}")

        try:
            dias = int(dados["dias"])
            criancas = int(dados["criancas"])
        except (TypeError, ValueError) as erro:
            raise PedidoInvalido("dias e criancas devem ser numeros") from erro

        if not 1 <= dias <= 60:
            raise PedidoInvalido(f"dias fora da faixa 1-60: {dias}")
        if not 0 <= criancas <= 20:
            raise PedidoInvalido(f"criancas fora da faixa 0-20: {criancas}")

        pedido_id = str(dados["id"]).strip()
        # O id virou nome de arquivo: barra ou .. permitiria escrever fora
        # da pasta de saida.
        if not pedido_id or not pedido_id.replace("-", "").replace("_", "").isalnum():
            raise PedidoInvalido(f"id invalido: {pedido_id!r}")

        atividade = str(dados["atividade"]).strip()
        if not atividade:
            raise PedidoInvalido("atividade vazia")

        return cls(pedido_id, dias, criancas, atividade)

    def para_json(self) -> str:
        return json.dumps(
            {
                "id": self.id,
                "dias": self.dias,
                "criancas": self.criancas,
                "atividade": self.atividade,
            }
        )
