// v5.86: leitura automática das pastas de medições e fotos. Roda no navegador de quem tem as pastas autorizadas
// (sem perguntar nada): logo ao abrir a aba Relatórios de qualidade e, com qualquer tela do sistema aberta, a cada N
// minutos. Uma aba por vez (as outras abas do mesmo navegador esperam a vez). Sem autorização, avisa (Engenharia).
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
    window.AvisosAuto.por(d);
    setTimeout(() => d.remove(), 8000);
  }

  // v6.04: falta autorizar: aviso visível em qualquer tela (Engenharia). O navegador só aceita um pedido por clique.
  const NOMES = { medicoes: "das medições", fotos: "das fotos" };
  function pedirAutorizacao(faltam) {
    let d = document.querySelector(".q-autorizar");
    if (!faltam.length || !cfg.avisar) { if (d) d.remove(); return; }
    if (d) return;
    d = document.createElement("div");
    d.className = "flash aviso-box q-auto-aviso q-autorizar";
    d.innerHTML = `As medições e fotos <strong>não estão sendo lidas sozinhas</strong>: o navegador precisa de autorização para a pasta.
      Se aparecer a opção "Permitir em todas as visitas", escolha-a.<br><button type="button" class="btn pequeno primario"></button> <span></span>`;
    window.AvisosAuto.por(d);
    const botao = d.querySelector("button"), saida = d.querySelector("span");
    const rotulo = () => { botao.textContent = `Autorizar a pasta ${NOMES[faltam[0]]}`; };
    rotulo();
    botao.addEventListener("click", async () => {
      botao.disabled = true;
      try {
        const tipo = faltam[0];
        if (!await PR.obterRaiz(cfg.tipos[tipo], cfg.raizes[tipo], "read")) { saida.textContent = "Sem autorização."; return; }
        faltam.shift();
        if (faltam.length) { saida.textContent = "Agora a outra pasta."; rotulo(); return; }
        d.remove();
        tentar(true);
      } catch (e) {
        saida.textContent = e.name === "AbortError" ? "Nenhuma pasta escolhida." : "Erro: " + e.message;
      } finally { botao.disabled = false; }
    });
  }

  async function lerTipo(tipo, raizTipo, lidos, faltam) {
    const origem = "qualidade:" + tipo;
    const raiz = await PR.raizSemPedir(raizTipo, "read");
    if (window.QPastaAutorizada) window.QPastaAutorizada(tipo, !!raiz);
    if (!raiz) {  // pasta não autorizada neste navegador (ou permissão vencida)
      if (await PR.nomeLembrado(raizTipo)) {
        faltam.push(tipo);
        window.ErrosAuto.falhou(origem + ":autorizacao", "abra os Relatórios de qualidade e autorize a pasta");
      }
      return;
    }
    const status = (t) => { if (window.QPastaStatus) window.QPastaStatus(tipo, t); };
    try {
      status("Leitura automática: procurando arquivos novos…");
      const arquivos = await QL.listarAtivos(raiz, cfg);
      const r = await QL.enviar(tipo, arquivos, cfg, { auto: true, status });
      if (!r) { window.ErrosAuto.falhou(origem + ":leitura", "falha ao conferir a pasta"); return; }
      r.resultados.filter((x) => x.situacao === "ERRO" && /^falha no envio/.test(x.mensagem || "")).slice(0, 5)
        .forEach((x) => window.ErrosAuto.falhou(origem + ":arquivo", x.mensagem, x.caminho));
      lidos[tipo] = r.resultados.filter((x) => x.situacao === "IMPORTADO").length;
      if (window.QPastaMostrar) window.QPastaMostrar(tipo, r, true);
    } catch (e) {
      window.ErrosAuto.falhou(origem + ":leitura", e.message);
      if (window.QPastaMostrar) window.QPastaMostrar(tipo, null, true, e.message);
    }
  }

  async function rodada() {
    const lidos = {}, faltam = [];
    await Promise.all(Object.entries(cfg.tipos).map(([tipo, raizTipo]) => lerTipo(tipo, raizTipo, lidos, faltam)));
    // v6.04: só conta como feita quando termina; trocar de tela no meio interrompe, e a próxima tela recomeça na hora
    // (a espera evita marcar quando foi a troca de tela que interrompeu)
    setTimeout(marcar, 1500);
    pedirAutorizacao(faltam.sort().reverse());
    if (!naAbaQualidade && (lidos.medicoes || lidos.fotos)) {
      const partes = [];
      if (lidos.medicoes) partes.push(`${lidos.medicoes} medição(ões)`);
      if (lidos.fotos) partes.push(`${lidos.fotos} foto(s)`);
      avisar("Leitura automática das pastas: " + partes.join(" e ") + " nova(s)");
    }
  }

  async function tentar(forcar) {
    if (!forcar && Date.now() - ultima() < INTERVALO) {
      const faltam = [];
      for (const [tipo, raizTipo] of Object.entries(cfg.tipos)) {
        if (!await PR.raizSemPedir(raizTipo, "read") && await PR.nomeLembrado(raizTipo)) faltam.push(tipo);
      }
      pedirAutorizacao(faltam.sort().reverse());
      return;
    }
    const executar = async (trava) => { if (trava !== null) await rodada(); };
    try {
      if (navigator.locks) await navigator.locks.request("q-leitura-auto", { ifAvailable: true }, executar);
      else await rodada();
    } catch (e) { /* tenta de novo na próxima volta */ }
  }

  tentar(naAbaQualidade);  // na aba Relatórios de qualidade lê logo ao abrir
  setInterval(() => tentar(false), 60 * 1000);
})();
