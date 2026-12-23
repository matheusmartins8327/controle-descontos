// v5.86: leitura das pastas da rede (medições RCQ 43 e fotos dos defeitos), usada pelo botão "Ler…" da aba Relatórios
// de qualidade (qualidade_pasta.js) e pela leitura automática (qualidade_auto.js).
// Fluxo: lista os arquivos → o servidor diz quais são novos ou alterados → só esses são enviados (fotos reduzidas antes).
window.QLeitura = (function () {
  const FOTO = /\.(jpe?g|png|webp)$/i;
  const ESTAVEL_MS = 60 * 1000;  // leitura automática: arquivo mexido há menos de 1 minuto pode estar sendo copiado

  // v6.04: as subpastas são lidas ao mesmo tempo (na rede, uma de cada vez demorava demais)
  async function listarPasta(dir, prefixo, saida) {
    const filhas = [];
    for await (const [nome, h] of dir.entries()) {
      const caminho = prefixo + "/" + nome;
      if (h.kind === "directory") filhas.push([h, caminho]);
      else saida.push({ caminho, handle: h });
    }
    await Promise.all(filhas.map(([h, caminho]) => listarPasta(h, caminho, saida)));
  }

  async function subpastas(dir) {
    const r = [];
    for await (const [nome, h] of dir.entries()) if (h.kind === "directory") r.push([nome, h]);
    return r;
  }

  // Só as pastas Fornecedor › Invoice dos invoices com relatórios de qualidade em andamento (o servidor decide quais).
  // v6.04: primeiro os fornecedores, depois só os invoices deles, em vez de abrir as pastas de todos.
  async function listarAtivos(raiz, cfg) {
    async function perguntar(campo, lista) {
      const dados = new FormData();
      dados.append("csrf_token", cfg.csrf); dados.append(campo, JSON.stringify(lista));
      const resp = await fetch(cfg.alvos, { method: "POST", body: dados });
      if (!resp.ok) throw new Error("falha ao conferir as pastas (" + resp.status + ")");
      return resp.json();
    }
    const forn = new Map(await subpastas(raiz));
    if (!forn.size) return [];
    const ativos = (await perguntar("fornecedores", [...forn.keys()])).fornecedores;
    const pares = [], handles = new Map();
    await Promise.all(ativos.map(async (nf) => {
      for (const [ni, hi] of await subpastas(forn.get(nf))) {
        pares.push([nf, ni]);
        handles.set(nf + "/" + ni, hi);
      }
    }));
    if (!pares.length) return [];
    const arquivos = [];
    await Promise.all((await perguntar("pares", pares)).alvos.map(([nf, ni]) =>
      listarPasta(handles.get(nf + "/" + ni), raiz.name + "/" + nf + "/" + ni, arquivos)));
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
    const uteis = arquivos.filter((a) => filtro.test(a.caminho));
    ignorados = arquivos.length - uteis.length;
    const abertos = [];  // v6.04: 16 arquivos por vez
    for (let i = 0; i < uteis.length; i += 16) {
      abertos.push(...await Promise.all(uteis.slice(i, i + 16).map(async (a) => [a, a.file || await a.handle.getFile()])));
    }
    for (const [a, f] of abertos) {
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
