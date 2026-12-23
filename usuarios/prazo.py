"""O prazo do link de troca de senha, em palavras.

O Django guarda o prazo em segundos (`PASSWORD_RESET_TIMEOUT`, três dias por
padrão). A tela de "link enviado" diz quanto tempo ele vale lendo daqui, para
o texto não passar a mentir quando alguém mudar o settings.
"""

from django.conf import settings

HORA = 3600
DIA = 24 * HORA


def _unidade(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"


def em_palavras(segundos: int) -> str:
    """3 dias, 1 dia e 12 horas, 2 horas. Abaixo de uma hora, em minutos."""
    if segundos < HORA:
        return _unidade(max(1, round(segundos / 60)), "minuto", "minutos")
    dias, resto = divmod(int(segundos), DIA)
    horas = round(resto / HORA)
    if horas == 24:
        dias, horas = dias + 1, 0
    partes = []
    if dias:
        partes.append(_unidade(dias, "dia", "dias"))
    if horas:
        partes.append(_unidade(horas, "hora", "horas"))
    return " e ".join(partes)


def prazo_do_link() -> str:
    return em_palavras(settings.PASSWORD_RESET_TIMEOUT)
