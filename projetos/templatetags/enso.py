"""O círculo de progresso nos templates.

    {% load enso %}
    {% anel_do_plano plano 432 rotulos=True %}   o círculo do projeto
    {% with s=plano|situacao %}{{ s.texto }}{% endwith %}   "Etapa 2 de 3, passo 2.1"
    {% anel_dos_criterios passo %}               o pequeno, dos critérios do passo
    {% estados_dos_criterios passo %}            os mesmos, um por marcação possível
    {% anel_fixo 240 0 0 .3 %}                   desenho solto (espera, vazio, erro)

O SVG já sai de projetos/enso.py marcado como seguro, montado com
`format_html`: nenhum texto entra nele sem escape.
"""

from django import template
from django.utils.html import format_html, format_html_join
from django.utils.safestring import SafeString

from projetos import enso
from projetos.progresso import Situacao
from projetos.progresso import situacao as ler_situacao

register = template.Library()

# Semente e espessura do círculo dos critérios, iguais às do kit.
SEMENTE_CRITERIOS = 5
ESP_CRITERIOS = 0.2
TAM_CRITERIOS = 120


def _selo(tam: int) -> SafeString:
    centro = tam / 2
    return format_html(
        '<text class="selo" x="{}" y="{}" text-anchor="middle">済</text>',
        f"{centro:g}",
        f"{centro + 16:g}",
    )


@register.filter
def situacao(plano) -> Situacao:
    return ler_situacao(plano)


def _titulo_do_plano(s: Situacao) -> str:
    if s.concluido:
        return "Plano concluído"
    if s.passo_atual is not None:
        return f"{s.texto} em andamento"
    return s.texto


@register.simple_tag
def anel_do_plano(plano, tam=432, rotulos=False, semente=7, esp=0.19, titulo=None):
    """`titulo=""` deixa o círculo mudo para o leitor de tela, quando o texto
    ao lado já diz o mesmo (as linhas do painel)."""
    s = ler_situacao(plano)
    if titulo is None:
        titulo = _titulo_do_plano(s)
    if not s.etapas:
        return enso.anel(tam, 0.0, titulo=titulo)
    conta = enso.fatias(s.etapas)
    grande = tam > 100
    return enso.anel(
        tam,
        conta.tinta,
        conta.agora_ini,
        conta.agora_fim,
        conta.marcas if grande else (),
        tuple(enso.rotulos(s.etapas)) if rotulos else (),
        esp=esp,
        semente=semente,
        miolo=_selo(tam) if s.concluido and grande else "",
        titulo=titulo,
    )


def _criterios(marcados: int, total: int) -> SafeString:
    fracao = marcados / total
    agora = (fracao, (marcados + 1) / total) if marcados < total else (None, None)
    return enso.anel(
        TAM_CRITERIOS,
        fracao,
        *agora,
        esp=ESP_CRITERIOS,
        semente=SEMENTE_CRITERIOS,
        miolo=_selo(TAM_CRITERIOS) if marcados == total else "",
    )


@register.simple_tag
def anel_dos_criterios(passo):
    """O estado de quem ainda não marcou nada (ou de passo já concluído). O
    navegador troca pelo estado certo assim que lê as marcas guardadas."""
    total = len(passo.criterios_aceite or [])
    if not total:
        return ""
    marcados = total if passo.status == passo.Status.CONCLUIDO else 0
    return _criterios(marcados, total)


@register.simple_tag
def estados_dos_criterios(passo):
    """Um <template> por quantidade de critérios marcados, de 0 a todos.

    A marcação mora só no navegador (static/js/criterios.js), mas o desenho
    continua sendo um só, o daqui: em vez de reescrever o pincel em JavaScript,
    o servidor manda os estados prontos e o script mostra o que vale.
    """
    total = len(passo.criterios_aceite or [])
    return format_html_join(
        "",
        '<template data-enso-estado="{}">{}</template>',
        ((k, _criterios(k, total)) for k in range(total + 1)),
    )


@register.simple_tag
def anel_fixo(tam, tinta, ini=None, fim=None, titulo=""):
    return enso.anel(int(tam), float(tinta), ini, fim, titulo=titulo)
