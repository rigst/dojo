/* Tema antes da primeira pintura. Carregado síncrono no <head>.
 *
 * Quem está autenticado e escolheu um tema já recebe o data-tema do servidor.
 * Quem não escolheu (ou não entrou) segue o que guardou no navegador e, sem
 * isso, o sistema. Resolver o "auto" aqui deixa o CSS com um único bloco de
 * cores do escuro, e o alternador sabe sempre em que tema está.
 */
(function () {
    "use strict";
    var raiz = document.documentElement;
    if (raiz.dataset.tema) return;
    var escolha = null;
    if (raiz.dataset.temaFonte !== "servidor") {
        try { escolha = localStorage.getItem("dojo-tema"); } catch {}
    }
    if (escolha !== "claro" && escolha !== "escuro") {
        escolha = window.matchMedia("(prefers-color-scheme: dark)").matches ? "escuro" : "claro";
    }
    raiz.dataset.tema = escolha;
})();
