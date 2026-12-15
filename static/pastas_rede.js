// v5.42: cria no computador do usuário (pasta da rede escolhida no navegador) as pastas Fornecedor › Invoice
// dos invoices cuja chegada foi preenchida, quando o servidor não enxerga a rede. Só Chrome e Edge.
(function () {
  const caixa = document.querySelector(".aviso-pastas");
  const botao = document.getElementById("criar-pastas-rede");
  if (!caixa || !botao) return;
  const saida = caixa.querySelector(".resultado-pastas");
  const BANCO = "controle-descontos", LOJA = "pastas", CHAVE = "pasta-invoices";

  function abrirBanco() {
    return new Promise((ok, erro) => {
      const req = indexedDB.open(BANCO, 1);
      req.onupgradeneeded = () => req.result.createObjectStore(LOJA);
      req.onsuccess = () => ok(req.result);
      req.onerror = () => erro(req.error);
    });
  }
  async function lerPasta() {
    try {
      const db = await abrirBanco();
      return await new Promise((ok) => {
        const req = db.transaction(LOJA).objectStore(LOJA).get(CHAVE);
        req.onsuccess = () => ok(req.result || null);
        req.onerror = () => ok(null);
      });
    } catch (e) { return null; }
  }
  async function guardarPasta(h) {
    try {
      const db = await abrirBanco();
      db.transaction(LOJA, "readwrite").objectStore(LOJA).put(h, CHAVE);
    } catch (e) { /* sem memória: pede a pasta de novo na próxima vez */ }
  }
  async function subpasta(base, nome) {
    // reaproveita a pasta existente sem diferenciar maiúsculas; senão cria
    for await (const [n, h] of base.entries()) {
      if (h.kind === "directory" && n.toLowerCase() === nome.toLowerCase()) return h;
    }
    return base.getDirectoryHandle(nome, { create: true });
  }
  async function obterRaiz() {
    let h = await lerPasta();
    if (h && (await h.requestPermission({ mode: "readwrite" })) === "granted") return h;
    h = await window.showDirectoryPicker({ id: "pasta-invoices", mode: "readwrite" });
    const esperado = caixa.dataset.raiz || "";
    if (esperado && h.name.toLowerCase() !== esperado.toLowerCase()
        && !confirm(`A pasta escolhida é "${h.name}", mas a configurada no sistema é "${esperado}". Criar as pastas mesmo assim?`)) {
      return null;
    }
    if ((await h.requestPermission({ mode: "readwrite" })) !== "granted") return null;
    await guardarPasta(h);
    return h;
  }

  botao.addEventListener("click", async () => {
    if (!window.showDirectoryPicker) {
      saida.textContent = "Este navegador não permite criar pastas: use o Chrome ou o Edge.";
      return;
    }
    botao.disabled = true;
    try {
      const raiz = await obterRaiz();
      if (!raiz) { saida.textContent = "Nenhuma pasta criada."; return; }
      const feitas = {}, erros = [];
      for (const p of JSON.parse(caixa.dataset.pendentes)) {
        try {
          const forn = await subpasta(raiz, p.pasta_fornecedor);
          const inv = await subpasta(forn, p.pasta_invoice);
          feitas[p.id] = [forn.name, inv.name];
        } catch (e) {
          erros.push(`${p.pasta_fornecedor} › ${p.pasta_invoice}: ${e.message}`);
        }
      }
      const corpo = new FormData();
      corpo.append("csrf_token", caixa.dataset.csrf);
      corpo.append("feitas", JSON.stringify(feitas));
      const resp = await fetch(caixa.dataset.url, { method: "POST", body: corpo });
      const n = resp.ok ? (await resp.json()).marcadas : 0;
      saida.textContent = `${n} pasta(s) criada(s).` + (erros.length ? " Não foi possível criar: " + erros.join("; ") : "");
      if (!erros.length) setTimeout(() => caixa.remove(), 2500);
    } catch (e) {
      saida.textContent = e.name === "AbortError" ? "Nenhuma pasta escolhida." : "Erro: " + e.message;
    } finally {
      botao.disabled = false;
    }
  });
})();
