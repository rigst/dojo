"""O círculo de progresso só anda para a frente.

A prova tem duas metades. A primeira percorre o app de verdade: os serviços
que o mentor usa para criar passo, as views de concluir, inserir e remover, e
lê o círculo do banco a cada evento. A segunda sorteia milhares de sequências
sobre a conta pura, para cobrir as ordens que ninguém pensaria em escrever.

O único evento que pode baixar o valor é remover um passo já concluído (e o
seu irmão, inserir passo numa etapa que já tinha acabado, que a reabre): nos
dois foi o aluno que desfez o próprio progresso, e o círculo mostra isso.
"""

import random

import pytest
from django.contrib.auth import get_user_model
from django.template import Context, Template

from ia.schemas import EtapaEsboco, PassoGerado, PassoSeguinteGerado, PlanoInicialGerado
from projetos import enso
from projetos.models import Passo, Projeto
from projetos.progresso import etapas_do_plano, situacao
from projetos.servicos import salvar_plano_inicial, salvar_proximo_passo

CONCLUIR = "/projetos/passo/{}/concluir/"
REMOVER = "/projetos/passo/{}/remover/"


def _passo(titulo="Um passo"):
    return PassoGerado(
        titulo=titulo,
        o_que_fazer="faça",
        como_fazer="assim",
        teoria="porque",
        criterios_aceite=["c"],
    )


@pytest.fixture
def aluno(db):
    # Sem senha: a suíte entra com force_login, e senha literal em teste é o
    # tipo de coisa que o scanner de segredos aponta.
    return get_user_model().objects.create_user("aluno-enso")


@pytest.fixture
def projeto(aluno):
    projeto = Projeto.objects.create(usuario=aluno, objetivo="Um encurtador de links.")
    gerado = PlanoInicialGerado(
        titulo="Encurtador",
        subtitulo="Links curtos",
        resumo="Do servidor ao deploy.",
        etapas=[EtapaEsboco(titulo=t) for t in ("Servidor", "Guardar", "Cara")],
        primeiro_passo=_passo("Primeira rota"),
    )
    salvar_plano_inicial(projeto, gerado, "fake")
    return projeto


def _valor(projeto):
    plano = Projeto.objects.get(pk=projeto.pk).plano_ativo
    return enso.tinta(etapas_do_plano(plano))


def _aberto(projeto):
    return Passo.objects.filter(
        etapa__plano__projeto=projeto, status=Passo.Status.DISPONIVEL
    ).first()


def _mentor_cria(projeto, fecha=False):
    """O mesmo caminho do `passo_preparar`/`passo_pre_gerar`: o passo nasce na
    primeira etapa ainda aberta, e o mentor pode fechá-la junto."""
    from projetos.servicos import etapa_pendente

    etapa = etapa_pendente(projeto.plano_ativo)
    salvar_proximo_passo(etapa, PassoSeguinteGerado(passo=_passo(), etapa_concluida=fecha))


def _passo_novo(client, projeto, etapa_ordem):
    etapa = projeto.plano_ativo.etapas.get(ordem=etapa_ordem)
    resposta = client.post(
        f"/projetos/etapa/{etapa.pk}/passo/novo/",
        {"titulo": "Inserido", "o_que_fazer": "x", "como_fazer": "y", "teoria": "z"},
    )
    assert resposta.status_code == 302


def test_o_circulo_nunca_volta_no_caminho_real(client, aluno, projeto):
    client.force_login(aluno)
    valores = [_valor(projeto)]

    def anotar():
        valores.append(_valor(projeto))

    def concluir():
        client.post(CONCLUIR.format(_aberto(projeto).pk))
        anotar()

    concluir()  # 1.1 feito; a etapa 1 segue aberta, esperando o mentor
    _mentor_cria(projeto)  # 1.2 criado (o próximo, preparado em segundo plano)
    anotar()
    _mentor_cria(projeto, fecha=True)  # 1.3 adiantado, e a etapa fecha com 1.2 e 1.3 por fazer
    anotar()
    _passo_novo(client, projeto, 1)  # inserido pelo "Editar o plano" na etapa de agora
    anotar()
    _passo_novo(client, projeto, 3)  # e numa etapa que ainda nem começou
    anotar()
    inserido = Passo.objects.get(etapa__plano__projeto=projeto, etapa__ordem=1, titulo="Inserido")
    client.post(REMOVER.format(inserido.pk))  # removido antes de ser feito
    anotar()
    concluir()  # 1.2
    concluir()  # 1.3: a etapa 1 acaba e o círculo chega à fatia da 2
    _mentor_cria(projeto, fecha=True)  # 2.1, já fechando a etapa 2
    anotar()
    concluir()  # 2.1
    while _aberto(projeto):
        concluir()

    assert valores == sorted(valores), valores
    assert valores[0] < valores[-1]


def test_remover_passo_concluido_e_o_que_pode_baixar(client, aluno, projeto):
    """Aqui foi o aluno que desfez o próprio progresso, e o círculo mostra."""
    client.force_login(aluno)
    feito = _aberto(projeto)
    client.post(CONCLUIR.format(feito.pk))
    antes = _valor(projeto)

    client.post(REMOVER.format(feito.pk))
    assert _valor(projeto) < antes


# ---------------------------------------------------------------------------
# A conta pura, contra sequências sorteadas
# ---------------------------------------------------------------------------


def _atual(etapas):
    return next(
        (i for i, (k, tot, fechada) in enumerate(etapas) if not (fechada and tot and k >= tot)),
        None,
    )


def _evento(etapas, rnd):
    """Aplica um evento possível no app e devolve o nome dele, ou None."""
    abertas = [i for i, (_, _, fechada) in enumerate(etapas) if not fechada]
    atual = _atual(etapas)
    escolha = rnd.choice(["concluir", "criar", "fechar", "inserir", "remover"])
    if escolha == "concluir":
        # Em qualquer etapa: um passo adiantado da etapa seguinte também abre.
        candidatas = [i for i, (k, tot, _) in enumerate(etapas) if k < tot]
        alvo, delta = (rnd.choice(candidatas), (1, 0)) if candidatas else (None, None)
    elif escolha == "criar":
        alvo, delta = (abertas[0], (0, 1)) if abertas else (None, None)
    elif escolha == "fechar":
        if abertas:
            k, tot, _ = etapas[abertas[0]]
            etapas[abertas[0]] = (k, tot, True)
        return escolha if abertas else None
    elif escolha == "inserir":
        # Na etapa de agora ou depois dela. Antes dela a etapa já acabou, e
        # inserir ali a reabre (ver o teste de baixo).
        alvo = rnd.randrange(atual, len(etapas)) if atual is not None else None
        delta = (0, 1)
    else:
        candidatas = [i for i, (k, tot, _) in enumerate(etapas) if tot > k]
        alvo, delta = (rnd.choice(candidatas), (0, -1)) if candidatas else (None, None)
    if alvo is None or delta is None:
        return None
    k, tot, fechada = etapas[alvo]
    etapas[alvo] = (k + delta[0], tot + delta[1], fechada)
    return escolha


def test_o_circulo_nunca_volta_em_sequencias_sorteadas():
    rnd = random.Random(20261223)
    for _ in range(3000):
        etapas = [(0, 1, False)] + [(0, 0, False)] * rnd.randint(1, 4)
        valor = enso.tinta(etapas)
        historico = []
        for _ in range(rnd.randint(1, 40)):
            nome = _evento(etapas, rnd)
            if nome is None:
                continue
            historico.append(nome)
            novo = enso.tinta(etapas)
            assert novo >= valor - 1e-12, (historico, etapas)
            valor = novo


def test_inserir_numa_etapa_que_ja_acabou_a_reabre():
    """A outra forma de o aluno desfazer o próprio progresso: o passo novo
    ainda não foi feito, então a etapa deixou de estar completa."""
    antes = enso.tinta([(2, 2, True), (0, 1, False)])
    depois = enso.tinta([(2, 3, True), (0, 1, False)])
    assert depois < antes


@pytest.mark.parametrize(
    ("etapas", "esperado"),
    [
        ([(0, 1, False), (0, 0, False)], 0.0),
        ([(1, 1, False), (0, 0, False)], 0.25),  # 1/2 da primeira metade
        ([(1, 2, True), (0, 0, False)], 0.25),  # fechar não muda o feito
        ([(2, 2, True), (0, 0, False)], 0.5),  # o último passo da etapa fechada vai a 1
        ([(2, 2, True), (2, 2, True)], 1.0),
    ],
)
def test_a_conta_do_readme(etapas, esperado):
    assert enso.tinta(etapas) == pytest.approx(esperado)


def test_o_passo_de_agora_cobre_a_fatia_seguinte():
    conta = enso.fatias([(1, 3, True), (0, 0, False)])
    assert conta.agora_ini == pytest.approx(0.25)
    assert conta.agora_fim == pytest.approx(1 / 3)
    assert enso.fatias([(1, 1, True)]).agora_ini is None


def test_situacao_diz_etapa_e_passo_e_nao_passo_de_total(aluno, projeto):
    s = situacao(projeto.plano_ativo)
    assert s.texto == "Etapa 1 de 3, passo 1.1"
    assert "de 1" not in s.texto.split("passo")[1]


def test_o_desenho_e_o_mesmo_a_cada_carga(projeto):
    molde = Template("{% load enso %}{% anel_do_plano plano 432 rotulos=True %}")
    contexto = {"plano": projeto.plano_ativo}
    primeira = molde.render(Context(contexto))
    enso.anel.cache_clear()
    assert molde.render(Context(contexto)) == primeira
    assert 'aria-label="Etapa 1 de 3, passo 1.1 em andamento"' in primeira
    assert 'fill="var(--shu-tx)">1.1</text>' in primeira


def test_titulo_do_circulo_e_escapado():
    svg = enso.anel(64, 0.5, titulo='"><script>')
    assert "<script>" not in svg
    assert "&quot;&gt;&lt;script&gt;" in svg


def test_estados_dos_criterios_um_por_marcacao(projeto):
    passo = _aberto(projeto)
    passo.criterios_aceite = ["a", "b", "c"]
    html = Template("{% load enso %}{% estados_dos_criterios passo %}").render(
        Context({"passo": passo})
    )
    assert html.count("<template data-enso-estado=") == 4
    # Só o estado completo leva o selo.
    assert html.count('class="selo"') == 1
