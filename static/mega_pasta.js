// v5.88: leitura da pasta dos dados diários do Agregador MEGA (ex.: OneDrive › Inspeção de Recebimento › Dados).
// Roda no navegador de quem é da Engenharia e autorizou a pasta (Chrome/Edge, "Permitir em todas as visitas"):
// sozinho a cada N minutos com qualquer tela aberta (uma aba por vez) e pelo botão da tela Inspeções de recebimento.
// Só os arquivos ainda não vistos são enviados, um por vez, do mais antigo para o mais novo; o servidor importa cada
// conteúdo uma única vez.
(function () {
  const el = document.getElementById("mega-leitura");
  const PR = window.PastasRede;
  if (!el || !PR) return;
  const cfg = JSON.parse(el.dataset.cfg);
  const csrf = el.dataset.csrf;
  const CHAVE = "mega-leitura-ultima", ESTAVEL_MS = 60 * 1000;
  const bloco = document.querySelector(".mega-pasta");  // só na tela Inspeções de recebimento
  const status = bloco && bloco.querySelector(".mega-status");
  const linhas = bloco && bloco.querySelector(".mega-linhas");
  const ROTULO = { IMPORTADO: "Importado", JA_LIDO: "Já lido antes", ERRO: "Problema" };

  function esc(t) { const d = document.createElement("div"); d.textContent = t == null ? "" : t; return d.innerHTML; }
  function ultima() { try { return Number(localStorage.getItem(CHAVE)) || 0; } catch (e) { return 0; } }
  function marcar() { try { localStorage.setItem(CHAVE, String(Date.now())); } catch (e) { /* sem memória */ } }
  function mostrar(t) { if (status) status.textContent = t; }

  // Lê a pasta (sem subpastas) e importa o que é novo. Devolve a lista de resultados.
  async function ler(raiz, auto) {
    const arquivos = {};
    const lista = [];
    let adiados = 0;
    mostrar("Conferindo a pasta…");
    for await (const [nome, h] of raiz.entries()) {
      if (h.kind !== "file" || !/\.xls[xm]$/i.test(nome) || nome.startsWith("~$")) continue;
      const f = await h.getFile();
      if (Date.now() - f.lastModified < ESTAVEL_MS) { adiados++; continue; }  // ainda sendo salvo/sincronizado
      arquivos[nome] = f;
      lista.push({ nome, tamanho: f.size, modificado: f.lastModified });
    }
    let dados = new FormData();
    dados.append("csrf_token", csrf); dados.append("lista", JSON.stringify(lista));
    const resp = await fetch(cfg.conferir, { method: "POST", body: dados });
    if (!resp.ok) throw new Error("falha ao conferir a pasta (" + resp.status + ")");
    const { enviar } = await resp.json();
    const resultados = [];
    for (let i = 0; i < enviar.length; i++) {
      const f = arquivos[enviar[i]];
      mostrar(`Importando ${f.name} (${i + 1} de ${enviar.length})…`);
      dados = new FormData();
      dados.append("csrf_token", csrf); dados.append("arquivo", f, f.name);
      dados.append("tamanho", String(f.size)); dados.append("modificado", String(f.lastModified));
      const r = await fetch(cfg.enviar, { method: "POST", body: dados });
      if (!r.ok) window.ErrosAuto.falhou("mega:arquivo", "falha no envio (" + r.status + ")", f.name);
      resultados.push(r.ok ? await r.json() : { nome: f.name, situacao: "ERRO", mensagem: "falha no envio (" + r.status + ")" });
    }
    const novos = resultados.filter((x) => x.situacao === "IMPORTADO").length;
    const hora = new Date().toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
    mostrar((auto ? `Leitura automática às ${hora}: ` : `Leitura às ${hora}: `) +
      (enviar.length ? `${novos} arquivo(s) importado(s)` +
        (resultados.length - novos ? `, ${resultados.length - novos} não importado(s) (veja abaixo)` : "")
        : "nenhum arquivo novo") + (adiados ? ` · ${adiados} sendo salvo(s) (lido(s) na próxima vez)` : ""));
    if (linhas && resultados.length) {
      linhas.insertAdjacentHTML("afterbegin", resultados.slice().reverse().map((x) =>
        `<tr><td>${esc(x.nome)}</td><td>${esc(ROTULO[x.situacao] || x.situacao)}</td><td>${esc(x.mensagem)}</td><td>agora</td><td></td></tr>`).join(""));
      bloco.querySelector(".mega-tabela").hidden = false;
    }
    return resultados;
  }

  function avisar(n) {
    const d = document.createElement("div");
    d.className = "flash ok q-auto-aviso";
    d.innerHTML = `Dados do Agregador MEGA: ${n} arquivo(s) novo(s) importado(s) · <a href="${cfg.inspecoes}">abrir as Inspeções de recebimento</a>`;
    window.AvisosAuto.por(d);
    setTimeout(() => d.remove(), 8000);
  }

  async function automatico(forcar) {
    if (!cfg.auto || !PR.suportado) return;
    if (!forcar && Date.now() - ultima() < cfg.minutos * 60 * 1000) return;
    const rodar = async (trava) => {
      if (trava === null) return;  // outra aba deste navegador já está lendo
      // v6.04: só conta como feita depois de terminar; a espera evita marcar quando foi a troca de tela que interrompeu
      const feita = () => setTimeout(marcar, 1500);
      const raiz = await PR.raizSemPedir("mega", "read");
      if (!raiz && await PR.nomeLembrado("mega")) window.ErrosAuto.falhou("mega:autorizacao", "abra as Inspeções de recebimento e autorize a pasta");
      if (!raiz) { feita(); if (bloco) autorizado(false); else await pedirAutorizacao(); return; }
      if (bloco) autorizado(true);
      try {
        const res = await ler(raiz, true);
        const n = res.filter((x) => x.situacao === "IMPORTADO").length;
        if (n && !bloco) avisar(n);
        if (n && bloco) mostrar(status.textContent + " · atualize a tela para ver os invoices");
      } catch (e) { mostrar("Leitura automática: " + e.message); window.ErrosAuto.falhou("mega:leitura", e.message); }
      feita();
    };
    try {
      if (navigator.locks) await navigator.locks.request("mega-leitura", { ifAvailable: true }, rodar);
      else await rodar(true);
    } catch (e) { /* tenta de novo na próxima volta */ }
  }

  // v5.99: a pasta já foi escolhida neste navegador, mas a permissão venceu (o Chrome/Edge a retira ao fechar as abas, até
  // escolher "Permitir em todas as visitas"): avisa em qualquer tela, em vez de deixar de ler em silêncio.
  async function pedirAutorizacao() {
    if (document.querySelector(".mega-autorizar") || !(await PR.nomeLembrado("mega"))) return;
    const d = document.createElement("div");
    d.className = "flash aviso-box q-auto-aviso mega-autorizar";
    d.innerHTML = `Os dados do Agregador MEGA não estão sendo lidos: o navegador precisa de autorização para a pasta. Escolha
      <strong>"Permitir em todas as visitas"</strong> para não perguntar de novo.<br>
      <button type="button" class="btn pequeno primario">Autorizar e ler agora</button> <span></span>`;
    window.AvisosAuto.por(d);
    const botao = d.querySelector("button"), saida = d.querySelector("span");
    botao.addEventListener("click", async () => {
      botao.disabled = true;
      try {
        const raiz = await PR.obterRaiz("mega", cfg.raiz, "read");
        if (!raiz) { saida.textContent = "Sem autorização."; return; }
        saida.textContent = "Lendo a pasta…";
        marcar();
        const res = await ler(raiz, true);
        const n = res.filter((x) => x.situacao === "IMPORTADO").length, c = res.filter((x) => x.situacao === "ERRO").length;
        d.innerHTML = `Pasta do MEGA lida: ${n} arquivo(s) importado(s)${c ? `, ${c} para conferir` : ""} · <a href="${cfg.inspecoes}">ver os arquivos</a>`;
        setTimeout(() => d.remove(), 10000);
      } catch (e) {
        saida.textContent = e.name === "AbortError" ? "Nenhuma pasta escolhida." : "Erro: " + e.message;
      } finally { botao.disabled = false; }
    });
  }

  function autorizado(ok) {
    const s = bloco.querySelector(".mega-auto");
    if (s) s.textContent = !cfg.auto ? " · leitura automática desligada em Sistema"
      : ok ? ` · leitura automática ligada neste navegador (a cada ${cfg.minutos} min)`
      : ' · leitura automática: clique em "Ler a pasta agora" e escolha "Permitir em todas as visitas"';
  }

  if (bloco) {
    const botao = bloco.querySelector(".mega-ler"), trocar = bloco.querySelector(".mega-trocar");
    const lembrada = bloco.querySelector(".mega-lembrada");
    (async () => {
      if (!PR.suportado) {
        lembrada.textContent = "este navegador não lê pastas: use o Chrome ou o Edge";
        botao.disabled = true;
        return;
      }
      const nome = await PR.nomeLembrado("mega");
      lembrada.textContent = nome ? `lembrada neste navegador: ${nome}` : "na primeira leitura, escolha a pasta";
      trocar.style.display = nome ? "" : "none";
      autorizado(!!(await PR.raizSemPedir("mega", "read")));
    })();
    async function manual(nova) {
      botao.disabled = trocar.disabled = true;
      try {
        const raiz = await PR.obterRaiz("mega", cfg.raiz, "read", nova);
        if (!raiz) { mostrar("Nenhuma pasta escolhida."); return; }
        lembrada.textContent = `lembrada neste navegador: ${raiz.name}`; trocar.style.display = "";
        autorizado(true);
        marcar();
        const res = await ler(raiz, false);
        if (res.some((x) => x.situacao === "IMPORTADO")) mostrar(status.textContent + " · atualize a tela para ver os invoices");
      } catch (e) {
        mostrar(e.name === "AbortError" ? "Nenhuma pasta escolhida." : "Erro: " + e.message);
      } finally {
        botao.disabled = trocar.disabled = false;
      }
    }
    botao.addEventListener("click", () => manual(false));
    trocar.addEventListener("click", () => manual(true));
  }

  automatico(!!bloco);  // na tela Inspeções de recebimento confere logo ao abrir
  setInterval(() => automatico(false), 60 * 1000);
})();
