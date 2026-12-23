/* Chat do mentor: envia a pergunta e recebe a resposta token a token.
 *
 * Duas decisões que valem a pena registrar:
 *
 * 1. O EventSource é fechado à mão em `fim` e em `erro`. O padrão dele é
 *    reconectar sozinho quando a conexão cai, e como a pergunta viaja na URL,
 *    reconectar aqui significaria pedir a MESMA resposta de novo, pagando duas
 *    vezes. Reconectar é decisão de quem lê, então vira um botão.
 *
 * 2. Nada aqui usa innerHTML. O markdown da resposta é renderizado no
 *    servidor, pelo mesmo filtro da página recarregada (ver RespostaAoVivo em
 *    mentoria/views.py), e chega já sanitizado pelo nh3. Mesmo assim ele é lido
 *    num documento inerte e só as tags e atributos da lista do servidor são
 *    recriados aqui, nó a nó.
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

    /* As mesmas listas de core/templatetags/prosa.py (TAGS_PERMITIDAS e
     * ATRIBUTOS_PERMITIDOS, mais o rel que o nh3 acrescenta nos links). Tag fora
     * da lista perde a tag e fica o conteúdo, como no nh3. */
    var TAGS = [
        "P", "BR", "STRONG", "EM", "CODE", "PRE", "UL", "OL", "LI", "H2", "H3", "H4",
        "BLOCKQUOTE", "A", "TABLE", "THEAD", "TBODY", "TR", "TH", "TD", "HR",
        "DETAILS", "SUMMARY", "SPAN",
    ];
    var ATRIBUTOS = { A: ["href", "title", "rel"], DETAILS: ["class"], SUMMARY: ["class"] };

    function copiar(origem, destino) {
        origem.childNodes.forEach(function (no) {
            if (no.nodeType === Node.TEXT_NODE) {
                destino.appendChild(document.createTextNode(no.nodeValue));
            } else if (no.nodeType !== Node.ELEMENT_NODE) {
                return;
            } else if (TAGS.indexOf(no.tagName) === -1) {
                copiar(no, destino);
            } else {
                var el = document.createElement(no.tagName.toLowerCase());
                (ATRIBUTOS[no.tagName] || []).forEach(function (nome) {
                    if (no.hasAttribute(nome)) el.setAttribute(nome, no.getAttribute(nome));
                });
                copiar(no, el);
                destino.appendChild(el);
            }
        });
    }

    /* Troca o conteúdo da bolha pela resposta inteira até aqui. O bloco de
     * código longo que o aluno abriu continua aberto na pintura seguinte. */
    function pintar(destino, html) {
        var abertos = Array.prototype.map.call(destino.querySelectorAll("details"), function (d) {
            return d.open;
        });
        var lido = new DOMParser().parseFromString(html, "text/html");
        var novo = document.createDocumentFragment();
        copiar(lido.body, novo);
        destino.replaceChildren(novo);
        destino.querySelectorAll("details").forEach(function (d, i) {
            if (abertos[i]) d.open = true;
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
        var chegouTexto = false;
        ocupado(true);
        avisar("");
        rolarParaOFim();

        var url = caixa.dataset.stream + "?pergunta=" + encodeURIComponent(texto);
        if (caixa.dataset.passo) url += "&passo=" + caixa.dataset.passo;
        fonte = new EventSource(url);

        fonte.addEventListener("delta", function (e) {
            pintar(turno.prosa, JSON.parse(e.data).html);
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
