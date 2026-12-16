// v5.42: cria no computador do usuário (pasta da rede escolhida no navegador) as pastas Fornecedor › Invoice
// dos invoices cuja chegada foi preenchida, quando o servidor não enxerga a rede. Só Chrome e Edge.
// v5.43: dois grupos — pasta dos invoices (medições) e pasta das fotos (com uma subpasta por código de item).
// v5.55: automático — com a pasta da rede já autorizada neste navegador, as pastas são criadas sozinhas ao abrir a página
// (sem aviso); o aviso com o botão só aparece quando falta autorizar. Pasta que já existe é reaproveitada (nunca duplica).
(function () {
  const caixa = document.querySelector(".aviso-pastas");
  const botao = document.getElementById("criar-pastas-rede");
  if (!caixa || !botao) return;
  const saida = caixa.querySelector(".resultado-pastas");
  const PR = window.PastasRede;
  const grupos = JSON.parse(caixa.dataset.grupos);

  async function subpasta(base, nome) {
    // reaproveita a pasta existente sem diferenciar maiúsculas nem espaços nas pontas; senão cria
    const alvo = nome.trim().toLowerCase();
    for await (const [n, h] of base.entries()) {
      if (h.kind === "directory" && n.trim().toLowerCase() === alvo) return h;
    }
    return base.getDirectoryHandle(nome, { create: true });
  }

  // raizes: {tipo: pasta}; grupos sem pasta ficam de fora
  async function criar(raizes) {
    const textos = [];
    let tudoOk = true;
    for (const gr of grupos) {
      const nomeGrupo = gr.tipo === "fotos" ? "fotos" : "invoices";
      const raiz = raizes[gr.tipo];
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
      if (!resp.ok) erros.push("o sistema não registrou as pastas criadas");
      textos.push(`Pasta dos ${nomeGrupo}: ${Object.keys(feitas).length} pronta(s).` + (erros.length ? " Não foi possível criar: " + erros.join("; ") : ""));
      if (erros.length) tudoOk = false;
    }
    return { textos, tudoOk };
  }

  function mostrar(texto) {
    caixa.hidden = false;
    if (texto) saida.textContent = texto;
  }

  async function automatico() {
    if (!PR || !PR.suportado) return mostrar("Este navegador não cria pastas sozinho: use o Chrome ou o Edge.");
    const raizes = {};
    for (const gr of grupos) {
      const h = await PR.raizSemPedir(gr.tipo, "readwrite");
      if (!h || (gr.raiz_nome && h.name.toLowerCase() !== gr.raiz_nome.toLowerCase())) return mostrar();
      raizes[gr.tipo] = h;
    }
    try {
      const r = await criar(raizes);
      if (r.tudoOk) {  // criado sem perguntar nada: só uma confirmação discreta, que some sozinha
        caixa.innerHTML = "";
        caixa.className = "flash ok aviso-pastas";
        caixa.textContent = "Pastas criadas automaticamente na rede. " + r.textos.join(" ");
        caixa.hidden = false;
        setTimeout(() => caixa.remove(), 4000);
      } else {
        mostrar(r.textos.join(" "));
      }
    } catch (e) {
      mostrar("Erro ao criar as pastas automaticamente: " + e.message);
    }
  }

  botao.addEventListener("click", async () => {
    if (!window.showDirectoryPicker) {
      saida.textContent = "Este navegador não permite criar pastas: use o Chrome ou o Edge.";
      return;
    }
    botao.disabled = true;
    try {
      const raizes = {};
      for (const gr of grupos) {
        const h = await PR.obterRaiz(gr.tipo, gr.raiz_nome, "readwrite");
        if (h) raizes[gr.tipo] = h;
      }
      const r = await criar(raizes);
      saida.textContent = r.textos.join(" ");
      if (r.tudoOk) setTimeout(() => caixa.remove(), 2500);
    } catch (e) {
      saida.textContent = e.name === "AbortError" ? "Nenhuma pasta escolhida." : "Erro: " + e.message;
    } finally {
      botao.disabled = false;
    }
  });

  automatico();
})();
