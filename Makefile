.PHONY: install setup test consumer producer sync clean

install:
	python3.12 -m venv venv
	./venv/bin/pip install -q --upgrade pip
	./venv/bin/pip install -q -r requirements.txt

setup:
	./venv/bin/python -m scripts.setup_queue

test:
	./venv/bin/python -m pytest -q

consumer:
	./venv/bin/python -m app.consumer

producer:
	./venv/bin/python -m app.producer $(or $(DIAS),7) $(or $(CRIANCAS),1) $(or $(ATIVIDADE),comida)

sync:
	./venv/bin/python main.py

clean:
	rm -rf __pycache__ app/__pycache__ tests/__pycache__ scripts/__pycache__ .pytest_cache
