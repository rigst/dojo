"""404 e 500: a mesma tela, sem menu, só com a marca no topo."""

import re
from pathlib import Path

from django.template import Context, loader

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"


def test_500_renderiza_sem_contexto_nenhum():
    """A 500 aparece quando algo já quebrou: não pode depender de usuário,
    sessão nem context processor, senão vira página em branco."""
    html = loader.get_template("500.html").template.render(Context())
    assert "Algo quebrou do nosso lado" in html
    assert 'class="menu"' not in html
    assert 'class="so-marca"' in html


def test_404_segue_o_molde_da_500(client, settings, db):
    settings.DEBUG = False
    settings.ALLOWED_HOSTS = ["testserver"]
    html = client.get("/nao/existe/").content.decode()
    assert "Não há nada aqui" in html
    assert 'class="menu"' not in html
    assert 'class="so-marca"' in html


def _sem_comentarios(texto):
    texto = re.sub(r"{% comment %}.*?{% endcomment %}", "", texto, flags=re.S)
    return re.sub(r"{#.*?#}", "", texto, flags=re.S)


def test_molde_de_erro_nao_le_usuario_nem_request():
    fonte = _sem_comentarios((TEMPLATES / "erro.html").read_text())
    assert "user" not in fonte
    assert "request" not in fonte


def test_nenhum_travessao_nas_telas():
    """Regra de texto do app: nada de travessão na interface. Comentário de
    template não chega à tela, então fica de fora da conta."""
    for arquivo in TEMPLATES.rglob("*.html"):
        assert "—" not in _sem_comentarios(arquivo.read_text()), arquivo
