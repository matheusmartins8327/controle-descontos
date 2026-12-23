// v5.43: pastas da rede escolhidas no navegador (Chrome/Edge), lembradas entre as visitas.
// "invoices" = pasta dos invoices (relatórios de medição); "fotos" = pasta das fotos dos defeitos.
window.PastasRede = (function () {
  const BANCO = "controle-descontos", LOJA = "pastas";
  const CHAVES = { invoices: "pasta-invoices", fotos: "pasta-fotos", mega: "pasta-mega-dados" };  // v5.88: mega = dados diários do MEGA

  function abrirBanco() {
    return new Promise((ok, erro) => {
      const req = indexedDB.open(BANCO, 1);
      req.onupgradeneeded = () => req.result.createObjectStore(LOJA);
      req.onsuccess = () => ok(req.result);
      req.onerror = () => erro(req.error);
    });
  }
  async function ler(chave) {
    try {
      const db = await abrirBanco();
      return await new Promise((ok) => {
        const req = db.transaction(LOJA).objectStore(LOJA).get(chave);
        req.onsuccess = () => ok(req.result || null);
        req.onerror = () => ok(null);
      });
    } catch (e) { return null; }
  }
  async function guardar(chave, h) {
    try {
      const db = await abrirBanco();
      db.transaction(LOJA, "readwrite").objectStore(LOJA).put(h, chave);
    } catch (e) { /* sem memória: pede a pasta de novo na próxima vez */ }
  }
  // Pasta lembrada (com permissão) ou escolhida agora. esperado = nome da pasta configurada no sistema.
  async function obterRaiz(tipo, esperado, modo, trocar) {
    const chave = CHAVES[tipo];
    let h = trocar ? null : await ler(chave);
    if (h && (await h.queryPermission({ mode: modo })) === "granted") return h;  // já autorizada: não pergunta
    if (h && (await h.requestPermission({ mode: modo })) === "granted") return h;
    h = await window.showDirectoryPicker({ id: chave, mode: modo });
    if (esperado && h.name.toLowerCase() !== esperado.toLowerCase()
        && !confirm(`A pasta escolhida é "${h.name}", mas a configurada no sistema é "${esperado}". Usar mesmo assim?`)) {
      return null;
    }
    if ((await h.queryPermission({ mode: modo })) !== "granted"
        && (await h.requestPermission({ mode: modo })) !== "granted") return null;
    await guardar(chave, h);
    return h;
  }
  // v5.55: pasta lembrada que já tem permissão (sem perguntar nada ao usuário); null se precisar de autorização
  async function raizSemPedir(tipo, modo) {
    const h = await ler(CHAVES[tipo]);
    try {
      return h && (await h.queryPermission({ mode: modo })) === "granted" ? h : null;
    } catch (e) { return null; }
  }
  async function nomeLembrado(tipo) {
    const h = await ler(CHAVES[tipo]);
    return h ? h.name : null;
  }
  return { obterRaiz, raizSemPedir, nomeLembrado, suportado: !!window.showDirectoryPicker };
})();

// v6.02: avisa o sistema quando algo automático do navegador falha (sino das contas escolhidas em Sistema). O servidor fecha o
// aviso sozinho quando a leitura volta a funcionar.
window.ErrosAuto = (function () {
  const cfg = document.getElementById("erros-auto-cfg");
  let saindo = false;  // trocar de tela no meio de uma leitura a interrompe: não é falha
  window.addEventListener("pagehide", () => { saindo = true; });
  window.addEventListener("pageshow", () => { saindo = false; });
  function falhou(origem, mensagem, item) {
    if (!cfg) return;
    setTimeout(() => {
      if (saindo) return;
      const dados = new FormData();
      dados.append("csrf_token", cfg.dataset.csrf);
      dados.append("origem", origem); dados.append("mensagem", mensagem || ""); dados.append("item", item || "");
      fetch(cfg.dataset.url, { method: "POST", body: dados }).catch(() => { /* sistema fora do ar: tenta na próxima falha */ });
    }, 1500);
  }
  return { falhou };
})();

// v6.04: avisos automáticos no canto da tela, um embaixo do outro (antes ficavam sobrepostos)
window.AvisosAuto = {
  por(el) {
    let c = document.getElementById("avisos-auto");
    if (!c) { c = document.createElement("div"); c.id = "avisos-auto"; document.body.appendChild(c); }
    c.appendChild(el);
  },
};
