"""O círculo de progresso (ensō), portado de handoff/apps/dojo/assets/enso.py.

Os passos de uma etapa nascem aos poucos (ver servicos.etapa_pendente), então o
total de passos muda no meio do projeto. Por isso o círculo é dividido por
etapa, que é fixa desde o plano inicial: cada etapa ocupa uma fatia igual.

Dentro da fatia, o passo q (1, 2, 3...) termina em q / (q + 1), e o último
passo de uma etapa fechada (`passos_prontos`) termina em 1. A conta é a mesma
para etapa aberta e fechada, e é ela que impede o círculo de voltar quando o
mentor adianta um passo (`passo_pre_gerar`) ou alguém insere um passo pelo
"Editar o plano": "concluídos / total" faria 2 de 3 virar 2 de 4.

O desenho é determinístico: a semente fixa dá o mesmo traço a cada carga. As
cores vêm das variáveis do CSS, então o tema escuro não precisa de outro SVG.
"""

import math
import random
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import lru_cache

from django.utils.html import format_html, format_html_join
from django.utils.safestring import SafeString

# (passos concluídos, passos existentes, etapa fechada), na ordem do plano.
Etapa = tuple[int, int, bool]
Ponto = tuple[float, float]

VOLTA = 2 * math.pi
INICIO = -math.pi / 2  # meio-dia: o traço começa no alto, como o da marca
COR_TINTA = "var(--tx)"
FEITO, AGORA, FALTA = "feito", "agora", "falta"
ESTADOS_DO_ROTULO = {FEITO: "--tx", AGORA: "--shu-tx", FALTA: "--tx3"}


@dataclass(frozen=True)
class Fatias:
    """O resultado da conta, tudo em fração de volta (0 a 1)."""

    tinta: float
    agora_ini: float | None
    agora_fim: float | None
    marcas: tuple[float, ...]


def _fim_do_passo(q: int, existentes: int, fechada: bool) -> float:
    """Onde o passo q termina, como fração da fatia da etapa."""
    if fechada and existentes and q >= existentes:
        return 1.0
    return q / (q + 1)


def _completa(concluidos: int, existentes: int, fechada: bool) -> bool:
    return bool(fechada and existentes and concluidos >= existentes)


def fatias(etapas: Sequence[Etapa]) -> Fatias:
    """Quanto do círculo é tinta, onde fica o passo de agora e as marcas de etapa."""
    n = len(etapas)
    tinta = 0.0
    agora: tuple[float, float] | None = None
    marcas: list[float] = []
    for i, (k, tot, fechada) in enumerate(etapas):
        base = i / n
        if agora is None:
            tinta = base + _fim_do_passo(k, tot, fechada) / n
            if not _completa(k, tot, fechada):
                agora = (tinta, base + _fim_do_passo(k + 1, tot, fechada) / n)
        marcas.append(base)
        if fechada:
            marcas += [base + _fim_do_passo(q, tot, fechada) / n for q in range(1, tot)]
    ini, fim = agora if agora else (None, None)
    return Fatias(tinta, ini, fim, tuple(marcas))


def tinta(etapas: Sequence[Etapa]) -> float:
    """Só o valor do progresso. É o número que o teste de monotonia vigia."""
    return fatias(etapas).tinta if etapas else 0.0


def rotulos(etapas: Sequence[Etapa]) -> list[tuple[float, str, str]]:
    """Os números em volta do círculo grande: (fração, texto, estado).

    Etapa fechada ganha um rótulo por passo; etapa aberta, só o do passo de
    agora (se for ela) ou o número da etapa, porque os passos dela ainda não
    existem.
    """
    conta = fatias(etapas)
    n = len(etapas)
    saida: list[tuple[float, str, str]] = []
    for i, (k, tot, fechada) in enumerate(etapas):
        if fechada:
            saida += [_rotulo_de_passo(conta, i, n, q, k, tot) for q in range(tot)]
        elif conta.agora_ini is not None and i / n <= conta.agora_ini < (i + 1) / n:
            meio = (conta.agora_ini + (conta.agora_fim or conta.agora_ini)) / 2
            saida.append((meio, f"{i + 1}.{k + 1}", AGORA))
        else:
            saida.append(((i + 0.5) / n, str(i + 1), FALTA))
    return saida


def _rotulo_de_passo(conta: Fatias, i: int, n: int, q: int, k: int, tot: int):
    ini = _fim_do_passo(q, tot, True)
    fim = _fim_do_passo(q + 1, tot, True)
    if q < k:
        estado = FEITO
    elif conta.agora_ini is not None and abs((i + ini) / n - conta.agora_ini) < 1e-6:
        estado = AGORA
    else:
        estado = FALTA
    return ((i + (ini + fim) / 2) / n, f"{i + 1}.{q + 1}", estado)


# ---------------------------------------------------------------------------
# Desenho
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class _Geometria:
    centro: float
    raio: float  # raio da linha central do traço
    espessura: float

    def ponto(self, angulo: float, raio: float) -> Ponto:
        return (self.centro + raio * math.cos(angulo), self.centro + raio * math.sin(angulo))


def _fio(pontos: Iterable[Ponto]) -> str:
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pontos)


def _cerdas_da_tinta(g: _Geometria, tinta: float, rnd: random.Random) -> list[SafeString]:
    """O traço feito: várias cerdas paralelas que secam e falham no fim."""
    fim = INICIO + VOLTA * tinta
    vao = min(1, fim - INICIO)
    n = max(10, int(g.espessura * 1.5))
    caminhos = []
    for b in range(n):
        u = b / (n - 1) * 2 - 1
        e = abs(u)
        st = INICIO + rnd.uniform(-0.012, 0.02) + e**4 * 0.05
        if tinta >= 0.999:
            en = fim - (0.12 + rnd.uniform(0, 0.22) + e * 0.05)
        else:
            en = fim - (rnd.uniform(0, 0.10) * vao + e**2 * 0.05 * vao)
        partes = _partes_da_cerda(g, tinta, rnd, st, en, u, e)
        largura = g.espessura / n * rnd.uniform(1.9, 2.8)
        caminhos.append(_traco("".join(map(_fio, partes)), COR_TINTA, largura))
    return caminhos


def _partes_da_cerda(g, tinta, rnd, st, en, u, e) -> list[list[Ponto]]:
    partes: list[list[Ponto]] = []
    seg: list[Ponto] = []
    seco = 0
    passos = max(12, int((en - st) * g.raio / 4))
    for k in range(passos + 1):
        t = k / passos
        a = st + (en - st) * t
        w = (1 - 0.38 * t * (tinta if tinta > 0.4 else 0.6)) * (1 + 0.05 * math.sin(a * 2 + 1))
        if seco > 0:
            seco -= 1
        elif rnd.random() < 0.001 + 0.16 * t**6 * (0.5 + e):
            seco = rnd.randint(2, 7)
        if seco and t > 0.06:
            if len(seg) > 1:
                partes.append(seg)
            seg = []
        else:
            raio = g.raio + u * g.espessura / 2 * w + math.sin(a * 1.3) * g.espessura * 0.03
            seg.append(g.ponto(a, raio))
    if len(seg) > 1:
        partes.append(seg)
    return partes


def _cerdas_de_agora(g: _Geometria, ini: float, fim: float, semente: int) -> list[SafeString]:
    """O passo de agora, em vermelhão: um traço mais fino que só cobre a fatia dele."""
    folga = min(0.05, (fim - ini) * VOLTA * 0.12)
    b0 = INICIO + VOLTA * ini + folga
    b1 = INICIO + VOLTA * fim - folga
    largura_total = g.espessura * 0.62
    n = max(8, int(largura_total * 1.3))
    rnd = random.Random(semente + 1)
    vao = b1 - b0
    caminhos = []
    for b in range(n):
        u = b / (n - 1) * 2 - 1
        e = abs(u)
        st = b0 + (rnd.uniform(0, 0.02) + e**4 * 0.06) * min(1, vao)
        en = b1 - (rnd.uniform(0, 0.10) + e**2 * 0.05) * min(1, vao)
        pontos = [
            g.ponto(st + (en - st) * k / 24, g.raio + u * largura_total / 2 * (1 - 0.35 * k / 24))
            for k in range(25)
        ]
        largura = largura_total / n * rnd.uniform(1.7, 2.4)
        caminhos.append(_traco(_fio(pontos), "var(--shu)", largura))
    return caminhos


def _traco(d: str, cor: str, largura: float) -> SafeString:
    return format_html(
        '<path d="{}" fill="none" stroke="{}" stroke-width="{}" stroke-linecap="round"/>',
        d,
        cor,
        f"{largura:.2f}",
    )


def _abertura(tam: int, titulo: str) -> SafeString:
    molde = '<svg class="enso" viewBox="0 0 {0} {0}" width="{0}" height="{0}" focusable="false" '
    if titulo:
        return format_html(molde + 'role="img" aria-label="{1}">', tam, titulo)
    return format_html(molde + 'aria-hidden="true">', tam)


def _base(g: _Geometria, tinta: float, marcas: Sequence[float]) -> list[SafeString]:
    """O fio do que falta e as marcas de etapa ainda não alcançadas.

    `non-scaling-stroke` porque o mesmo desenho é mostrado menor do que nasceu
    (o círculo dos critérios aparece em 120 e em 48 pixels): sem isso o fio
    afinaria até sumir.
    """
    s = [
        format_html(
            '<circle cx="{0}" cy="{0}" r="{1}" fill="none" stroke="{2}" stroke-opacity=".28" '
            'vector-effect="non-scaling-stroke"/>',
            f"{g.centro:g}",
            f"{g.raio:.1f}",
            COR_TINTA,
        )
    ]
    for m in marcas:
        if m > tinta + 0.001:
            a = INICIO + VOLTA * m
            d = _fio([g.ponto(a, g.raio - 5), g.ponto(a, g.raio + 5)])
            s.append(format_html('<path d="{}" stroke="{}" stroke-opacity=".5"/>', d, COR_TINTA))
    return s


def _textos(g: _Geometria, raio_externo: float, rotulos_: Sequence[tuple[float, str, str]]):
    s = []
    for f, txt, estado in rotulos_:
        x, y = g.ponto(INICIO + VOLTA * f, raio_externo + 36)
        s.append(
            format_html(
                '<text class="enso-rotulo" x="{}" y="{}" text-anchor="middle" fill="var({})">{}</text>',
                f"{x:.1f}",
                f"{y + 5:.1f}",
                ESTADOS_DO_ROTULO[estado],
                txt,
            )
        )
    return s


@lru_cache(maxsize=256)
def anel(
    tam: int,
    tinta: float,
    ini: float | None = None,
    fim: float | None = None,
    marcas: tuple[float, ...] = (),
    rotulos: tuple[tuple[float, str, str], ...] = (),
    esp: float = 0.19,
    semente: int = 7,
    miolo: str = "",
    titulo: str = "",
) -> SafeString:
    """O SVG do círculo, já seguro para o template: cada pedaço passa pelo
    `format_html`. `miolo` só entra sem escape se vier marcado como seguro (o
    selo, montado em templatetags/enso.py); texto comum é escapado.

    Guardado em cache: os argumentos são todos imutáveis e o desenho de 432
    pixels passa de dez mil pontos, que não vale recalcular a cada tela.
    """
    pad = 60 if rotulos else 2
    raio_externo = tam / 2 - pad
    espessura = raio_externo * esp
    g = _Geometria(centro=tam / 2, raio=raio_externo - espessura / 2, espessura=espessura)
    s: list[str] = [_abertura(tam, titulo), *_base(g, tinta, marcas)]
    if tinta > 0:
        tinta_ = format_html_join(
            "", "{}", ((c,) for c in _cerdas_da_tinta(g, tinta, random.Random(semente)))
        )
        s.append(format_html('<g class="enso-tinta">{}</g>', tinta_))
    if ini is not None and fim is not None:
        s += _cerdas_de_agora(g, ini, fim, semente)
    s += _textos(g, raio_externo, rotulos)
    s.append(miolo)
    return format_html("{}</svg>", format_html_join("", "{}", ((p,) for p in s)))
