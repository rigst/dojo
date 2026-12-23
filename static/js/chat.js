/* Chat do mentor: envia a pergunta e recebe a resposta token a token.
 *
 * Duas decisões que valem a pena registrar:
 *
 * 1. O EventSource é fechado à mão em `fim` e em `erro`. O padrão dele é
 *    reconectar sozinho quando a conexão cai, e como a pergunta viaja na URL,
 *    reconectar aqui significaria pedir a MESMA resposta de novo, pagando duas
 *    vezes. Reconectar é decisão de quem lê, então vira um botão.
 *
 * 2. Nada aqui usa innerHTML. O texto vem de um modelo de linguagem; ele é
 *    inserido como nó de texto e a formatação leve é montada no DOM.
 *
 * `window.Dojo.perguntar` fica exposto para a tela do passo mandar a pergunta
 * escrita na caixa "Travou?" (ver static/js/passo.js).
 */
(function () {
    "use strict";

    var caixa = document.querySelector("[data-chat]");
    if (!caixa) return;

    var fluxo = caixa.querySelector("[data-fluxo]");
    var forma = caixa.querySelector("[data-forma]");
    var campo = caixa.querySelector("[data-pergunta]");
    var enviar = caixa.querySelector("[data-enviar]");
    var rodape = caixa.querySelector("[data-rodape]");
    var DICA = rodape ? rodape.textContent : "";
    var fonte = null;

    function rolarParaOFim() {
        fluxo.scrollTop = fluxo.scrollHeight;
    }

    function novo(classe, texto) {
        var el = document.createElement("div");
        el.className = classe;
        if (texto) el.textContent = texto;
        fluxo.appendChild(el);
        return el;
    }

    function bolhaDoMentor() {
        var el = novo("ele escrevendo");
        el.appendChild(document.createElement("b")).textContent = "Mentor";
        var prosa = el.appendChild(document.createElement("div"));
        prosa.className = "prosa";
        return { bolha: el, prosa: prosa };
    }

    /* Formatação leve do que chega ao vivo: parágrafo, **negrito** e `código`.
     * O markdown completo é renderizado no servidor quando a página recarrega
     * (ver core/templatetags/prosa.py, que também sanitiza). */
    function pintar(destino, texto) {
        destino.textContent = "";
        texto.split(/\n{2,}/).forEach(function (paragrafo) {
            var p = document.createElement("p");
            paragrafo.split(/(\*\*[^*]+\*\*|`[^`]+`)/).forEach(function (parte) {
                if (/^\*\*[\s\S]+\*\*$/.test(parte)) {
                    p.appendChild(document.createElement("strong")).textContent = parte.slice(2, -2);
                } else if (/^`[^`]+`$/.test(parte)) {
                    p.appendChild(document.createElement("code")).textContent = parte.slice(1, -1);
                } else if (parte) {
                    p.appendChild(document.createTextNode(parte));
                }
            });
            destino.appendChild(p);
        });
    }

    function ocupado(estado) {
        enviar.disabled = estado;
        fluxo.setAttribute("aria-busy", estado ? "true" : "false");
    }

    function avisar(texto) {
        if (rodape) rodape.textContent = texto || DICA;
    }

    /* A resposta caiu no meio: o que chegou fica, e a decisão de pedir de novo
     * é de quem lê (ver a nota 1 lá em cima). */
    function interrompida(turno, texto) {
        var er = turno.bolha.appendChild(document.createElement("p"));
        er.className = "er";
        er.textContent = "A resposta foi interrompida.";
        var botao = turno.bolha.appendChild(document.createElement("button"));
        botao.type = "button";
        botao.className = "btn2";
        botao.textContent = "Perguntar de novo";
        botao.addEventListener("click", function () {
            botao.remove();
            perguntar(texto);
        });
        rolarParaOFim();
    }

    function encerrar(turno) {
        if (fonte) fonte.close();
        fonte = null;
        turno.bolha.classList.remove("escrevendo");
        ocupado(false);
    }

    function perguntar(texto) {
        var vazio = fluxo.querySelector("[data-vazio]");
        if (vazio) vazio.remove();

        novo("eu", texto);
        var turno = bolhaDoMentor();
        var acumulado = "";
        var chegouTexto = false;
        ocupado(true);
        avisar("");
        rolarParaOFim();

        var url = caixa.dataset.stream + "?pergunta=" + encodeURIComponent(texto);
        if (caixa.dataset.passo) url += "&passo=" + caixa.dataset.passo;
        fonte = new EventSource(url);

        fonte.addEventListener("delta", function (e) {
            acumulado += JSON.parse(e.data).texto;
            pintar(turno.prosa, acumulado);
            /* Só a primeira vez: rolar garante que o começo da resposta
             * apareça, sem perseguir o texto a cada pedaço seguinte. */
            if (!chegouTexto) {
                chegouTexto = true;
                rolarParaOFim();
            }
        });

        fonte.addEventListener("ferramenta", function (e) {
            avisar("ajustando o plano (" + JSON.parse(e.data).nome + ")…");
        });

        fonte.addEventListener("fim", function () {
            encerrar(turno);
            avisar("");
            campo.focus();
        });

        fonte.addEventListener("erro", function (e) {
            encerrar(turno);
            turno.prosa.remove();
            var er = turno.bolha.appendChild(document.createElement("p"));
            er.className = "er";
            er.textContent = JSON.parse(e.data).mensagem;
            rolarParaOFim();
        });

        fonte.onerror = function () {
            if (!fonte) return;
            encerrar(turno);
            interrompida(turno, texto);
        };
    }

    window.Dojo = window.Dojo || {};
    window.Dojo.perguntar = perguntar;
    window.Dojo.campoDoChat = campo;

    /* "Estou travado": preenche o começo da pergunta e devolve o cursor. Não
     * envia sozinho. O mentor precisa do sintoma, e só quem travou sabe qual é. */
    function travar() {
        if (!campo.value.trim()) {
            campo.value = "Estou travado neste passo. O que tentei até agora: ";
        }
        ajustarAltura();
        campo.focus();
        campo.setSelectionRange(campo.value.length, campo.value.length);
    }
    window.Dojo.travar = travar;
    var travado = caixa.querySelector("[data-travado]");
    if (travado) travado.addEventListener("click", travar);

    /* O campo cresce com o texto até um teto (no CSS). Altura é medida do
     * conteúdo, por isso vai pelo CSSOM e não por classe. */
    function ajustarAltura() {
        campo.style.height = "auto";
        campo.style.height = campo.scrollHeight + "px";
    }
    campo.addEventListener("input", ajustarAltura);

    forma.addEventListener("submit", function (e) {
        e.preventDefault();
        var texto = campo.value.trim();
        if (!texto || enviar.disabled) return;
        campo.value = "";
        ajustarAltura();
        perguntar(texto);
    });

    /* Enter envia, Shift+Enter quebra linha. */
    campo.addEventListener("keydown", function (e) {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            forma.requestSubmit();
        }
    });

    /* Fechar a aba cancela o stream no servidor, que grava o parcial e para de
     * gerar (ver mentoria/views.py). */
    window.addEventListener("pagehide", function () {
        if (fonte) fonte.close();
    });

    rolarParaOFim();
})();
