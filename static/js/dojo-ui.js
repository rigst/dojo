/* Dojo. Comportamentos que toda tela usa: avisos que se dispensam, o menu do
 * celular, o alternador de tema, barras de progresso e o estado de envio dos
 * botões.
 *
 * Nada aqui escreve style inline no HTML: posição e largura que dependem de
 * dado chegam em data-* e viram estilo pelo CSSOM, que a CSP permite.
 */
(function () {
    "use strict";

    var DOJO = (window.Dojo = window.Dojo || {});
    var movimentoReduzido = window.matchMedia("(prefers-reduced-motion: reduce)");

    /* Barras de progresso: a largura vem em data-pct. */
    function preencherBarras(raiz) {
        (raiz || document).querySelectorAll("[data-pct]").forEach(function (el) {
            var pct = Math.max(0, Math.min(100, parseFloat(el.dataset.pct) || 0));
            el.style.width = pct + "%";
        });
    }

    /* Envio em curso: o botão para de aceitar clique. Sem isso, formulário
     * lento vira dois registros iguais. */
    function marcarEnvio() {
        document.addEventListener("submit", function (e) {
            if (e.defaultPrevented) return;
            var botao = e.submitter || e.target.querySelector("button[type=submit]");
            if (botao) botao.classList.add("is-busy");
        });
    }

    function biscoito(nome) {
        var achado = document.cookie.split("; ").find(function (linha) {
            return linha.startsWith(nome + "=");
        });
        return achado ? decodeURIComponent(achado.split("=")[1]) : "";
    }
    DOJO.biscoito = biscoito;

    /* Avisos: somem sozinhos depois de um tempo, ou no clique do X. Erro não
     * some: quem precisa ler a mensagem de erro costuma estar lendo devagar.
     * `DOJO.aviso` é o mesmo aviso criado pelo script, para o "Desfazer" da
     * edição do plano. */
    var caixa = document.querySelector("[data-avisos]");

    function fechar(aviso, motivo) {
        if (!aviso.isConnected) return;
        aviso.dispatchEvent(new CustomEvent("dojo:aviso-fechado", { detail: motivo }));
        if (movimentoReduzido.matches) {
            aviso.remove();
            return;
        }
        aviso.classList.add("saindo");
        setTimeout(function () { aviso.remove(); }, 200);
    }
    DOJO.fecharAviso = fechar;

    function prazo(aviso, ms) {
        setTimeout(function () { fechar(aviso, "prazo"); }, ms);
    }

    DOJO.aviso = function (modelo, texto, ms) {
        var aviso = modelo.content.firstElementChild.cloneNode(true);
        aviso.querySelector("[data-texto]").textContent = texto;
        caixa.appendChild(aviso);
        prazo(aviso, ms);
        return aviso;
    };

    function avisos() {
        if (!caixa) return;
        caixa.addEventListener("click", function (e) {
            var botao = e.target.closest(".fecha");
            if (botao) fechar(botao.closest(".aviso"), "fechou");
        });
        caixa.querySelectorAll(".aviso").forEach(function (aviso) {
            if (!aviso.classList.contains("aviso--erro")) prazo(aviso, Number(aviso.dataset.prazo) || 6000);
        });
    }

    /* Clique que precisa de confirmação: o atributo traz a pergunta. */
    function confirmar() {
        document.addEventListener("click", function (e) {
            var alvo = e.target.closest("[data-confirmar]");
            if (alvo && !window.confirm(alvo.dataset.confirmar)) {
                e.preventDefault();
                e.stopImmediatePropagation();
            }
        }, true);
    }

    /* Menu do celular: o mesmo <aside>, aberto por cima da tela. */
    function menu() {
        var botao = document.querySelector("[data-menu-botao]");
        if (!botao) return;
        function definir(aberto) {
            document.body.classList.toggle("aberto", aberto);
            botao.setAttribute("aria-expanded", aberto ? "true" : "false");
            botao.textContent = aberto ? "Fechar" : "Menu";
        }
        botao.addEventListener("click", function () {
            definir(!document.body.classList.contains("aberto"));
        });
        document.addEventListener("keydown", function (e) {
            if (e.key === "Escape" && document.body.classList.contains("aberto")) {
                definir(false);
                botao.focus();
            }
        });
    }

    /* Alternador de tema. A tela troca na hora e o POST vai atrás: esperar a
     * resposta deixaria um clique de latência numa ação puramente visual.
     * Quem não entrou guarda a escolha só no navegador. */
    function tema() {
        var raiz = document.documentElement;
        document.querySelectorAll("[data-tema-botao]").forEach(function (botao) {
            botao.addEventListener("click", function () {
                var novo = raiz.dataset.tema === "escuro" ? "claro" : "escuro";
                raiz.dataset.tema = novo;
                try { localStorage.setItem("dojo-tema", novo); } catch {}
                if (raiz.dataset.temaFonte !== "servidor") return;
                var forma = new FormData();
                forma.append("tema", novo);
                /* Se o POST falhar, a tela já trocou e a escolha volta na
                 * próxima visita. Não vale um alerta. */
                fetch("/conta/tema/", {
                    method: "POST",
                    body: forma,
                    headers: { "X-CSRFToken": biscoito("csrftoken") },
                }).catch(function () {});
            });
        });
    }

    /* Atalhos entre passos: J segue, K volta. Ignorados enquanto se digita. */
    function atalhosDePasso() {
        var tela = document.querySelector("[data-passo-tela]");
        if (!tela) return;
        document.addEventListener("keydown", function (e) {
            if (e.ctrlKey || e.metaKey || e.altKey) return;
            var foco = document.activeElement;
            if (foco && (foco.matches("input, textarea, select") || foco.isContentEditable)) return;
            var destino = e.key === "j" ? tela.dataset.proximo : e.key === "k" ? tela.dataset.anterior : null;
            if (destino) {
                e.preventDefault();
                window.location = destino;
            }
        });
    }

    function iniciar() {
        preencherBarras();
        tema();
        menu();
        atalhosDePasso();
        marcarEnvio();
        avisos();
        confirmar();
        document.body.addEventListener("htmx:afterSwap", function (evento) {
            preencherBarras(evento.target);
        });
    }

    if (document.readyState !== "loading") iniciar();
    else document.addEventListener("DOMContentLoaded", iniciar);
})();
