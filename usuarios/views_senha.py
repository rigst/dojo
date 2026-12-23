from django.contrib.auth import views as auth_views

from usuarios.prazo import prazo_do_link


class LinkEnviado(auth_views.PasswordResetDoneView):
    """A tela de "verifique seu e-mail", com o prazo real do link."""

    template_name = "usuarios/senha_enviado.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["prazo_do_link"] = prazo_do_link()
        return contexto
