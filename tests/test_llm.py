from app.llm import montar_prompt


def test_prompt_inclui_os_tres_parametros():
    prompt = montar_prompt(dias=5, criancas=2, atividade="jiujitsu")
    assert "5 dias" in prompt
    assert "2 crianças" in prompt
    assert "jiujitsu" in prompt


def test_prompt_nao_deixa_placeholder():
    prompt = montar_prompt(dias=1, criancas=0, atividade="praia")
    assert "{" not in prompt
