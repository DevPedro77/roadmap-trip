# roadmap-trip

> Gerador de roteiros de viagem personalizados usando LLM, via LangChain + OpenAI.

## O que é

Script em Python que monta um prompt a partir de parâmetros da viagem (duração, número de crianças, tipo de atividade) e pede a um modelo da OpenAI que gere o roteiro dia a dia.

Projeto de estudo: o foco é praticar `PromptTemplate` e `ChatOpenAI` do LangChain, não ser uma aplicação de produção.

## Pré-requisitos

- Python 3.12 (3.15 **não** funciona — `faiss-cpu` ainda não publica wheels para ela)
- Chave de API da OpenAI com crédito ativo

## Instalação

```bash
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Crie o `.env` a partir do exemplo e preencha sua chave:

```bash
cp .env.example .env
```

```env
OPENAI_API_KEY=sk-sua-chave-aqui
```

> ⚠️ **Atenção:** `.env` está no `.gitignore`. Nunca comite sua chave.

## Uso

```bash
source venv/bin/activate   # uma vez por sessão de terminal
python main.py
```

O script imprime o prompt montado e, abaixo, o roteiro gerado.

Para mudar o roteiro, edite as variáveis no topo de `main.py`:

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `numero_dias` | `7` | Duração da viagem em dias |
| `numero_criancas` | `1` | Quantidade de crianças na família |
| `atividade` | `"comida"` | Interesse que guia as sugestões |

## Variáveis de Ambiente

| Variável | Obrigatória | Descrição |
|----------|-------------|-----------|
| `OPENAI_API_KEY` | Sim | Chave da API da OpenAI, carregada via `python-dotenv` |

## Estrutura

```
roadmap-trip/
├── main.py           # entrypoint único
├── requirements.txt
├── docs/             # vazio — reservado para PDFs de uma etapa RAG futura
├── .env              # não versionado
└── .vscode/          # config do interpretador (ver nota abaixo)
```

## Notas de desenvolvimento

**Modelo usado:** `gpt-5.4-mini` (`main.py`). Alternativas validadas nesta conta: `gpt-4o-mini`, `gpt-4o`, `gpt-4.1`. Já `gpt-3.5-turbo` foi descontinuado e retorna `model_not_found`. Para listar os modelos disponíveis:

```bash
python -c "
from dotenv import load_dotenv; import os
from openai import OpenAI
load_dotenv()
print('\n'.join(sorted(m.id for m in OpenAI(api_key=os.getenv('OPENAI_API_KEY')).models.list())))
"
```

**Dependências ainda não usadas:** `faiss-cpu`, `pypdf` e `langchain-community` estão instalados mas não aparecem em `main.py`. São a base da etapa de RAG planejada (indexar PDFs em `docs/` e usar como contexto).

**Autocomplete no VS Code:** o Pylance precisa apontar para o venv do projeto. Se a pasta aberta no editor for a pai (`IA-agents/`), rode ⌘⇧P → *Python: Select Interpreter* e escolha `./roadmap-trip/venv/bin/python`.
