/* "O que ela entrega" cresce com o texto.
 *
 * O CSS resolve com `field-sizing: content`; isto é só para o navegador que
 * ainda não o conhece. A altura é medida do conteúdo, por isso vai pelo CSSOM
 * e não por classe (o mesmo do campo do chat, em static/js/chat.js).
 */
(function () {
    "use strict";

    if (window.CSS && CSS.supports("field-sizing", "content")) return;

    function ajustar(campo) {
        campo.style.height = "auto";
        /* scrollHeight não conta a borda, e o campo é border-box. */
        campo.style.height = campo.scrollHeight + campo.offsetHeight - campo.clientHeight + "px";
    }

    var campos = document.querySelectorAll("textarea[data-cresce]");
    campos.forEach(function (campo) {
        ajustar(campo);
        campo.addEventListener("input", function () { ajustar(campo); });
    });
    /* Largura nova quebra o texto em outro ponto: girar o celular muda a altura. */
    window.addEventListener("resize", function () { campos.forEach(ajustar); });
})();

/* Editar o plano: remover passo com "Desfazer".
 *
 * A lixeira some com a linha na hora e mostra o aviso por 8 segundos. O
 * passo só é apagado de verdade quando o aviso some (prazo ou X) ou quando a
 * página muda; "Desfazer" devolve a linha e nada vai ao servidor. Sem
 * JavaScript, o formulário posta direto, como sempre.
 */
(function () {
    "use strict";

    var modelo = document.querySelector("[data-aviso-remover]");
    var dojo = window.Dojo || {};
    if (!modelo || !dojo.aviso) return;

    var PRAZO = 8000;
    var pendentes = [];

    function renumerar(secao) {
        var linhas = Array.prototype.filter.call(
            secao.querySelectorAll("[data-passo-linha]"),
            function (linha) { return !linha.hidden; }
        );
        linhas.forEach(function (linha, i) {
            linha.querySelector("[data-numero]").textContent = secao.dataset.etapa + "." + (i + 1);
            linha.querySelector("[data-mover=cima]").disabled = i === 0;
            linha.querySelector("[data-mover=baixo]").disabled = i === linhas.length - 1;
        });
    }

    function apagar(pendente) {
        var i = pendentes.indexOf(pendente);
        if (i === -1) return Promise.resolve();
        pendentes.splice(i, 1);
        pendente.linha.remove();
        dojo.fecharAviso(pendente.aviso, "apagou");
        /* keepalive: o pedido sobrevive à troca de página que o disparou. */
        return fetch(pendente.forma.action, {
            method: "POST",
            body: new FormData(pendente.forma),
            headers: { "X-Dojo-Em-Segundo-Plano": "1" },
            keepalive: true,
        }).catch(function () {});
    }

    function apagarTodos() {
        return Promise.all(pendentes.slice().map(apagar));
    }

    function desfazer(pendente) {
        var i = pendentes.indexOf(pendente);
        if (i === -1) return;
        pendentes.splice(i, 1);
        pendente.linha.hidden = false;
        renumerar(pendente.secao);
        dojo.fecharAviso(pendente.aviso, "desfez");
        pendente.linha.querySelector("[data-remover] button").focus();
    }

    document.querySelectorAll("form[data-remover]").forEach(function (forma) {
        forma.addEventListener("submit", function (e) {
            e.preventDefault();
            var linha = forma.closest("[data-passo-linha]");
            var secao = forma.closest("[data-etapa]");
            var numero = linha.querySelector("[data-numero]").textContent;
            var pendente = { forma: forma, linha: linha, secao: secao };
            linha.hidden = true;
            renumerar(secao);
            pendente.aviso = dojo.aviso(modelo, "Passo " + numero + " removido.", PRAZO);
            pendente.aviso.querySelector("[data-desfazer]").addEventListener("click", function () {
                desfazer(pendente);
            });
            pendente.aviso.addEventListener("dojo:aviso-fechado", function (ev) {
                if (ev.detail === "prazo" || ev.detail === "fechou") apagar(pendente);
            });
            pendentes.push(pendente);
            pendente.aviso.querySelector("[data-desfazer]").focus();
        });
    });

    /* Sair da página com remoção pendente: a remoção vai primeiro, para a
     * tela seguinte (o projeto, outro formulário desta) já vir sem o passo. */
    document.addEventListener("click", function (e) {
        var link = e.target.closest("a[href]");
        if (!link || !pendentes.length || e.defaultPrevented) return;
        e.preventDefault();
        apagarTodos().then(function () { window.location = link.href; });
    });
    document.addEventListener("submit", function (e) {
        var forma = e.target;
        if (forma.matches("[data-remover]") || !pendentes.length || e.defaultPrevented) return;
        e.preventDefault();
        apagarTodos().then(function () { forma.submit(); });
    });
    window.addEventListener("pagehide", apagarTodos);
})();
