/* Tela de espera enquanto o mentor prepara o próximo passo.
 *
 * Sempre abre a conexão ao carregar: tanto a primeira vez (redirecionada por
 * `passo_concluir`) quanto uma retomada depois de F5 caem aqui e disparam o
 * mesmo stream. O servidor decide sozinho se ainda há o que gerar (ver
 * projetos/views.py:passo_gerar_stream).
 */
(function () {
    "use strict";

    var caixa = document.querySelector("[data-passo-gerando]");
    if (!caixa) return;

    var estado = caixa.querySelector("[data-estado]");
    var decorrido = caixa.querySelector("[data-decorrido]");
    var erro = caixa.querySelector("[data-erro]");
    var espera = caixa.querySelector("[data-espera]");

    var parar = window.Dojo.relogio(decorrido);

    function mostrarErro(mensagem) {
        parar();
        espera.hidden = true;
        erro.hidden = false;
        erro.textContent = mensagem;
    }

    var fonte = new EventSource(caixa.dataset.stream);

    fonte.addEventListener("fim", function (e) {
        parar();
        fonte.close();
        estado.textContent = "Pronto. Abrindo o passo…";
        window.location = JSON.parse(e.data).url;
    });

    fonte.addEventListener("erro", function (e) {
        fonte.close();
        mostrarErro(JSON.parse(e.data).mensagem);
    });

    fonte.onerror = function () {
        if (fonte.readyState === EventSource.CLOSED) {
            mostrarErro("A conexão caiu antes de o passo ficar pronto. Recarregue a página para tentar de novo.");
        }
    };
})();
