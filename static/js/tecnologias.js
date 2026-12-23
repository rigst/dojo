/* "Com o quê": busca na lista de tecnologias que o app já tem.
 *
 * As caixas de marcar do formulário continuam sendo a verdade (são elas que
 * vão no POST); este script só as esconde e põe na frente um campo de busca
 * com lista, no padrão combobox da WAI-ARIA: setas andam, Enter escolhe, Esc
 * fecha, Backspace no campo vazio tira a última escolhida. As escolhidas viram
 * etiquetas, e clicar numa delas a tira.
 *
 * Também cuida da frase do nível, que acompanha a escolha.
 */
(function () {
    "use strict";

    function nivel() {
        var grupo = document.querySelector("[data-nivel]");
        if (!grupo) return;
        grupo.addEventListener("change", function (e) {
            grupo.querySelectorAll("[data-dica]").forEach(function (dica) {
                dica.hidden = dica.dataset.dica !== e.target.value;
            });
        });
    }
    nivel();

    var raiz = document.querySelector("[data-tecnologias]");
    if (!raiz) return;

    var tag = raiz.querySelector("[data-tag]");
    var escolhidas = raiz.querySelector("[data-escolhidas]");
    var busca = raiz.querySelector("#tec-busca");
    var lista = raiz.querySelector("[data-lista]");
    var nada = raiz.querySelector("[data-nada]");
    var icone = raiz.querySelector("[data-ico-tirar]");
    var opcoes = Array.prototype.slice.call(lista.querySelectorAll("[role=option]"));
    var caixas = {};
    raiz.querySelectorAll("[data-caixas] input[type=checkbox]").forEach(function (caixa) {
        caixas[caixa.value] = caixa;
    });
    var ativa = -1;

    raiz.querySelector("[data-caixas]").hidden = true;
    tag.hidden = false;

    function normal(texto) {
        return texto.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();
    }

    function visiveis() {
        return opcoes.filter(function (op) { return !op.hidden; });
    }

    function etiquetas() {
        escolhidas.replaceChildren();
        opcoes.forEach(function (op) {
            var marcada = caixas[op.dataset.valor] && caixas[op.dataset.valor].checked;
            op.setAttribute("aria-selected", marcada ? "true" : "false");
            if (!marcada) return;
            var botao = document.createElement("button");
            botao.type = "button";
            botao.dataset.valor = op.dataset.valor;
            botao.setAttribute("aria-label", "Tirar " + op.textContent.trim());
            botao.appendChild(document.createTextNode(op.textContent.trim()));
            botao.appendChild(icone.content.firstElementChild.cloneNode(true));
            escolhidas.appendChild(botao);
        });
    }

    function marcarAtiva(indice) {
        var todas = visiveis();
        opcoes.forEach(function (op) { op.classList.remove("on"); });
        ativa = todas.length ? (indice + todas.length) % todas.length : -1;
        if (ativa < 0) {
            busca.removeAttribute("aria-activedescendant");
            return;
        }
        todas[ativa].classList.add("on");
        todas[ativa].scrollIntoView({ block: "nearest" });
        busca.setAttribute("aria-activedescendant", todas[ativa].id);
    }

    function filtrar() {
        var termo = normal(busca.value);
        opcoes.forEach(function (op) {
            op.hidden = termo !== "" && normal(op.textContent).indexOf(termo) === -1;
        });
        lista.querySelectorAll("[role=group]").forEach(function (grupo) {
            grupo.hidden = !grupo.querySelector("[role=option]:not([hidden])");
        });
        nada.hidden = visiveis().length > 0;
        marcarAtiva(0);
    }

    function abrir() {
        lista.hidden = false;
        busca.setAttribute("aria-expanded", "true");
        filtrar();
    }

    function fechar() {
        lista.hidden = true;
        busca.setAttribute("aria-expanded", "false");
        busca.removeAttribute("aria-activedescendant");
    }

    function alternar(op) {
        var caixa = caixas[op.dataset.valor];
        if (!caixa) return;
        caixa.checked = !caixa.checked;
        etiquetas();
        busca.value = "";
        filtrar();
    }

    busca.addEventListener("focus", abrir);
    busca.addEventListener("input", abrir);
    busca.addEventListener("blur", function () { setTimeout(fechar, 120); });

    busca.addEventListener("keydown", function (e) {
        if (e.key === "ArrowDown" || e.key === "ArrowUp") {
            e.preventDefault();
            if (lista.hidden) abrir();
            else marcarAtiva(ativa + (e.key === "ArrowDown" ? 1 : -1));
        } else if (e.key === "Enter") {
            /* Enter dentro do formulário enviaria tudo: aqui ele escolhe. */
            e.preventDefault();
            var todas = visiveis();
            if (!lista.hidden && ativa >= 0 && todas[ativa]) alternar(todas[ativa]);
        } else if (e.key === "Escape" && !lista.hidden) {
            e.preventDefault();
            fechar();
        } else if (e.key === "Backspace" && busca.value === "") {
            var ultima = escolhidas.lastElementChild;
            if (ultima) {
                caixas[ultima.dataset.valor].checked = false;
                etiquetas();
            }
        }
    });

    /* mousedown, e não click: o click chega depois do blur, e a lista já
     * teria fechado. */
    lista.addEventListener("mousedown", function (e) {
        var op = e.target.closest("[role=option]");
        if (!op) return;
        e.preventDefault();
        alternar(op);
    });

    escolhidas.addEventListener("click", function (e) {
        var botao = e.target.closest("button[data-valor]");
        if (!botao) return;
        caixas[botao.dataset.valor].checked = false;
        etiquetas();
        busca.focus();
    });

    etiquetas();
})();
