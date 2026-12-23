/* "Você terminou quando": marca e desmarca à vontade, guardado no navegador.
 *
 * Não é progresso do passo, o servidor nunca sabe disso. É a pessoa
 * conferindo os critérios um a um, e a marcação precisa sobreviver a um F5.
 *
 * O círculo pequeno acompanha cada clique. O desenho não é refeito aqui: o
 * servidor manda um <template data-enso-estado="k"> por quantidade possível de
 * marcados (ver projetos/templatetags/enso.py), e este script só troca qual
 * aparece. Ao avançar, a tinta nova entra em 220ms, revelada por um recorte
 * que gira do ponto antigo ao novo; com movimento reduzido, troca seca.
 */
(function () {
    "use strict";

    var lista = document.querySelector("[data-criterios]");
    if (!lista) return;

    var caixas = lista.querySelectorAll("input[data-criterio]");
    var total = caixas.length;
    var concluido = lista.hasAttribute("data-concluido");
    var chave = "dojo-criterios-" + lista.dataset.passo;
    var nota = lista.querySelector("[data-criterios-nota]");
    var botao = lista.querySelector("[data-concluir]");
    var estados = {};
    document.querySelectorAll("template[data-enso-estado]").forEach(function (t) {
        estados[t.dataset.ensoEstado] = t;
    });
    var movimentoReduzido = window.matchMedia("(prefers-reduced-motion: reduce)");
    var NS = "http://www.w3.org/2000/svg";
    var DURACAO = 220;
    var sequencia = 0;

    var marcados = {};
    if (!concluido) {
        try {
            marcados = JSON.parse(localStorage.getItem(chave) || "{}");
        } catch {
            marcados = {};
        }
    }

    /* O setor de círculo que vai de meio-dia até a fração f. */
    function cunha(c, f) {
        if (f >= 0.999) return "M0 0H" + 2 * c + "V" + 2 * c + "H0Z";
        var r = c * 1.5;
        var a0 = -Math.PI / 2;
        var a1 = a0 + 2 * Math.PI * f;
        return "M" + c + " " + c +
            "L" + (c + r * Math.cos(a0)) + " " + (c + r * Math.sin(a0)) +
            "A" + r + " " + r + " 0 " + (f > 0.5 ? 1 : 0) + " 1 " +
            (c + r * Math.cos(a1)) + " " + (c + r * Math.sin(a1)) + "Z";
    }

    function avancar(svg, de, ate) {
        var tinta = svg.querySelector(".enso-tinta");
        if (!tinta || movimentoReduzido.matches) return;
        var c = svg.viewBox.baseVal.width / 2;
        var id = "enso-recorte-" + (++sequencia);
        var recorte = document.createElementNS(NS, "clipPath");
        recorte.id = id;
        var setor = document.createElementNS(NS, "path");
        recorte.appendChild(setor);
        svg.insertBefore(recorte, svg.firstChild);
        tinta.setAttribute("clip-path", "url(#" + id + ")");
        var inicio = null;
        function quadro(agora) {
            if (inicio === null) inicio = agora;
            var t = Math.min(1, (agora - inicio) / DURACAO);
            var suave = 1 - Math.pow(1 - t, 3); /* ease-out */
            setor.setAttribute("d", cunha(c, de + (ate - de) * suave));
            if (t < 1) {
                requestAnimationFrame(quadro);
            } else {
                tinta.removeAttribute("clip-path");
                recorte.remove();
            }
        }
        setor.setAttribute("d", cunha(c, de));
        requestAnimationFrame(quadro);
    }

    var anterior = null;

    function desenhar(k) {
        var modelo = estados[String(k)];
        if (!modelo) return;
        document.querySelectorAll("[data-enso-criterios]").forEach(function (lugar) {
            var svg = modelo.content.firstElementChild.cloneNode(true);
            if (anterior !== null && k > anterior) {
                avancar(svg, anterior / total, k / total);
                if (k === total) svg.classList.add("anima");
            }
            lugar.replaceChildren(svg);
        });
        anterior = k;
    }

    function atualizar() {
        var k = 0;
        caixas.forEach(function (caixa) { if (caixa.checked) k += 1; });
        desenhar(k);
        document.querySelectorAll("[data-conferidos]").forEach(function (el) {
            el.textContent = k + " de " + total + " conferidos";
        });
        if (concluido) return;
        var tudo = total > 0 && k === total;
        if (nota) nota.textContent = tudo ? "Tudo conferido." : "Marque conforme for testando.";
        if (botao) {
            botao.classList.toggle("btn", tudo);
            botao.classList.toggle("btn2", !tudo);
        }
    }

    caixas.forEach(function (caixa) {
        var indice = caixa.dataset.criterio;
        if (!concluido) caixa.checked = !!marcados[indice];

        caixa.addEventListener("change", function () {
            atualizar();
            if (concluido) return;
            marcados[indice] = caixa.checked;
            try {
                localStorage.setItem(chave, JSON.stringify(marcados));
            } catch {
                // Sem storage (aba privada, cota cheia): a marca some no
                // recarregamento, mas continua funcionando na sessão atual.
            }
        });
    });

    if (total) atualizar();
})();
