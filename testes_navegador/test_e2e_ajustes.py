"""Os ajustes feitos depois da primeira publicação.

Módulo próprio, com servidor e banco próprios (o fixture `servidor` é por
módulo): a conversa grava mensagens e o tema da conta muda no meio, e nada
disso pode vazar para as telas dos outros módulos.
"""

import pytest

from testes_navegador.conftest import abrir_encurtador, definir_tema

pytestmark = pytest.mark.e2e

LARGURAS = (390, 360, 320)

# Quanto o documento passa da janela. Zero é o único valor aceitável: um pixel
# a mais já deixa a tela inteira arrastar de lado no dedo.
SOBRA_HORIZONTAL = "document.documentElement.scrollWidth - document.documentElement.clientWidth"


def _sobra(pagina):
    return pagina.evaluate(SOBRA_HORIZONTAL)


@pytest.mark.parametrize("tema", ["claro", "escuro"])
def test_painel_nao_rola_de_lado_no_celular(autenticado, servidor, tema):
    pagina = autenticado
    definir_tema(pagina, servidor, tema)
    for largura in LARGURAS:
        pagina.set_viewport_size({"width": largura, "height": 800})
        pagina.goto(f"{servidor}/")
        pagina.wait_for_selector("text=Seus projetos")
        assert _sobra(pagina) == 0, f"painel rola de lado em {largura}px no tema {tema}"
        botao = pagina.locator(".head .btn2").bounding_box()
        assert botao["x"] + botao["width"] <= largura, (
            f"Novo projeto passa da margem em {largura}px"
        )
    definir_tema(pagina, servidor, "claro")


def _telas_do_encurtador(pagina, servidor):
    """O endereço de cada tela que a conta de exemplo alcança."""
    abrir_encurtador(pagina, servidor)
    projeto = pagina.url
    pagina.click("text=Ambiente virtual e primeira rota")
    pagina.wait_for_selector("[data-criterios]")
    passo = pagina.url
    return [
        f"{servidor}/",
        f"{servidor}/projetos/novo/",
        f"{servidor}/conta/",
        projeto,
        projeto + "editar/",
        projeto + "excluir/",
        projeto + "planejar/",
        projeto + "plano/editar/",
        projeto + "plano/v1/",
        projeto + "chat/",
        passo,
        passo + "editar/",
        passo + "revisoes/",
    ]


def test_nenhuma_tela_rola_de_lado_no_celular(autenticado, servidor):
    pagina = autenticado
    telas = _telas_do_encurtador(pagina, servidor)
    for largura in LARGURAS[1:]:
        pagina.set_viewport_size({"width": largura, "height": 800})
        for tela in telas:
            pagina.goto(tela)
            assert _sobra(pagina) == 0, f"{tela} rola de lado em {largura}px"


def test_telas_sem_login_nao_rolam_de_lado_no_celular(pagina, servidor):
    for largura in LARGURAS[1:]:
        pagina.set_viewport_size({"width": largura, "height": 800})
        for caminho in ("/conta/entrar/", "/conta/criar/", "/termos/", "/privacidade/"):
            pagina.goto(servidor + caminho)
            assert _sobra(pagina) == 0, f"{caminho} rola de lado em {largura}px"


OBJETIVO = "textarea[name=objetivo]"
LONGO = (
    "Tornar o serviço usável por alguém que não seja você, com uma página que aceita a URL, "
    "mostra o endereço curto e explica o erro quando a URL não vale, e deixá-lo pronto "
    "para rodar fora da sua máquina, com variáveis de ambiente e um servidor de verdade."
)

# Quanto do texto fica escondido dentro do campo. Zero quer dizer que tudo o
# que foi escrito está à vista, sem rolar por dentro.
CORTADO = "(el) => el.scrollHeight - el.clientHeight"
TODOS_INTEIROS = (
    "() => [...document.querySelectorAll('textarea[name=objetivo]')]"
    ".every((el) => el.scrollHeight <= el.clientHeight)"
)


def _editar_plano(pagina, servidor):
    abrir_encurtador(pagina, servidor)
    pagina.goto(pagina.url + "plano/editar/")
    pagina.wait_for_selector(OBJETIVO)


def _conferir_que_cresce(pagina):
    for largura in (1440, 390, 320):
        pagina.set_viewport_size({"width": largura, "height": 900})
        # O evento de resize chega ao script um quadro depois da troca de
        # largura; a medida só vale depois dele.
        pagina.wait_for_function(TODOS_INTEIROS, timeout=3000)

    campo = pagina.locator(OBJETIVO).first
    campo.fill("Ter algo de pé.")
    antes = campo.bounding_box()["height"]
    campo.fill(LONGO)
    assert campo.bounding_box()["height"] > antes
    assert campo.evaluate(CORTADO) <= 0
    # Os controles continuam com pelo menos 48px de altura.
    assert pagina.locator(".et form.etapa .btn2").first.bounding_box()["height"] >= 48


def test_objetivo_da_etapa_cresce_com_o_texto(autenticado, servidor):
    pagina = autenticado
    _editar_plano(pagina, servidor)
    assert pagina.evaluate("CSS.supports('field-sizing', 'content')")
    _conferir_que_cresce(pagina)

    pagina.set_viewport_size({"width": 1440, "height": 900})
    pagina.locator(".et form.etapa .btn2").first.click()
    pagina.wait_for_selector("text=Etapa atualizada.")
    assert pagina.locator(OBJETIVO).first.input_value() == LONGO
    assert pagina.locator(OBJETIVO).first.evaluate(CORTADO) <= 0


def test_objetivo_cresce_tambem_sem_field_sizing(autenticado, servidor):
    """O navegador que não conhece field-sizing cai na medida do JavaScript."""
    pagina = autenticado

    def sem_field_sizing(rota):
        resposta = rota.fetch()
        css = resposta.text() + "\ntextarea { field-sizing: fixed !important; }\n"
        rota.fulfill(response=resposta, body=css)

    pagina.route("**/dojo.css*", sem_field_sizing)
    pagina.add_init_script(
        """(() => {
            const original = CSS.supports.bind(CSS);
            CSS.supports = (...args) => !String(args[0]).startsWith("field-sizing") && original(...args);
        })();"""
    )
    _editar_plano(pagina, servidor)
    assert not pagina.evaluate("CSS.supports('field-sizing', 'content')")
    assert (
        pagina.locator(OBJETIVO).first.evaluate("(el) => getComputedStyle(el).fieldSizing")
        == "fixed"
    )
    _conferir_que_cresce(pagina)


ULTIMA_RESPOSTA = ".fluxo .ele:last-child .prosa"


def _resposta_ao_vivo_e_recarregada(pagina):
    """Espera o stream terminar e devolve o HTML da resposta antes e depois do F5."""
    pagina.wait_for_selector(".fluxo .ele:last-child:not(.escrevendo) .prosa em", timeout=60000)
    ao_vivo = pagina.inner_html(ULTIMA_RESPOSTA)
    texto_fora_do_codigo = pagina.locator(ULTIMA_RESPOSTA).evaluate(
        """(el) => {
            const copia = el.cloneNode(true);
            copia.querySelectorAll("code").forEach((c) => c.remove());
            return copia.textContent;
        }"""
    )
    pagina.reload()
    pagina.wait_for_selector(ULTIMA_RESPOSTA + " em", state="attached")
    return ao_vivo, pagina.inner_html(ULTIMA_RESPOSTA), texto_fora_do_codigo


def _conferir_igual(ao_vivo, recarregada, texto_fora_do_codigo):
    assert ao_vivo == recarregada
    assert "<em>antes</em>" in ao_vivo
    assert "<code>*args</code>" in ao_vivo
    assert "def criar(*campos, **opcoes):" in ao_vivo
    assert "<li>" in ao_vivo
    # Fora de código, nenhum asterisco do markdown sobrou na tela.
    assert "*" not in texto_fora_do_codigo


def test_conversa_do_projeto_mostra_ao_vivo_o_mesmo_que_no_f5(autenticado, servidor):
    pagina = autenticado
    abrir_encurtador(pagina, servidor)
    pagina.goto(pagina.url + "chat/")
    pagina.fill("[data-pergunta]", "Por que olhar a migration antes?")
    pagina.press("[data-pergunta]", "Enter")
    _conferir_igual(*_resposta_ao_vivo_e_recarregada(pagina))


def test_conversa_do_passo_mostra_ao_vivo_o_mesmo_que_no_f5(autenticado, servidor):
    pagina = autenticado
    abrir_encurtador(pagina, servidor)
    pagina.click("text=Ambiente virtual e primeira rota")
    pagina.fill("#pergunta-rapida", "Por que preciso de ambiente virtual?")
    pagina.click("[data-perguntar] button[type=submit]")
    ao_vivo, recarregada, fora = _resposta_ao_vivo_e_recarregada(pagina)
    _conferir_igual(ao_vivo, recarregada, fora)
