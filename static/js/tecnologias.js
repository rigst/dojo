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
    var icone = raiz.querySelector("[data-ico-tirar]");
    var blocoCaixas = raiz.querySelector("[data-caixas]");
    var caixas = {};
    var opcoes = [];
    var ativa = -1;

    /* A lista nasce das caixas do formulário: cada <h3> abre um grupo, cada
     * caixa vira uma opção. Uma fonte só para o POST, o sem-JS e a busca. */
    function montarLista() {
        lista.setAttribute("role", "listbox");
        lista.setAttribute("aria-labelledby", "tec-titulo");
        lista.setAttribute("aria-multiselectable", "true");
        var grupo = null;
        Array.prototype.forEach.call(blocoCaixas.children, function (filho) {
            if (filho.tagName === "H3") {
                grupo = lista.appendChild(document.createElement("div"));
                grupo.setAttribute("role", "group");
                grupo.setAttribute("aria-label", filho.textContent.trim());
                var titulo = grupo.appendChild(document.createElement("h3"));
                titulo.textContent = filho.textContent.trim();
                titulo.setAttribute("aria-hidden", "true");
                return;
            }
            var caixa = filho.querySelector("input[type=checkbox]");
            if (!caixa || !grupo) return;
            caixas[caixa.value] = caixa;
            var op = grupo.appendChild(document.createElement("div"));
            op.setAttribute("role", "option");
            op.id = "tec-op-" + caixa.value;
            op.dataset.valor = caixa.value;
            op.textContent = filho.textContent.trim();
            opcoes.push(op);
        });
        var vazio = lista.appendChild(document.createElement("p"));
        vazio.className = "vazio";
        vazio.hidden = true;
        vazio.textContent = "Nada com esse nome na lista.";
        return vazio;
    }

    var nada = montarLista();
    blocoCaixas.hidden = true;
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
            var acao = botao.appendChild(document.createElement("span"));
            acao.className = "so-leitor";
            acao.textContent = "Tirar ";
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
