// v5.42: cria no computador do usuário (pasta da rede escolhida no navegador) as pastas Fornecedor › Invoice
// dos invoices cuja chegada foi preenchida, quando o servidor não enxerga a rede. Só Chrome e Edge.
// v5.43: dois grupos — pasta dos invoices (medições) e pasta das fotos (com uma subpasta por código de item).
(function () {
  const caixa = document.querySelector(".aviso-pastas");
  const botao = document.getElementById("criar-pastas-rede");
  if (!caixa || !botao) return;
  const saida = caixa.querySelector(".resultado-pastas");
  const PR = window.PastasRede;

  async function subpasta(base, nome) {
    // reaproveita a pasta existente sem diferenciar maiúsculas; senão cria
    for await (const [n, h] of base.entries()) {
      if (h.kind === "directory" && n.toLowerCase() === nome.toLowerCase()) return h;
    }
    return base.getDirectoryHandle(nome, { create: true });
  }

  botao.addEventListener("click", async () => {
    if (!window.showDirectoryPicker) {
      saida.textContent = "Este navegador não permite criar pastas: use o Chrome ou o Edge.";
      return;
    }
    botao.disabled = true;
    const textos = [];
    let tudoOk = true;
    try {
      for (const gr of JSON.parse(caixa.dataset.grupos)) {
        const nomeGrupo = gr.tipo === "fotos" ? "fotos" : "invoices";
        const raiz = await PR.obterRaiz(gr.tipo, gr.raiz_nome, "readwrite");
        if (!raiz) { textos.push(`Pasta dos ${nomeGrupo}: nada criado.`); tudoOk = false; continue; }
        const feitas = {}, erros = [];
        for (const p of gr.pendentes) {
          try {
            const forn = await subpasta(raiz, p.pasta_fornecedor);
            const inv = await subpasta(forn, p.pasta_invoice);
            for (const sub of (p.subpastas || [])) await subpasta(inv, sub);
            feitas[p.id] = [forn.name, inv.name];
          } catch (e) {
            erros.push(`${p.pasta_fornecedor} › ${p.pasta_invoice}: ${e.message}`);
          }
        }
        const corpo = new FormData();
        corpo.append("csrf_token", caixa.dataset.csrf);
        corpo.append("tipo", gr.tipo);
        corpo.append("feitas", JSON.stringify(feitas));
        const resp = await fetch(caixa.dataset.url, { method: "POST", body: corpo });
        const n = resp.ok ? (await resp.json()).marcadas : 0;
        textos.push(`Pasta dos ${nomeGrupo}: ${n} criada(s).` + (erros.length ? " Não foi possível criar: " + erros.join("; ") : ""));
        if (erros.length) tudoOk = false;
      }
      saida.textContent = textos.join(" ");
      if (tudoOk) setTimeout(() => caixa.remove(), 2500);
    } catch (e) {
      saida.textContent = e.name === "AbortError" ? "Nenhuma pasta escolhida." : "Erro: " + e.message;
    } finally {
      botao.disabled = false;
    }
  });
})();
