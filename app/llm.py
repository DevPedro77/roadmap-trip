"""Prompt e modelo — fonte unica usada pelo consumidor e pelo main.py."""
import os

from dotenv import load_dotenv
from langchain.prompts import PromptTemplate
from langchain_openai import ChatOpenAI

load_dotenv()

MODELO = "gpt-5.4-mini"

modelo_de_prompt = PromptTemplate.from_template("""
  Crie um roteiro de Viagem de {dias} dias,
  para uma familia com {criancas} crianças,
  que gostam de {atividade}
  """)

llm = ChatOpenAI(
    model=MODELO,
    temperature=0.5,
    api_key=os.getenv("OPENAI_API_KEY"),
)


def montar_prompt(dias: int, criancas: int, atividade: str) -> str:
    return modelo_de_prompt.format(
        dias=dias, criancas=criancas, atividade=atividade
    )


def gerar_roteiro(dias: int, criancas: int, atividade: str) -> str:
    """Chama o LLM. E a parte lenta: 20-60s."""
    prompt = montar_prompt(dias, criancas, atividade)
    return str(llm.invoke(prompt).content)
