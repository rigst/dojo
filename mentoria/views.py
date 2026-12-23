import asyncio
import time

from asgiref.sync import sync_to_async
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET

from core import sse
from core.mixins import obter_do_usuario
from core.templatetags.prosa import prosa
from ia import motor, preparo
from ia.contabilidade import QuotaExcedida, registrar_uso, verificar_quota
from mentoria import servicos
from projetos.models import Passo, Projeto

# Teto do que cabe numa pergunta. Não é sobre custo. É sobre o aluno colar um
# arquivo inteiro no chat: o mentor orienta, não faz leitura de repositório.
MAX_PERGUNTA = 6000

# Intervalo mínimo entre duas pinturas da resposta ao vivo, em segundos. Cada
# pintura renderiza a resposta inteira até ali, então pintar a cada pedaço do
# modelo (dezenas por segundo) seria trabalho e tráfego quadráticos para uma
# diferença que ninguém vê.
INTERVALO_PINTURA = 0.1


class RespostaAoVivo:
    """O que o mentor já escreveu, e o HTML que a tela mostra enquanto ele escreve.

    O HTML sai do mesmo filtro `prosa` que a página usa depois de recarregar.
    Antes, o chat.js tinha um markdown próprio, menor, e a mesma resposta
    aparecia com `*asterisco*` ao vivo e em itálico no F5. Duas implementações
    de markdown divergem sempre; uma só não tem como divergir.
    """

    def __init__(self):
        self.partes = []
        self._pintado_em = float("-inf")
        self._pendente = False

    @property
    def texto(self):
        return "".join(self.partes)

    def _quadro(self, agora):
        self._pendente = False
        self._pintado_em = agora
        return sse.quadro("delta", {"html": str(prosa(self.texto))})

    def somar(self, pedaco):
        """Guarda o pedaço e devolve o quadro a enviar, ou None se ainda é cedo."""
        self.partes.append(pedaco)
        self._pendente = True
        agora = time.monotonic()
        if agora - self._pintado_em < INTERVALO_PINTURA:
            return None
        return self._quadro(agora)

    def resto(self):
        """O quadro com o que chegou depois da última pintura, se chegou algo."""
        return self._quadro(time.monotonic()) if self._pendente else None


@require_GET
@login_required
def chat(request, pk):
    projeto = obter_do_usuario(Projeto, request.user, pk=pk)
    conversa = servicos.obter_conversa_geral(projeto)
    return render(
        request,
        "mentoria/chat.html",
        {"projeto": projeto, "mensagens": conversa.mensagens.all()},
    )


@require_GET
async def stream(request, pk):
    """Responde à pergunta do aluno, token a token.

    A view é `async` de ponta a ponta: cada conversa aberta é uma conexão
    parada esperando o modelo, e em WSGI isso prenderia um worker inteiro por
    conversa.
    """
    usuario = await request.auser()
    if not usuario.is_authenticated:
        raise Http404

    pergunta = (request.GET.get("pergunta") or "").strip()[:MAX_PERGUNTA]
    if not pergunta:
        return HttpResponseBadRequest("pergunta vazia")

    projeto = await sync_to_async(get_object_or_404)(Projeto, pk=pk, usuario=usuario)

    passo = None
    passo_id = request.GET.get("passo")
    if passo_id:
        passo = await sync_to_async(
            lambda: (
                Passo.objects.do_usuario(usuario)
                .filter(pk=passo_id)
                .select_related("etapa__plano__projeto")
                .first()
            )
        )()

    # Cada passo tem a conversa dele, separada das outras; sem passo em foco, é
    # a conversa geral do projeto (ver mentoria/models.py:Conversa).
    conversa = await sync_to_async(
        lambda: (
            servicos.obter_conversa_do_passo(passo)
            if passo
            else servicos.obter_conversa_geral(projeto)
        )
    )()

    async def eventos():
        try:
            await sync_to_async(verificar_quota)(usuario)
        except QuotaExcedida as erro:
            yield sse.quadro("erro", {"mensagem": str(erro)})
            return

        await sync_to_async(servicos.registrar_pergunta)(conversa, pergunta, passo)
        historico = await sync_to_async(servicos.historico_para_api)(conversa)
        pedido = await sync_to_async(preparo.para_conversa)(projeto, passo, historico, usuario)

        ao_vivo = RespostaAoVivo()
        uso = None
        stop_reason = ""
        erro_texto = ""

        try:
            async for evento in motor.conversar(pedido, usuario):
                if evento["tipo"] == "delta":
                    if quadro := ao_vivo.somar(evento["texto"]):
                        yield quadro
                elif evento["tipo"] == "ferramenta":
                    yield sse.quadro("ferramenta", {"nome": evento["nome"]})
                elif evento["tipo"] == "fim":
                    uso = evento["uso"]
                    stop_reason = evento.get("stop_reason", "")
        except asyncio.CancelledError:
            # A aba fechou no meio da resposta. O que já veio foi gerado e
            # cobrado: gravar o parcial é o que impede o gasto invisível.
            await sync_to_async(servicos.registrar_resposta)(
                conversa, ao_vivo.texto, passo, uso, stop_reason, erro="cancelado"
            )
            raise
        except Exception as falha:
            erro_texto = str(falha)

        mensagem = await sync_to_async(servicos.registrar_resposta)(
            conversa, ao_vivo.texto, passo, uso, stop_reason, erro_texto
        )
        if uso is not None:
            await sync_to_async(registrar_uso)(usuario, uso)

        if erro_texto:
            yield sse.quadro("erro", {"mensagem": erro_texto})
        else:
            if quadro := ao_vivo.resto():
                yield quadro
            yield sse.quadro(
                "fim",
                {"id": mensagem.pk, "custo": str(mensagem.custo_usd)},
            )

    return sse.resposta(eventos())
