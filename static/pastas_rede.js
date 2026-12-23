// v5.42: cria no computador do usuário (pasta da rede escolhida no navegador) as pastas Fornecedor › Invoice
// dos invoices cujo desembaraço foi preenchido, quando o servidor não enxerga a rede. Só Chrome e Edge.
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
      const nomeGrupo = gr.tipo === "fotos" ? "das fotos" : "dos invoices";
      const raiz = raizes[gr.tipo];
      if (gr.feito) continue;
      if (!raiz) { tudoOk = false; continue; }  // ainda falta autorizar esta pasta (próximo clique)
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
      corpo.append("erros", erros.join("\n"));  // v6.02: aviso no sino
      const resp = await fetch(caixa.dataset.url, { method: "POST", body: corpo });
      if (!resp.ok) {
        erros.push("o sistema não registrou as pastas criadas");
        window.ErrosAuto.falhou("pastas:criacao", "o sistema não registrou as pastas criadas (" + resp.status + ")");
      }
      textos.push(`Pasta ${nomeGrupo}: ${Object.keys(feitas).length} pronta(s).` + (erros.length ? " Não foi possível criar: " + erros.join("; ") : ""));
      if (erros.length) tudoOk = false; else gr.feito = true;
    }
    return { textos, tudoOk };
  }

  function mostrar(texto) {
    caixa.hidden = false;
    if (texto) saida.textContent = texto;
  }

  async function automatico() {
    if (!PR || !PR.suportado) return mostrar("Este navegador não cria pastas sozinho: use o Chrome ou o Edge.");
    try {
      const falta = await proximaSemAutorizacao();
      if (falta && await PR.nomeLembrado(falta.tipo)) window.ErrosAuto.falhou("pastas:autorizacao", `autorize a pasta ${nomes[falta.tipo]} no aviso do topo da tela`);
      if (!Object.keys(raizesOk).length) return mostrar();
      const r = await criar(raizesOk);
      if (!falta && r.tudoOk) {  // criado sem perguntar nada: só uma confirmação discreta, que some sozinha
        caixa.innerHTML = "";
        caixa.className = "flash ok aviso-pastas";
        caixa.textContent = "Pastas criadas automaticamente na rede. " + r.textos.join(" ");
        caixa.hidden = false;
        setTimeout(() => caixa.remove(), 4000);
      } else {
        if (falta) botao.textContent = `Autorizar a pasta ${nomes[falta.tipo]}`;
        mostrar(r.textos.join(" "));
      }
    } catch (e) {
      mostrar("Erro ao criar as pastas automaticamente: " + e.message);
      window.ErrosAuto.falhou("pastas:criacao", e.message);
    }
  }

  const nomes = { invoices: "dos invoices", fotos: "das fotos" };
  const raizesOk = {};

  // v5.63: o navegador só deixa pedir UMA autorização por clique; por isso cada clique autoriza uma pasta
  // (a que ainda falta) e cria o que já pode; o botão passa a indicar a próxima pasta a autorizar.
  async function proximaSemAutorizacao() {
    for (const gr of grupos) {
      if (gr.feito || raizesOk[gr.tipo]) continue;
      const h = await PR.raizSemPedir(gr.tipo, "readwrite");
      if (h && !(gr.raiz_nome && h.name.toLowerCase() !== gr.raiz_nome.toLowerCase())) { raizesOk[gr.tipo] = h; continue; }
      return gr;
    }
    return null;
  }

  botao.addEventListener("click", async () => {
    if (!window.showDirectoryPicker) {
      saida.textContent = "Este navegador não permite criar pastas: use o Chrome ou o Edge.";
      return;
    }
    botao.disabled = true;
    try {
      const gr = grupos.find((x) => !x.feito && !raizesOk[x.tipo]);
      if (gr) {  // primeira coisa do clique: o pedido de autorização (usa o gesto do usuário)
        const h = await PR.obterRaiz(gr.tipo, gr.raiz_nome, "readwrite");
        if (h) raizesOk[gr.tipo] = h;
      }
      await proximaSemAutorizacao();
      const r = await criar(raizesOk);
      const falta = await proximaSemAutorizacao();
      saida.textContent = r.textos.join(" ");
      if (falta) {
        botao.textContent = `Autorizar a pasta ${nomes[falta.tipo]}`;
        saida.textContent += ` Falta autorizar a pasta ${nomes[falta.tipo]} (${falta.raiz}): clique no botão.`;
      } else if (r.tudoOk) {
        setTimeout(() => caixa.remove(), 2500);
      }
    } catch (e) {
      saida.textContent = e.name === "AbortError" ? "Nenhuma pasta escolhida." : "Erro: " + e.message;
    } finally {
      botao.disabled = false;
    }
  });

  automatico();
})();
