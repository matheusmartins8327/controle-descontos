// v5.38/5.43: lê as pastas da rede na aba Relatórios de qualidade.
// Medições: Fornecedor › Invoice › PDFs. Fotos: Fornecedor › Invoice › Código do item › fotos.
// Chrome/Edge: a pasta é lembrada (escolhida só na primeira vez). Outros navegadores: escolhe a pasta a cada leitura.
// Só os arquivos novos ou alterados são enviados; as fotos são reduzidas no navegador antes do envio (qualidade_leitura.js).
// v5.86: a leitura automática (qualidade_auto.js) mostra o resultado aqui (window.QPastaMostrar).
(function () {
  const CFG = window.QPASTA, PR = window.PastasRede, QL = window.QLeitura;
  if (!CFG || !QL) return;
  const ROTULO = { IMPORTADO: "Lido", JA_LIDO: "Já lido antes", DUPLICADO: "Repetido (ignorado)", ERRO: "Problema",
                   FORA: "Não carregada" };
  const blocos = {};
  document.querySelectorAll(".q-pasta").forEach((b) => (blocos[b.dataset.tipo] = b));

  function esc(t) { const d = document.createElement("div"); d.textContent = t == null ? "" : t; return d.innerHTML; }
  function hora() { return new Date().toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" }); }

  function mostrar(bloco, r, auto) {
    const resultados = r.resultados.slice();
    const cont = {};
    resultados.forEach((x) => (cont[x.situacao] = (cont[x.situacao] || 0) + 1));
    bloco.querySelector(".q-pasta-resumo").innerHTML =
      (auto ? `Leitura automática às ${hora()}: ` : "") +
      (auto && !resultados.length && !r.adiados ? "nenhum arquivo nas pastas dos invoices em andamento · " : "") +
      `<strong>${cont.IMPORTADO || 0}</strong> lido(s) agora · ${cont.JA_LIDO || 0} já lido(s) antes` +
      (cont.DUPLICADO ? ` · ${cont.DUPLICADO} repetido(s)` : "") +
      (cont.FORA ? ` · ${cont.FORA} de invoices sem relatório em andamento` : "") +
      ` · <strong>${cont.ERRO || 0}</strong> com problema` +
      (r.adiados ? ` · ${r.adiados} sendo copiado(s) (lidos na próxima vez)` : "") +
      (r.outros ? ` · ${r.outros} outro(s) arquivo(s) ignorado(s)` : "") +
      (cont.IMPORTADO ? ' · <a href="">atualizar a tela</a>' : "");
    const ordem = { ERRO: 0, IMPORTADO: 1, DUPLICADO: 2, FORA: 3, JA_LIDO: 4 };
    resultados.sort((a, b) => (ordem[a.situacao] - ordem[b.situacao]) || a.caminho.localeCompare(b.caminho));
    bloco.querySelector(".q-pasta-linhas").innerHTML = resultados.map((x) =>
      `<tr><td>${esc(x.caminho)}</td><td>${esc(ROTULO[x.situacao] || x.situacao)}</td>` +
      `<td>${x.link ? `<a href="${x.link}">${esc(x.produto)}</a>` : esc(x.produto || "")}</td><td>${esc(x.mensagem)}</td></tr>`).join("");
    bloco.querySelector(".q-pasta-resultado").hidden = false;
    bloco.querySelector(".q-pasta-detalhes").open = false;  // v5.76: o resumo arquivo por arquivo fica sempre fechado (abre ao clicar)
  }

  // v5.86: chamados pela leitura automática
  window.QPastaMostrar = function (tipo, r, auto, erro) {
    const bloco = blocos[tipo];
    if (!bloco) return;
    if (erro) { bloco.querySelector(".q-pasta-status").textContent = "Leitura automática: " + erro; return; }
    mostrar(bloco, r, auto);
  };
  window.QPastaStatus = function (tipo, texto) {
    if (blocos[tipo]) blocos[tipo].querySelector(".q-pasta-status").textContent = texto;
  };
  window.QPastaAutorizada = function (tipo, ok) {
    const span = blocos[tipo] && blocos[tipo].querySelector(".q-pasta-auto");
    if (span) span.textContent = ok ? " · leitura automática ligada neste navegador"
      : " · leitura automática: clique em Ler e escolha \"Permitir em todas as visitas\"";
  };

  async function processar(bloco, tipo, arquivos) {
    const status = bloco.querySelector(".q-pasta-status");
    const r = await QL.enviar(tipo, arquivos, CFG, { status: (t) => (status.textContent = t) });
    if (r) mostrar(bloco, r, false);
  }

  Object.values(blocos).forEach(async (bloco) => {
    const tipo = bloco.dataset.tipo, raizTipo = bloco.dataset.raizTipo, esperado = bloco.dataset.raiz;
    const ler = bloco.querySelector(".q-pasta-ler"), trocar = bloco.querySelector(".q-pasta-trocar");
    const entrada = bloco.querySelector(".q-pasta-input"), status = bloco.querySelector(".q-pasta-status");
    const lembrada = bloco.querySelector(".q-pasta-lembrada");
    if (PR && PR.suportado) {
      const nome = await PR.nomeLembrado(raizTipo);
      lembrada.textContent = nome ? `lembrada neste navegador: ${nome}` : "na primeira leitura, escolha a pasta";
      trocar.style.display = nome ? "" : "none";
    } else {
      lembrada.textContent = "escolha a pasta a cada leitura (no Chrome ou no Edge ela fica lembrada)";
    }
    async function lerComApi(novaPasta) {
      ler.disabled = trocar.disabled = true;
      try {
        const raiz = await PR.obterRaiz(raizTipo, esperado, "read", novaPasta);
        if (!raiz) { status.textContent = "Nenhuma pasta escolhida."; return; }
        lembrada.textContent = `lembrada neste navegador: ${raiz.name}`; trocar.style.display = "";
        window.QPastaAutorizada(tipo, true);
        status.textContent = "Listando os arquivos da pasta…";
        const arquivos = [];
        await QL.listarPasta(raiz, raiz.name, arquivos);
        await processar(bloco, tipo, arquivos);
      } catch (e) {
        status.textContent = e.name === "AbortError" ? "Nenhuma pasta escolhida." : "Erro: " + e.message;
      } finally {
        ler.disabled = trocar.disabled = false;
      }
    }
    ler.addEventListener("click", () => (PR && PR.suportado ? lerComApi(false) : entrada.click()));
    trocar.addEventListener("click", () => lerComApi(true));
    entrada.addEventListener("change", async () => {
      const arquivos = Array.from(entrada.files || []).map((f) => ({ caminho: f.webkitRelativePath || f.name, file: f }));
      entrada.value = "";
      if (!arquivos.length) return;
      ler.disabled = true;
      try { await processar(bloco, tipo, arquivos); } catch (e) { status.textContent = "Erro: " + e.message; }
      finally { ler.disabled = false; }
    });
  });
})();
