"""Prompt e modelo — fonte unica usada pelo consumidor e pelo main.py."""
from langchain.prompts import PromptTemplate
from langchain_openai import ChatOpenAI

from app.config import LLM_TIMEOUT, MODELO, OPENAI_API_KEY

modelo_de_prompt = PromptTemplate.from_template("""
  Crie um roteiro de Viagem de {dias} dias,
  para uma familia com {criancas} crianças,
  que gostam de {atividade}
  """)

llm = ChatOpenAI(
    model=MODELO,
    temperature=0.5,
    api_key=OPENAI_API_KEY,
    # Sem timeout, uma chamada travada passa do visibility timeout e a
    # mensagem volta pra fila -> o roteiro e gerado (e pago) duas vezes.
    timeout=LLM_TIMEOUT,
    # Erros transitorios (429, 5xx) sao retentados aqui, sem devolver a
    # mensagem pra fila.
    max_retries=2,
)


def montar_prompt(dias: int, criancas: int, atividade: str) -> str:
    return modelo_de_prompt.format(
        dias=dias, criancas=criancas, atividade=atividade
    )


def gerar_roteiro(dias: int, criancas: int, atividade: str) -> str:
    """Chama o LLM. E a parte lenta: 20-60s."""
    prompt = montar_prompt(dias, criancas, atividade)
    return str(llm.invoke(prompt).content)
