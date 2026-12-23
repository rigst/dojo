"""Os comportamentos que o redesenho trouxe, do jeito que uma pessoa usa.

Módulo próprio, com servidor e banco próprios (o fixture `servidor` é por
módulo): alguns destes testes arquivam projeto e removem passo, e não podem
mexer no banco dos caminhos principais de test_e2e.py.
"""

import pytest

from testes_navegador.conftest import abrir_encurtador

pytestmark = pytest.mark.e2e

CONVERSA = ".desk .conv"
BUSCA = "#tec-busca"
LINHA = "[data-passo-linha]"
LINHA_VISIVEL = LINHA + ":visible"
LIXEIRA = "form[data-remover] button"
EDITAR_PROJETO = "text=Editar o projeto"
ARQUIVADO = "text=Projeto arquivado."
NOVO = "/projetos/novo/"


def _passo_da_vez(pagina, servidor):
    abrir_encurtador(pagina, servidor)
    pagina.click("text=Ambiente virtual e primeira rota")
    pagina.wait_for_selector("[data-criterios]")


def test_circulo_dos_criterios_acompanha_cada_clique(autenticado, servidor):
    pagina = autenticado
    _passo_da_vez(pagina, servidor)
    caixas = pagina.locator("[data-criterio]")
    total = caixas.count()
    assert (
        pagina.inner_text(".chk [data-enso-criterios] + div p") == "Marque conforme for testando."
    )

    caixas.nth(0).check()
    assert pagina.locator(".bar [data-conferidos]").inner_text() == f"1 de {total} conferidos"
    assert pagina.locator(".chk [data-enso-criterios] .enso-tinta").count() == 1
    assert pagina.locator(".chk [data-enso-criterios] .selo").count() == 0

    for i in range(total):
        caixas.nth(i).check()
    assert pagina.locator(".chk [data-enso-criterios] .selo").count() == 1
    # Concluir antes já era permitido; com tudo marcado, ele vira o vermelho.
    assert "btn" in pagina.get_attribute("[data-concluir]", "class").split()

    # A marca mora no navegador e sobrevive ao F5.
    pagina.reload()
    assert (
        pagina.locator(".mini [data-conferidos]").inner_text() == f"{total} de {total} conferidos"
    )


def test_perguntar_recolhe_a_lista_e_ver_a_lista_desfaz(autenticado, servidor):
    pagina = autenticado
    _passo_da_vez(pagina, servidor)
    assert pagina.is_visible(".chk")
    assert not pagina.is_visible(CONVERSA)

    pagina.click("[data-travado-rapido]")
    assert pagina.is_visible(CONVERSA)
    assert not pagina.is_visible(".chk")
    assert pagina.is_visible(".mini")
    assert pagina.input_value("[data-pergunta]").startswith("Estou travado")

    pagina.click("[data-ver-lista]")
    assert pagina.is_visible(".chk")
    assert not pagina.is_visible(CONVERSA)


def test_celular_tem_barra_fixa_que_leva_ao_mentor(autenticado, servidor):
    pagina = autenticado
    pagina.set_viewport_size({"width": 390, "height": 844})
    _passo_da_vez(pagina, servidor)
    assert pagina.is_visible(".bar")
    assert not pagina.is_visible(".ask")
    assert pagina.evaluate("getComputedStyle(document.querySelector('.bar')).position") == "fixed"

    pagina.click(".bar [data-abrir-conversa]")
    caixa = pagina.locator(".desk").bounding_box()
    assert caixa["width"] == 390  # a conversa ocupa a tela toda
    assert not pagina.is_visible(".bar")


def test_busca_de_tecnologias_funciona_pelo_teclado(autenticado, servidor):
    pagina = autenticado
    pagina.goto(servidor + NOVO)
    assert not pagina.is_visible("[data-caixas]")

    pagina.click(BUSCA)
    pagina.keyboard.type("sqlit")
    assert pagina.get_attribute(BUSCA, "aria-expanded") == "true"
    visiveis = pagina.locator("#tec-lista [role=option]:visible")
    assert visiveis.count() == 1
    pagina.keyboard.press("Enter")

    etiqueta = pagina.locator("[data-escolhidas] button")
    assert etiqueta.count() == 1
    assert "SQLite" in etiqueta.inner_text()
    valor = etiqueta.get_attribute("data-valor")
    assert pagina.is_checked(f"[data-caixas] input[value='{valor}']")

    pagina.keyboard.press("Escape")
    assert pagina.get_attribute(BUSCA, "aria-expanded") == "false"
    pagina.keyboard.press("Backspace")
    assert etiqueta.count() == 0
    assert not pagina.is_checked(f"[data-caixas] input[value='{valor}']")


def test_frase_do_nivel_acompanha_a_escolha(autenticado, servidor):
    pagina = autenticado
    pagina.goto(servidor + NOVO)
    assert pagina.is_visible("text=Uma ideia nova por passo.")
    pagina.check("input[value=avancado]")
    assert pagina.is_visible("text=Vá direto ao que é difícil.")
    assert not pagina.is_visible("text=Uma ideia nova por passo.")


def test_espera_nao_gira_com_movimento_reduzido(autenticado, servidor):
    """O fixture `pagina` já emula prefers-reduced-motion."""
    pagina = autenticado
    pagina.goto(servidor + NOVO)
    pagina.fill("#id_objetivo", "Um conversor de unidades de linha de comando.")
    pagina.click("text=Criar e planejar")
    pagina.wait_for_selector(".gira .enso", state="attached")
    nome = pagina.evaluate("getComputedStyle(document.querySelector('.gira .enso')).animationName")
    assert nome == "none"


def test_remover_passo_tem_desfazer_e_so_apaga_quando_o_aviso_some(autenticado, servidor):
    pagina = autenticado
    abrir_encurtador(pagina, servidor)
    pagina.click("text=Editar o plano")
    pagina.wait_for_selector(LINHA)
    linhas = pagina.locator(LINHA_VISIVEL)
    antes = linhas.count()
    ultima = pagina.locator(LINHA).last
    titulo = ultima.locator("b").inner_text()

    ultima.locator(LIXEIRA).click()
    assert linhas.count() == antes - 1
    assert pagina.is_visible("text=removido.")
    pagina.click("text=Desfazer")
    assert linhas.count() == antes

    # De novo, agora deixando o aviso ir embora: aí sim vai ao servidor.
    ultima.locator(LIXEIRA).click()
    with pagina.expect_response(lambda r: "/remover/" in r.url and r.status == 204):
        pagina.click(".aviso .fecha")
    pagina.reload()
    assert pagina.locator(LINHA).count() == antes - 1
    assert titulo not in pagina.inner_text("main")


def test_remover_passo_concluido_pede_confirmacao(autenticado, servidor):
    pagina = autenticado
    _passo_da_vez(pagina, servidor)
    pagina.click("text=Concluir o passo")
    pagina.wait_for_selector("text=Liberado:")
    abrir_encurtador(pagina, servidor)
    pagina.click("text=Editar o plano")
    pagina.wait_for_selector(LINHA)
    antes = pagina.locator(LINHA_VISIVEL).count()

    perguntas = []
    pagina.once("dialog", lambda d: (perguntas.append(d.message), d.dismiss()))
    pagina.locator(LINHA).first.locator(LIXEIRA).click()
    assert perguntas
    assert "concluído" in perguntas[0]
    assert pagina.locator(LINHA_VISIVEL).count() == antes


def test_arquivar_mostra_desfazer_no_painel(autenticado, servidor):
    pagina = autenticado
    abrir_encurtador(pagina, servidor)
    pagina.click(EDITAR_PROJETO)
    pagina.click("text=Arquivar projeto")
    pagina.wait_for_selector(ARQUIVADO)
    assert pagina.is_visible(".aviso >> text=Desfazer")

    # Na aba de arquivados não tem aviso.
    pagina.goto(f"{servidor}/?arquivados=1")
    assert not pagina.is_visible(ARQUIVADO)

    pagina.goto(f"{servidor}/")
    assert not pagina.is_visible(ARQUIVADO)  # uma vez só
    pagina.goto(f"{servidor}/?arquivados=1")
    pagina.click("text=Encurtador de links")
    pagina.click(EDITAR_PROJETO)
    pagina.click("text=Desarquivar projeto")
    abrir_encurtador(pagina, servidor)


def test_desfazer_do_arquivamento_traz_de_volta(autenticado, servidor):
    pagina = autenticado
    abrir_encurtador(pagina, servidor)
    pagina.click(EDITAR_PROJETO)
    pagina.click("text=Arquivar projeto")
    pagina.click(".aviso >> text=Desfazer")
    pagina.wait_for_selector("text=Projeto de volta ao painel.")
    abrir_encurtador(pagina, servidor)
