/* O relógio das telas de espera ("0 min 42 s"). Existe para a espera não
 * parecer travada; quem usa é planejar.js e passo_gerando.js. */
(function () {
    "use strict";
    window.Dojo = window.Dojo || {};
    window.Dojo.relogio = function (destino) {
        var inicio = Date.now();
        function escrever() {
            var s = Math.round((Date.now() - inicio) / 1000);
            destino.textContent = Math.floor(s / 60) + " min " + (s % 60) + " s";
        }
        escrever();
        var id = setInterval(escrever, 1000);
        return function parar() { clearInterval(id); };
    };
})();
