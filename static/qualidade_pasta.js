// v5.38/5.43: lê as pastas da rede na aba Relatórios de qualidade.
// Medições: Fornecedor › Invoice › PDFs. Fotos: Fornecedor › Invoice › Código do item › fotos.
// Chrome/Edge: a pasta é lembrada (escolhida só na primeira vez). Outros navegadores: escolhe a pasta a cada leitura.
// Só os arquivos novos ou alterados são enviados; as fotos são reduzidas no navegador antes do envio.
(function () {
  const CFG = window.QPASTA, PR = window.PastasRede;
  if (!CFG) return;
  const ROTULO = { IMPORTADO: "Lido", JA_LIDO: "Já lido antes", DUPLICADO: "Repetido (ignorado)", ERRO: "Problema",
                   FORA: "Não carregada" };
  const FOTO = /\.(jpe?g|png|webp)$/i;

  function esc(t) { const d = document.createElement("div"); d.textContent = t == null ? "" : t; return d.innerHTML; }

  async function listarPasta(dir, prefixo, saida) {
    for await (const [nome, h] of dir.entries()) {
      const caminho = prefixo + "/" + nome;
      if (h.kind === "directory") await listarPasta(h, caminho, saida);
      else saida.push({ caminho, handle: h });
    }
  }

  // Foto reduzida (lado maior 1600 px, JPEG) para não enviar arquivos de vários MB; se falhar, vai a original.
  async function reduzir(arq) {
    try {
      const img = await createImageBitmap(arq, { imageOrientation: "from-image" });
      const escala = Math.min(1, 1600 / Math.max(img.width, img.height));
      const c = document.createElement("canvas");
      c.width = Math.round(img.width * escala); c.height = Math.round(img.height * escala);
      c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
      const blob = await new Promise((ok) => c.toBlob(ok, "image/jpeg", 0.85));
      return blob || arq;
    } catch (e) { return arq; }
  }

  async function processar(bloco, tipo, arquivos) {
    const status = bloco.querySelector(".q-pasta-status");
    const filtro = tipo === "fotos" ? FOTO : /\.pdf$/i;
    const porCaminho = {};
    const lista = [];
    let ignorados = 0;
    status.textContent = `Conferindo ${arquivos.length} arquivo(s)…`;
    for (const a of arquivos) {
      if (!filtro.test(a.caminho)) { ignorados++; continue; }
      const f = a.file || await a.handle.getFile();
      porCaminho[a.caminho] = f;
      lista.push({ caminho: a.caminho, tamanho: f.size, modificado: f.lastModified });
    }
    let dados = new FormData();
    dados.append("csrf_token", CFG.csrf); dados.append("tipo", tipo); dados.append("lista", JSON.stringify(lista));
    let resp = await fetch(CFG.conferir, { method: "POST", body: dados });
    if (!resp.ok) { status.textContent = "Falha ao conferir a pasta (" + resp.status + ")."; return; }
    const conf = await resp.json();
    let resultados = conf.resultados.slice();
    const enviar = conf.enviar, lote = tipo === "fotos" ? 4 : 8;
    for (let i = 0; i < enviar.length; i += lote) {
      status.textContent = `Enviando ${tipo === "fotos" ? "as fotos" : "os PDFs"} novos: ${Math.min(i + lote, enviar.length)} de ${enviar.length}…`;
      dados = new FormData();
      dados.append("csrf_token", CFG.csrf); dados.append("tipo", tipo);
      for (const c of enviar.slice(i, i + lote)) {
        const f = porCaminho[c];
        const conteudo = tipo === "fotos" ? await reduzir(f) : f;
        dados.append("arquivos", conteudo, f.name); dados.append("caminhos", c);
        dados.append("modificados", String(f.lastModified)); dados.append("tamanhos", String(f.size));
      }
      resp = await fetch(CFG.enviar, { method: "POST", body: dados });
      if (!resp.ok) {
        enviar.slice(i, i + lote).forEach((c) => resultados.push({ caminho: c, situacao: "ERRO", mensagem: "falha no envio (" + resp.status + ")" }));
        continue;
      }
      resultados = resultados.concat((await resp.json()).resultados);
    }
    const cont = {};
    resultados.forEach((r) => (cont[r.situacao] = (cont[r.situacao] || 0) + 1));
    status.textContent = "";
    const outros = (conf.outros || 0) + ignorados;
    bloco.querySelector(".q-pasta-resumo").innerHTML =
      `<strong>${cont.IMPORTADO || 0}</strong> lido(s) agora · ${cont.JA_LIDO || 0} já lido(s) antes` +
      (cont.DUPLICADO ? ` · ${cont.DUPLICADO} repetido(s)` : "") +
      (cont.FORA ? ` · ${cont.FORA} de invoices sem relatório em andamento` : "") +
      ` · <strong>${cont.ERRO || 0}</strong> com problema` +
      (outros ? ` · ${outros} outro(s) arquivo(s) ignorado(s)` : "") + ' · <a href="">atualizar a tela</a>';
    const ordem = { ERRO: 0, IMPORTADO: 1, DUPLICADO: 2, FORA: 3, JA_LIDO: 4 };
    resultados.sort((a, b) => (ordem[a.situacao] - ordem[b.situacao]) || a.caminho.localeCompare(b.caminho));
    bloco.querySelector(".q-pasta-linhas").innerHTML = resultados.map((r) =>
      `<tr><td>${esc(r.caminho)}</td><td>${esc(ROTULO[r.situacao] || r.situacao)}</td>` +
      `<td>${r.link ? `<a href="${r.link}">${esc(r.produto)}</a>` : esc(r.produto || "")}</td><td>${esc(r.mensagem)}</td></tr>`).join("");
    bloco.querySelector(".q-pasta-resultado").hidden = false;
    bloco.querySelector(".q-pasta-detalhes").open = false;  // v5.76: o resumo arquivo por arquivo fica sempre fechado (abre ao clicar)
  }

  document.querySelectorAll(".q-pasta").forEach(async (bloco) => {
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
        status.textContent = "Listando os arquivos da pasta…";
        const arquivos = [];
        await listarPasta(raiz, raiz.name, arquivos);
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
