"""Versao sincrona: pede e espera na mesma execucao.

Mantido como referencia para comparar com o fluxo assincrono via SQS
(app/producer.py + app/consumer.py). Note que aqui voce fica parado
esperando a OpenAI responder.
"""
from app.llm import gerar_roteiro, montar_prompt

numero_dias = 7
numero_criancas = 1
atividade = "comida"

print("Prompt:", montar_prompt(numero_dias, numero_criancas, atividade))
print(gerar_roteiro(numero_dias, numero_criancas, atividade))
