// v5.86: leitura das pastas da rede (medições RCQ 43 e fotos dos defeitos), usada pelo botão "Ler…" da aba Relatórios
// de qualidade (qualidade_pasta.js) e pela leitura automática (qualidade_auto.js).
// Fluxo: lista os arquivos → o servidor diz quais são novos ou alterados → só esses são enviados (fotos reduzidas antes).
window.QLeitura = (function () {
  const FOTO = /\.(jpe?g|png|webp)$/i;
  const ESTAVEL_MS = 60 * 1000;  // leitura automática: arquivo mexido há menos de 1 minuto pode estar sendo copiado

  async function listarPasta(dir, prefixo, saida) {
    for await (const [nome, h] of dir.entries()) {
      const caminho = prefixo + "/" + nome;
      if (h.kind === "directory") await listarPasta(h, caminho, saida);
      else saida.push({ caminho, handle: h });
    }
  }

  async function subpastas(dir) {
    const r = [];
    for await (const [nome, h] of dir.entries()) if (h.kind === "directory") r.push([nome, h]);
    return r;
  }

  // Só as pastas Fornecedor › Invoice dos invoices com relatórios de qualidade em andamento (o servidor decide quais).
  async function listarAtivos(raiz, cfg) {
    const pares = [], handles = {};
    for (const [nf, hf] of await subpastas(raiz)) {
      for (const [ni, hi] of await subpastas(hf)) {
        pares.push([nf, ni]);
        handles[nf + "/" + ni] = hi;
      }
    }
    if (!pares.length) return [];
    const dados = new FormData();
    dados.append("csrf_token", cfg.csrf); dados.append("pares", JSON.stringify(pares));
    const resp = await fetch(cfg.alvos, { method: "POST", body: dados });
    if (!resp.ok) throw new Error("falha ao conferir as pastas (" + resp.status + ")");
    const arquivos = [];
    for (const [nf, ni] of (await resp.json()).alvos) {
      await listarPasta(handles[nf + "/" + ni], raiz.name + "/" + nf + "/" + ni, arquivos);
    }
    return arquivos;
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

  // Confere e envia. opcoes: {auto, status(texto)}. Devolve {resultados, outros, adiados} ou null se a conferência falhar.
  async function enviar(tipo, arquivos, cfg, opcoes) {
    const op = opcoes || {}, status = op.status || (() => {});
    const filtro = tipo === "fotos" ? FOTO : /\.pdf$/i;
    const porCaminho = {}, lista = [];
    let ignorados = 0, adiados = 0;
    status(`Conferindo ${arquivos.length} arquivo(s)…`);
    for (const a of arquivos) {
      if (!filtro.test(a.caminho)) { ignorados++; continue; }
      const f = a.file || await a.handle.getFile();
      if (op.auto && Date.now() - f.lastModified < ESTAVEL_MS) { adiados++; continue; }  // fica para a próxima rodada
      porCaminho[a.caminho] = f;
      lista.push({ caminho: a.caminho, tamanho: f.size, modificado: f.lastModified });
    }
    let dados = new FormData();
    dados.append("csrf_token", cfg.csrf); dados.append("tipo", tipo); dados.append("lista", JSON.stringify(lista));
    if (op.auto) dados.append("auto", "1");
    let resp = await fetch(cfg.conferir, { method: "POST", body: dados });
    if (!resp.ok) { status("Falha ao conferir a pasta (" + resp.status + ")."); return null; }
    const conf = await resp.json();
    let resultados = conf.resultados.slice();
    const lote = tipo === "fotos" ? 4 : 8;
    for (let i = 0; i < conf.enviar.length; i += lote) {
      status(`Enviando ${tipo === "fotos" ? "as fotos" : "os PDFs"} novos: ${Math.min(i + lote, conf.enviar.length)} de ${conf.enviar.length}…`);
      dados = new FormData();
      dados.append("csrf_token", cfg.csrf); dados.append("tipo", tipo);
      for (const c of conf.enviar.slice(i, i + lote)) {
        const f = porCaminho[c];
        dados.append("arquivos", tipo === "fotos" ? await reduzir(f) : f, f.name); dados.append("caminhos", c);
        dados.append("modificados", String(f.lastModified)); dados.append("tamanhos", String(f.size));
      }
      resp = await fetch(cfg.enviar, { method: "POST", body: dados });
      if (!resp.ok) {
        conf.enviar.slice(i, i + lote).forEach((c) => resultados.push({ caminho: c, situacao: "ERRO", mensagem: "falha no envio (" + resp.status + ")" }));
        continue;
      }
      resultados = resultados.concat((await resp.json()).resultados);
    }
    status("");
    return { resultados, outros: (conf.outros || 0) + ignorados, adiados };
  }

  return { listarPasta, listarAtivos, enviar };
})();
