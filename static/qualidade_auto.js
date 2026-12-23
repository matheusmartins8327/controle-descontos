// v5.86: leitura automática das pastas de medições e fotos. Roda no navegador de quem tem as pastas autorizadas
// (sem perguntar nada): logo ao abrir a aba Relatórios de qualidade e, com qualquer tela do sistema aberta, a cada N
// minutos. Uma aba por vez (as outras abas do mesmo navegador esperam a vez). Sem autorização, não faz nada.
(function () {
  const el = document.getElementById("q-leitura-auto");
  const PR = window.PastasRede, QL = window.QLeitura;
  if (!el || !PR || !PR.suportado || !QL) return;
  const cfg = JSON.parse(el.dataset.cfg);
  cfg.csrf = el.dataset.csrf;
  const INTERVALO = cfg.minutos * 60 * 1000, CHAVE = "q-leitura-auto-ultima";
  const naAbaQualidade = !!window.QPastaMostrar;

  function ultima() { try { return Number(localStorage.getItem(CHAVE)) || 0; } catch (e) { return 0; } }
  function marcar() { try { localStorage.setItem(CHAVE, String(Date.now())); } catch (e) { /* sem memória */ } }

  function avisar(texto) {
    const d = document.createElement("div");
    d.className = "flash ok q-auto-aviso";
    d.innerHTML = texto + ` · <a href="${cfg.qualidade}">abrir os Relatórios de qualidade</a>`;
    document.body.appendChild(d);
    setTimeout(() => d.remove(), 8000);
  }

  async function rodada() {
    marcar();
    const lidos = {};
    for (const [tipo, raizTipo] of Object.entries(cfg.tipos)) {
      const raiz = await PR.raizSemPedir(raizTipo, "read");
      if (window.QPastaAutorizada) window.QPastaAutorizada(tipo, !!raiz);
      const origem = "qualidade:" + tipo;
      if (!raiz && await PR.nomeLembrado(raizTipo)) window.ErrosAuto.falhou(origem + ":autorizacao", "abra os Relatórios de qualidade e autorize a pasta");
      if (!raiz) continue;  // pasta não autorizada neste navegador (ou permissão vencida)
      try {
        const arquivos = await QL.listarAtivos(raiz, cfg);
        const r = await QL.enviar(tipo, arquivos, cfg, { auto: true });
        if (!r) { window.ErrosAuto.falhou(origem + ":leitura", "falha ao conferir a pasta"); continue; }
        r.resultados.filter((x) => x.situacao === "ERRO" && /^falha no envio/.test(x.mensagem || "")).slice(0, 5)
          .forEach((x) => window.ErrosAuto.falhou(origem + ":arquivo", x.mensagem, x.caminho));
        lidos[tipo] = r.resultados.filter((x) => x.situacao === "IMPORTADO").length;
        if (window.QPastaMostrar) window.QPastaMostrar(tipo, r, true);
      } catch (e) {
        window.ErrosAuto.falhou(origem + ":leitura", e.message);
        if (window.QPastaMostrar) window.QPastaMostrar(tipo, null, true, e.message);
      }
    }
    if (!naAbaQualidade && (lidos.medicoes || lidos.fotos)) {
      const partes = [];
      if (lidos.medicoes) partes.push(`${lidos.medicoes} medição(ões)`);
      if (lidos.fotos) partes.push(`${lidos.fotos} foto(s)`);
      avisar("Leitura automática das pastas: " + partes.join(" e ") + " nova(s)");
    }
  }

  async function tentar(forcar) {
    if (!forcar && Date.now() - ultima() < INTERVALO) return;
    const executar = async (trava) => { if (trava !== null) await rodada(); };
    try {
      if (navigator.locks) await navigator.locks.request("q-leitura-auto", { ifAvailable: true }, executar);
      else await rodada();
    } catch (e) { /* tenta de novo na próxima volta */ }
  }

  tentar(naAbaQualidade);  // na aba Relatórios de qualidade lê logo ao abrir
  setInterval(() => tentar(false), 60 * 1000);
})();
