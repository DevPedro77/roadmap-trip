from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from dotenv import load_dotenv
import os

load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")


numero_dias = 7
numero_criancas = 1
atividade = "comida"

modelo_de_prompt = PromptTemplate.from_template("""
  Crie um roteiro de Viagem de {dias} dias,
  para uma familia com {numero_criancas} crianças,
  que gostam de {atividade}
  """)

prompt = modelo_de_prompt.format(
  dias = numero_dias,
  numero_criancas = numero_criancas,
  atividade = atividade
)

llm = ChatOpenAI(
  model="gpt-5.4-mini",
  temperature=0.5,
  api_key = api_key
)


print("Prompt:", prompt)
response = llm.invoke(prompt)
print(response.content)
