/* What happens to each column. The same rule as `outcome` in src/onboard/study.py: tests/test_page.py compares them. */
function outcome(columns, said, least, asks) {
  const none = D.names.length - 1, owner = {};
  said.forEach(([f, p], j) => {
    if (f !== none && p >= least && (!(f in owner) || p > said[owner[f]][1])) owner[f] = j;
  });
  return columns.map(([, accept], j) => {
    const [f, p] = said[j];
    const beaten = f !== none && p >= least && owner[f] !== j;
    if (asks && (p < least || beaten)) return "asked";
    if (f === none || beaten) return accept.includes(none) ? "left out" : "lost";
    return accept.includes(f) ? "loaded" : "wrong";
  });
}

function count(outs) {
  const n = { loaded: 0, wrong: 0, "left out": 0, lost: 0, asked: 0 };
  outs.forEach((o) => o.forEach((x) => n[x]++));
  const silent = n.wrong + n.lost, decided = silent + n.loaded + n["left out"];
  return { ...n, silent, decided, rate: decided ? (100 * silent) / decided : 0, each: n.asked / outs.length };
}

if (typeof module !== "undefined") module.exports = { outcome, count };

if (typeof document !== "undefined") {
  const FIELDS = {
    customer_id: ["Customer number", "Número de cliente"], customer_name: ["Customer name", "Nombre del cliente"], first_name: ["First name", "Nombre"], last_name: ["Last name", "Apellidos"],
    company: ["Company", "Empresa"], email: ["E-mail", "Correo"], phone: ["Phone", "Teléfono"], street: ["Street", "Dirección"], city: ["City", "Ciudad"], region: ["Region", "Provincia"],
    postal_code: ["Postcode", "Código postal"], country: ["Country", "País"], tax_id: ["Tax number", "NIF"], product_id: ["Product number", "Número de producto"], sku: ["Product code", "Referencia"],
    barcode: ["Barcode", "Código de barras"], product_name: ["Product name", "Nombre del producto"], category: ["Category", "Categoría"], description: ["Description", "Descripción"], stock: ["Units in stock", "Existencias"],
    unit_price: ["Unit price", "Precio unitario"], cost_price: ["Cost price", "Precio de coste"], order_id: ["Order number", "Número de pedido"], order_date: ["Order date", "Fecha del pedido"],
    delivery_date: ["Delivery date", "Fecha de entrega"], quantity: ["Units", "Unidades"], net_total: ["Total before tax", "Total sin impuestos"], tax_amount: ["Taxes", "Impuestos"], total: ["Total", "Total"],
    discount: ["Discount", "Descuento"], shipping_cost: ["Shipping cost", "Gastos de envío"], currency: ["Currency", "Moneda"], payment_method: ["Payment method", "Forma de pago"], status: ["Status", "Estado"],
    supplier_id: ["Supplier number", "Número de proveedor"], supplier_name: ["Supplier", "Proveedor"],
  };
  const WAY = { dictionary: ["A dictionary of usual names", "Un diccionario de nombres habituales"], model: ["A small local model", "Un modelo local pequeño"], "all together": ["Dictionary, model and checks together", "Diccionario, modelo y comprobaciones juntos"] };
  const ALL = { ...WAY, vectors: ["Vectors (e5)", "Vectores (e5)"], "model, no questions": ["The model, without asking anybody", "El modelo, sin preguntar a nadie"], "all together, without the cells": ["Together, without looking at the cells", "Juntos, sin mirar las celdas"] };
  const CHANGE = {
    nothing: ["Nothing has changed", "No ha cambiado nada"], "a new column": ["A new column", "Una columna nueva"], "a header written in another way": ["A header written differently", "Una cabecera escrita de otra forma"],
    "one separator too many": ["One comma too many in each row", "Una coma de más en cada fila"], "two columns change places": ["Price and shipping change places", "Precio y portes cambian de sitio"],
    "two columns of text change places": ["Customer and city change places", "Cliente y ciudad cambian de sitio"], "amounts in cents": ["The amounts come in cents", "Los importes vienen en céntimos"],
  };
  const T = {
    h1: ["Which of these columns is the price?", "¿Cuál de estas columnas es el precio?"],
    intro: [
      (n) => `A new customer sends the export of their old system, and somebody has to connect their columns with yours. These are ${n} real exports that the importer had never seen. Choose one and see what it does alone, where it goes wrong and what it asks.`,
      (n) => `Un cliente nuevo manda la exportación de su sistema antiguo, y alguien tiene que conectar sus columnas con las tuyas. Estas son ${n} exportaciones reales que el importador no había visto. Elige una y mira qué hace solo, dónde se equivoca y qué pregunta.`,
    ],
    lexport: ["The customer's file", "El fichero del cliente"], lway: ["Who decides", "Quién decide"], lsure: ["How sure it has to be to decide alone", "Cómo de seguro tiene que estar para decidir solo"],
    e0: ["Decides everything", "Lo decide todo"], e1: ["Asks about everything", "Lo pregunta todo"], back: ["Back to the setting of the study", "Volver al ajuste del estudio"], fixed: ["It asks about the words it doesn't know", "Pregunta las palabras que no conoce"],
    columns: ["columns", "columnas"], hmine: ["Their columns", "Sus columnas"], hours: ["Our fields", "Nuestros campos"],
    loaded: ["connected", "conectada"], wrong: ["wrong", "mal"], lost: ["left out by mistake", "descartada por error"], asked: ["asks a person", "pregunta"],
    instead: ["should be", "debería ser"], leaves: ["should be left out", "debería descartarse"], answer: ["the answer is", "la respuesta es"], noh: ["(no header)", "(sin cabecera)"],
    nothing: ["none of our fields", "ninguno de nuestros campos"],
    left: [(n) => `Left out, and rightly (${n}):`, (n) => `Descartadas, y con razón (${n}):`], askedout: [(n) => `Asked about, and none of our fields (${n}):`, (n) => `Preguntadas, y no son ninguno de nuestros campos (${n}):`],
    one: [
      (n, c) => `<strong>This file:</strong> of ${c} columns it decides ${n.decided} alone, ${n.silent ? `<span class="wrong">${n.silent} of them wrong</span>` : `<span class="right">all of them right</span>`}, and asks about ${n.asked}.`,
      (n, c) => `<strong>Este fichero:</strong> de ${c} columnas decide ${n.decided} solo, ${n.silent ? `<span class="wrong">${n.silent} mal</span>` : `<span class="right">todas bien</span>`}, y pregunta ${n.asked}.`,
    ],
    all: [
      (n, t) => `<strong>The ${t} files:</strong> ${f1(n.rate)} errors in 100 decisions made alone, and ${f1(n.each)} questions per file.`,
      (n, t) => `<strong>Los ${t} ficheros:</strong> ${f1(n.rate)} errores por cada 100 decisiones que toma solo, y ${f1(n.each)} preguntas por fichero.`,
    ],
    none: [(c) => `<strong>This file:</strong> it asks about all ${c} columns.`, (c) => `<strong>Este fichero:</strong> pregunta las ${c} columnas.`],
    hways: ["Every way, on the same files", "Todas las formas, con los mismos ficheros"],
    pways: [
      (t, c) => `${c.toLocaleString("en")} columns of ${t} exports. Each way was set with other files, to ask as little as possible with at most 2 errors in 100 decisions.`,
      (t, c) => `${c.toLocaleString("es", { useGrouping: "always" })} columnas de ${t} exportaciones. Cada forma se ajustó con otros ficheros, para preguntar lo mínimo con un máximo de 2 errores por cada 100 decisiones.`,
    ],
    c1: ["Errors in 100 decisions made alone", "Errores por cada 100 decisiones que toma sola"], c2: ["Columns it asks about, of 100", "Columnas que pregunta, de 100"],
    qways: ["An error here is silent: a column that goes into the wrong field, or one that was needed and is set aside. An AI assistant labelled the columns.", "Aquí un error es silencioso: una columna que entra en el campo equivocado, o una que hacía falta y se descarta. Las columnas las etiquetó un asistente de IA."],
    hnext: ["Next month they send the file again", "El mes que viene mandan el fichero otra vez"],
    pnext: ["The mapping is saved, so nobody looks. Choose what has changed in the customer's system. This customer is invented.", "La correspondencia está guardada, así que nadie mira. Elige qué ha cambiado en el sistema del cliente. Este cliente es inventado."],
    hby: ["A script that reads by header loads this", "Un script que lee por cabecera carga esto"], hwhole: ["The importer", "El importador"],
    loads: ["The same content as last month. It loads this:", "El mismo tipo de contenido que el mes pasado. Carga esto:"],
    stops: [(f) => `Nothing is loaded. It stops and shows a person what has changed: ${f}.`, (f) => `No carga nada. Se para y enseña a una persona lo que ha cambiado: ${f}.`],
    missing: [(f) => `It stops: the header of ${f} isn't there.`, (f) => `Se para: no encuentra la cabecera de ${f}.`],
    unseen: ["It doesn't see it. Both are text, and nothing in them says which one is the city.", "No lo ve. Las dos son texto, y nada en ellas dice cuál es la ciudad."],
    qnext: [
      (a, b, n) => `With the real exports: ${a}, reading by header, and ${b}, with the importer, of ${n} files with this change loaded something into the wrong field.`,
      (a, b, n) => `Con las exportaciones reales: de ${n} ficheros con este cambio, ${a} metieron algo en el campo equivocado leyendo por cabecera, y ${b} con el importador.`,
    ],
    qnone: [(s, n) => `With the real exports, the importer stopped ${s} of ${n} files in which nothing had changed.`, (s, n) => `Con las exportaciones reales, el importador paró ${s} de ${n} ficheros en los que no había cambiado nada.`],
    foot: [
      'The exports come from <a href="https://gittables.github.io/">GitTables</a> (CC BY 4.0): only their headers are shown here. The page repeats recorded answers; no model is running. <a href="https://github.com/alexmontejodeluna/customer-data-onboarding-eval">Code, data and limits</a>',
      'Las exportaciones vienen de <a href="https://gittables.github.io/">GitTables</a> (CC BY 4.0): aquí solo se ven sus cabeceras. La página repite respuestas grabadas; no hay ningún modelo funcionando. <a href="https://github.com/alexmontejodeluna/customer-data-onboarding-eval">Código, datos y límites</a>',
    ],
  };
  const $ = (id) => document.getElementById(id), none = D.names.length - 1;
  let lang = (navigator.language || "").toLowerCase().startsWith("es") ? 1 : 0;
  let way = D.ways.indexOf("all together"), at = Math.max(0, D.tables.findIndex((t) => t.name === D.start)), least = D.least[way], change = "one separator too many";
  const t = (k) => T[k][lang], f1 = (x) => x.toLocaleString(lang ? "es" : "en", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const field = (i) => (i === none ? t("nothing") : FIELDS[D.names[i]][lang]);
  const el = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; return e; };

  function board() {
    const table = D.tables[at], said = table.said[way], outs = outcome(table.columns, said, least, true);
    const n = count([outs]), all = count(D.tables.map((x) => outcome(x.columns, x.said[way], least, true)));
    $("one").innerHTML = n.decided ? t("one")(n, table.columns.length) : t("none")(table.columns.length);
    $("all").innerHTML = t("all")(all, D.tables.length);
    const rows = [], left = [], idle = [];
    table.columns.forEach(([header, accept], j) => {
      const name = header || t("noh"), right = accept[0], o = outs[j];
      if (o === "left out") left.push(name);
      else if (o === "asked" && right === none) idle.push(name);
      else rows.push({ name, o, right, to: o === "loaded" || o === "wrong" ? said[j][0] : right });
    });
    const ours = [];
    rows.forEach((r) => { if (r.to !== none && !ours.includes(r.to)) ours.push(r.to); });
    const height = 36, tall = Math.max(rows.length, ours.length, 1) * height, y = (i) => i * height + height / 2;
    $("mine").replaceChildren(...rows.map((r) => {
      const li = el("li"), kind = r.o === "loaded" ? "right" : r.o === "asked" ? "ask" : "wrong";
      const code = el("code", r.name); code.title = r.name;
      const note = { loaded: field(r.to), wrong: `${field(r.to)}; ${r.right === none ? t("leaves") : `${t("instead")} ${field(r.right)}`}`, lost: `${t("instead")} ${field(r.right)}`, asked: `${t("answer")} ${field(r.right)}` }[r.o];
      li.append(code, el("span", t(r.o), kind), el("em", note));
      li.title = note;
      return li;
    }));
    $("ours").replaceChildren(...ours.map((f) => el("li", field(f))));
    const svg = $("wires");
    svg.setAttribute("viewBox", `0 0 100 ${tall}`);
    svg.style.height = `${tall}px`;
    svg.innerHTML = rows.map((r, i) => {
      if (r.o === "lost") return `<path d="M1 ${y(i)}H26" stroke="var(--wrong)" stroke-dasharray="2 5"/>`;
      const b = y(ours.indexOf(r.to)), a = y(i);
      const color = r.o === "loaded" ? "--right" : r.o === "asked" ? "--ask" : "--wrong";
      return `<path d="M1 ${a}C50 ${a} 50 ${b} 100 ${b}" stroke="var(${color})"${r.o === "asked" ? ' stroke-dasharray="6 6"' : ""}/>`;
    }).join("");
    $("out").replaceChildren(...[["left", left], ["askedout", idle]].filter(([, x]) => x.length).map(([k, x]) => {
      const p = el("p", `${t(k)(x.length)} `);
      x.forEach((h) => p.append(el("code", h), " "));
      return p;
    }));
    const still = Math.abs(least - D.least[way]) < 0.0051;
    $("back").disabled = still || D.ways[way] === "dictionary";
    $("back").textContent = D.ways[way] === "dictionary" ? t("fixed") : t("back");
    $("sure").disabled = D.ways[way] === "dictionary";
  }

  function grid(rows, found, wrong) {
    const table = el("table"), head = el("tr"), names = D.fields.filter((f) => f in found);
    names.forEach((f) => { const h = el("th", FIELDS[f][lang]); h.scope = "col"; head.append(h); });
    const top = el("thead"), body = el("tbody");
    top.append(head);
    rows.forEach((r) => { const tr = el("tr"); names.forEach((f) => tr.append(el("td", r[found[f]] || "–", wrong.includes(f) ? "bad" : ""))); body.append(tr); });
    table.append(top, body);
    return table;
  }

  function month() {
    const m = D.months[change], script = m.ways["by header"], mine = m.ways["whole file"], cells = m.ways["by header and cells"];
    const list = (x) => x.map((f) => FIELDS[f][lang].toLowerCase()).join(", ");
    $("by").replaceChildren(script.asked.length ? el("p", t("missing")(list(script.asked)), "held") : grid(m.rows, script.found, script.wrong));
    $("whole").replaceChildren(...(mine.asked.length ? [el("p", t("stops")(list(cells.asked)), "held")] : [el("p", mine.wrong.length ? t("unseen") : t("loads")), grid(m.rows, mine.found, mine.wrong)]));
    const real = D.second.changes[change === "two columns of text change places" ? "two columns change places" : change];
    $("qnext").textContent = change === "nothing" ? t("qnone")(real["whole file"].stopped, real["whole file"].files) : t("qnext")(real["by header"]["something wrong"], real["whole file"]["something wrong"], real["by header"].files);
    document.querySelectorAll("#changes button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.c === change));
  }

  function write() {
    document.documentElement.lang = lang ? "es" : "en";
    document.title = t("h1");
    ["h1", "lexport", "lway", "lsure", "e0", "e1", "hmine", "hours", "hways", "c1", "c2", "qways", "hnext", "pnext", "hby", "hwhole"].forEach((k) => ($(k).textContent = t(k)));
    $("intro").textContent = t("intro")(D.tables.length);
    $("pways").textContent = t("pways")(D.test.tables, D.test.columns);
    $("foot").innerHTML = t("foot");
    document.querySelectorAll(".lang button").forEach((b) => b.setAttribute("aria-pressed", +b.dataset.l === lang));
    $("export").replaceChildren(...D.tables.map((x, i) => { const o = el("option", `${x.name} (${x.columns.length} ${t("columns")})`); o.value = i; o.selected = i === at; return o; }));
    $("ways").replaceChildren(...D.ways.map((w, i) => {
      const l = el("label", undefined, "r"), r = el("input");
      r.type = "radio"; r.name = "way"; r.checked = i === way;
      r.addEventListener("change", () => { way = i; least = D.least[i]; $("sure").value = least; board(); });
      l.append(r, WAY[w][lang]);
      return l;
    }));
    const max = Math.max(...Object.values(D.test.ways).flatMap((w) => [w["asked in 100"], w["wrong in 100 decided"]]));
    $("rows").replaceChildren(...Object.entries(D.test.ways).map(([w, r]) => {
      const tr = el("tr", undefined, w === D.test.decision.chosen ? "pick" : ""), th = el("th", ALL[w][lang]);
      th.scope = "row";
      tr.append(th);
      [["wrong in 100 decided", "", "c1"], ["asked in 100", " a", "c2"]].forEach(([k, c, label]) => {
        const td = el("td"), bar = el("div", undefined, `bar${c}`), i = el("i");
        td.dataset.l = t(label);
        i.style.width = `${(70 * r[k]) / max}%`;
        bar.append(i, el("span", f1(r[k])));
        td.append(bar);
        tr.append(td);
      });
      return tr;
    }));
    $("changes").replaceChildren(...Object.keys(D.months).map((c) => { const b = el("button", CHANGE[c][lang]); b.dataset.c = c; b.addEventListener("click", () => { change = c; month(); }); return b; }));
    $("sure").value = least;
    board();
    month();
  }

  document.querySelectorAll(".lang button").forEach((b) => b.addEventListener("click", () => { lang = +b.dataset.l; write(); }));
  $("export").addEventListener("change", (e) => { at = +e.target.value; board(); });
  $("sure").addEventListener("input", (e) => { least = +e.target.value; board(); });
  $("back").addEventListener("click", () => { least = D.least[way]; $("sure").value = least; board(); });
  write();
}
