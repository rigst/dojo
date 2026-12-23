import pytest

from usuarios.prazo import em_palavras


@pytest.mark.parametrize(
    ("segundos", "texto"),
    [
        (259200, "3 dias"),  # o padrão do Django
        (86400, "1 dia"),
        (129600, "1 dia e 12 horas"),
        (7200, "2 horas"),
        (3600, "1 hora"),
        (1800, "30 minutos"),
        (86399, "1 dia"),  # arredonda para cima, e não "0 dias e 24 horas"
    ],
)
def test_prazo_em_palavras(segundos, texto):
    assert em_palavras(segundos) == texto


def test_tela_de_link_enviado_le_o_prazo_do_settings(client, db, settings):
    settings.PASSWORD_RESET_TIMEOUT = 2 * 3600
    conteudo = client.get("/conta/senha/recuperar/enviado/").content.decode()
    assert "Ele vale por 2 horas." in conteudo

    settings.PASSWORD_RESET_TIMEOUT = 3 * 86400
    conteudo = client.get("/conta/senha/recuperar/enviado/").content.decode()
    assert "Ele vale por 3 dias." in conteudo
