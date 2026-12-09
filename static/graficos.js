/* v4.66: gráficos de barras dos relatórios (Chart.js), com o valor escrito na ponta de cada barra.
   Cada <canvas data-serie='[["rótulo", valor], ...]' data-formato="n|dias|pct|moeda:USD" data-cores="canal|"
   data-horizontal="1"> vira um gráfico. Se a biblioteca não carregar, aparece um aviso no lugar (nunca um gráfico em branco).
   v5.23: aparência revista: números no formato brasileiro (moeda e % também nos eixos, "mil"/"mi" nos eixos grandes),
   barras finas com a ponta arredondada, grade discreta só no eixo de valores, fonte da tela, dica ao passar o mouse e
   barras horizontais (data-horizontal) para rankings com nomes longos (a altura cresce com o número de barras). */
(function () {
  var CORES_CANAL = { 'Verde': '#2e9e5b', 'Amarelo': '#e0b400', 'Vermelho': '#d64545', 'Sem canal': '#9aa4ae' };
  var AZUL = '#327fef', TEXTO = '#212529', SUAVE = '#5f6573', GRADE = '#e8ebf1';
  var FONTE = (getComputedStyle(document.body).fontFamily || 'system-ui, sans-serif');
  function moedaDe(f) { return f && f.indexOf('moeda:') === 0 ? f.slice(6) : null; }
  function br(v, casas) {
    return Number(v).toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas });
  }
  function simbolo(m) { return { USD: 'US$', EUR: '€', BRL: 'R$' }[m] || m; }
  function rotulo(v, f) {  // valor completo (ponta da barra e dica)
    if (v === null || v === undefined) return '—';
    var m = moedaDe(f);
    if (m) return simbolo(m) + ' ' + br(v, 2);
    if (f === 'pct') return br(v, 1) + '%';
    if (f === 'dias') return br(v, 1);
    return br(v, Math.round(v) === v ? 0 : 1);
  }
  function curto(v, f) {  // ponta da barra: moeda sem o símbolo (está no título e no eixo) e compacta a partir de mil;
    var m = moedaDe(f), a = Math.abs(v);  // o valor exato fica na dica ao passar o mouse
    if (!m) return rotulo(v, f);
    return a >= 1e6 ? br(v / 1e6, 2) + ' mi' : (a >= 1e3 ? br(v / 1e3, 1) + ' mil' : br(v, 0));
  }
  function tick(v, f, maximo) {  // eixo: números redondos; um só estilo por eixo ("mil"/"mi" quando o eixo passa de 10 mil)
    var m = moedaDe(f), t;
    if (v === 0) t = '0';
    else if (maximo >= 1e7) t = br(v / 1e6, Math.round(v / 1e6) === v / 1e6 ? 0 : 1) + ' mi';
    else if (maximo >= 1e4) t = br(v / 1e3, Math.round(v / 1e3) === v / 1e3 ? 0 : 1) + ' mil';
    else t = br(v, Math.round(v) === v ? 0 : 1);
    if (m) return simbolo(m) + ' ' + t;
    return f === 'pct' ? t + '%' : t;
  }
  var valores = {
    id: 'valoresNasBarras',
    afterDatasetsDraw: function (chart) {
      var ctx = chart.ctx, f = chart.options._formato, hor = chart.options.indexAxis === 'y';
      ctx.save();
      ctx.font = '600 11px ' + FONTE;
      ctx.fillStyle = TEXTO;
      ctx.textAlign = hor ? 'left' : 'center';
      ctx.textBaseline = hor ? 'middle' : 'bottom';
      chart.getDatasetMeta(0).data.forEach(function (bar, i) {
        var v = chart.data.datasets[0].data[i], t = curto(v, f);
        if (hor) ctx.fillText(t, bar.x + (v < 0 ? -ctx.measureText(t).width - 6 : 6), bar.y);
        else ctx.fillText(t, bar.x, v < 0 ? bar.y + 15 : bar.y - 5);
      });
      ctx.restore();
    }
  };
  function aviso(c, texto) {
    var d = document.createElement('p');
    d.className = 'grafico-aviso';
    d.textContent = texto;
    c.parentNode.replaceChild(d, c);
  }
  document.querySelectorAll('canvas[data-serie]').forEach(function (c) {
    var serie = JSON.parse(c.dataset.serie || '[]'), f = c.dataset.formato, hor = c.dataset.horizontal === '1';
    if (!serie.length) { aviso(c, '— sem dados suficientes para este gráfico'); return; }
    if (typeof Chart === 'undefined') { aviso(c, 'Não foi possível carregar a biblioteca de gráficos (sem acesso à internet?). Os números estão nas tabelas e nos arquivos Excel/PDF.'); return; }
    if (hor) c.parentNode.style.height = Math.max(150, 46 + serie.length * 32) + 'px';
    var cores = serie.map(function (s) { return (c.dataset.cores === 'canal' && CORES_CANAL[s[0]]) || AZUL; });
    var eixoValor = {
      beginAtZero: true, grace: hor ? '22%' : '14%', border: { display: false },
      grid: { color: GRADE, lineWidth: 1, drawTicks: false },
      ticks: { precision: 0, maxTicksLimit: 6, padding: 6, color: SUAVE, font: { size: 11, family: FONTE },
               callback: function (v) { return tick(v, f, Math.max(Math.abs(this.max), Math.abs(this.min))); } }
    };
    var eixoCat = {
      border: { color: '#cfd4de' }, grid: { display: false },
      ticks: { autoSkip: false, maxRotation: hor ? 0 : 40, color: TEXTO, font: { size: 11.5, family: FONTE }, padding: 4 }
    };
    new Chart(c, {
      type: 'bar',
      data: { labels: serie.map(function (s) { return s[0]; }),
              datasets: [{ data: serie.map(function (s) { return s[1]; }), backgroundColor: cores, hoverBackgroundColor: cores,
                           borderRadius: 4, borderSkipped: 'start', maxBarThickness: hor ? 22 : 36, categoryPercentage: .8, barPercentage: .9 }] },
      options: {
        _formato: f, indexAxis: hor ? 'y' : 'x', responsive: true, maintainAspectRatio: false, animation: false,
        layout: { padding: { top: hor ? 0 : 6, right: hor ? 8 : 4 } },
        plugins: { legend: { display: false },
                   tooltip: { backgroundColor: '#1f2933', titleFont: { family: FONTE, weight: '600' }, bodyFont: { family: FONTE },
                              padding: 8, cornerRadius: 6, displayColors: false,
                              callbacks: { label: function (x) { return rotulo(x.raw, f); } } } },
        scales: hor ? { x: eixoValor, y: eixoCat } : { y: eixoValor, x: eixoCat }
      },
      plugins: [valores]
    });
  });
})();

/* v4.73: barra horizontal 100% empilhada (qualidade A/B/C/D por fornecedor), com a % escrita em cada parte que couber.
   <canvas data-empilhado='{"rotulos": [...], "series": [{"nome": "A", "cor": "#..", "valores": [...]}, ...]}'> */
(function () {
  document.querySelectorAll('canvas[data-empilhado]').forEach(function (c) {
    var d = JSON.parse(c.dataset.empilhado || '{}');
    function aviso(t) { var p = document.createElement('p'); p.className = 'grafico-aviso'; p.textContent = t; c.parentNode.replaceChild(p, c); }
    if (!d.rotulos || !d.rotulos.length) { aviso('— sem eventos de inspeção no período'); return; }
    if (typeof Chart === 'undefined') { aviso('Não foi possível carregar a biblioteca de gráficos. Os números estão no Excel/PDF.'); return; }
    var textos = {
      id: 'pctNasPartes',
      afterDatasetsDraw: function (chart) {
        var ctx = chart.ctx; ctx.save(); ctx.font = '600 11px system-ui, sans-serif'; ctx.fillStyle = '#fff'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        chart.data.datasets.forEach(function (ds, i) {
          chart.getDatasetMeta(i).data.forEach(function (bar, j) {
            var v = ds.data[j]; if (!v) return;
            var t = (Math.round(v * 10) / 10).toString().replace('.', ',') + '%';
            if (bar.width > ctx.measureText(t).width + 6) ctx.fillText(t, bar.x - bar.width / 2, bar.y);
          });
        });
        ctx.restore();
      }
    };
    new Chart(c, {
      type: 'bar',
      data: { labels: d.rotulos, datasets: d.series.map(function (s) { return { label: s.nome, data: s.valores, backgroundColor: s.cor, barThickness: 20,
                                                                                  borderColor: '#fff', borderWidth: { left: 0, right: 2, top: 0, bottom: 0 } }; }) },
      options: {
        indexAxis: 'y', responsive: true, maintainAspectRatio: false, animation: false,
        plugins: { legend: { position: 'top', align: 'start', labels: { boxWidth: 12, boxHeight: 12, font: { family: getComputedStyle(document.body).fontFamily } } },
                   tooltip: { callbacks: { label: function (x) { return x.dataset.label + ': ' + String(x.raw).replace('.', ',') + '%'; } } } },
        scales: { x: { stacked: true, max: 100, border: { display: false }, grid: { color: '#e8ebf1' }, ticks: { color: '#5f6573', callback: function (v) { return v + '%'; } } },
                  y: { stacked: true, border: { color: '#cfd4de' }, grid: { display: false }, ticks: { color: '#212529', font: { size: 12, family: getComputedStyle(document.body).fontFamily } } } }
      },
      plugins: [textos]
    });
  });
})();
