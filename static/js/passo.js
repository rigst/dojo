/* Tela do passo: a conversa que toma a coluna e o passo seguinte adiantado.
 *
 * Ao perguntar, a lista de critérios recolhe para uma linha e a conversa ocupa
 * a coluna; "Ver a lista" desfaz. No celular a conversa ocupa a tela toda, e
 * quem abre é a barra fixa de baixo. Tudo é uma classe no <body>: o CSS decide
 * o que cada largura mostra.
 */
(function () {
    "use strict";

    var tela = document.querySelector("[data-passo-tela]");
    if (!tela) return;
    var dojo = window.Dojo || {};
    var CLASSE = "conversa-aberta";

    function abrir() {
        document.body.classList.add(CLASSE);
        var fluxo = document.querySelector("[data-fluxo]");
        if (fluxo) fluxo.scrollTop = fluxo.scrollHeight;
        if (dojo.campoDoChat) dojo.campoDoChat.focus();
    }

    function fechar() {
        document.body.classList.remove(CLASSE);
        var lista = document.querySelector("[data-criterios]");
        if (lista) lista.scrollIntoView({ block: "nearest" });
    }

    document.querySelectorAll("[data-abrir-conversa]").forEach(function (botao) {
        botao.addEventListener("click", abrir);
    });
    document.querySelectorAll("[data-chat-fechar], [data-ver-lista]").forEach(function (botao) {
        botao.addEventListener("click", fechar);
    });
    document.addEventListener("keydown", function (e) {
        if (e.key === "Escape" && document.body.classList.contains(CLASSE)) fechar();
    });

    /* A caixa "Travou?" manda a pergunta para o mesmo chat. */
    var rapida = document.querySelector("[data-perguntar]");
    if (rapida) {
        rapida.addEventListener("submit", function (e) {
            e.preventDefault();
            var campo = rapida.querySelector("input");
            var texto = campo.value.trim();
            abrir();
            if (texto && dojo.perguntar) {
                campo.value = "";
                dojo.perguntar(texto);
            }
        });
    }
    var travado = document.querySelector("[data-travado-rapido]");
    if (travado) {
        travado.addEventListener("click", function () {
            abrir();
            if (dojo.travar) dojo.travar();
        });
    }

    /* O mentor adianta o passo seguinte enquanto a pessoa trabalha neste, para
     * ela não esperar quando concluir (ver projetos/views.py:passo_pre_gerar).
     * A URL só vem quando há o que adiantar; a resposta é sempre 204. */
    if (tela.dataset.preGerar) {
        fetch(tela.dataset.preGerar, {
            method: "POST",
            headers: { "X-CSRFToken": dojo.biscoito ? dojo.biscoito("csrftoken") : "" },
        }).catch(function () {});
    }
})();
