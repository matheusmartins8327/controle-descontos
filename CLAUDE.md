# Controle de Invoices e Descontos — guia para o Claude

Sistema da Quinelato (Engenharia de Processos) para o ciclo de vida dos invoices de importação: cadastro → logística
(coleta, embarque, desembaraço, transporte) → inspeção de recebimento → desconto ao fornecedor → pagamento → dedução/liberação.
**Tudo em português do Brasil**: telas, mensagens, commits e respostas ao usuário.

## Stack e hospedagem
- Flask + sqlite3 (sem ORM) + Jinja. Excel com openpyxl, PDF com reportlab, leitura de PDF da DUIMP com pypdf.
- Gráficos de tela: Chart.js 4.4.1 servido localmente (`static/vendor/`), não por CDN.
- Produção: PythonAnywhere (plano gratuito), a partir do GitHub `main`. O usuário atualiza em **Sistema → "Verificar e
  instalar atualização"** (git reset + pip install se `requirements.txt` mudou) e depois **Reload**. Não temos acesso ao
  banco de produção: mudanças de dados precisam ser feitas por funcionalidade/migração no código.
- Futuro: migração para um servidor dedicado na empresa.

## Mapa dos arquivos
- `app.py` (~8 mil linhas): tudo do Flask — esquema (`SCHEMA`) e migrações (`init_db`), cálculos, rotas, e-mails.
- `relatorios_imp.py`: regras puras dos relatórios da importação (status, indicadores, mensal, semanal, alertas).
- `exportar_imp.py`: Excel (`xlsx`) e PDF (`Pdf`) dos relatórios.
- `inspecoes.py`: leitura da planilha do Agregador MEGA (formatos antigo e INSPECAO_RECEBIMENTOS.xlsm) e tradução por termo.
- `relatorio.py`: Excel em inglês e e-mail HTML (compatível com Outlook) do relatório de inspeção ao fornecedor.
- `duimp.py`: leitura do extrato da DUIMP (PDF).
- `qualidade.py`: relatórios de qualidade por item (v4.91/4.92): contagem por termo da falha do MEGA (inglês do glossário),
  leitura dos PDFs de medição "RCQ 43" (`ler_rcq`, `agregar_medicoes`), redução das fotos e PDF em inglês. Rotas `qualidade*` no app.py (perfil `cqr` só acessa essas). v5.38: leitura da pasta Fornecedor/Invoice/PDFs
  (`q_localizar`, `q_importar_da_pasta`, tabela `qualidade_pasta`; navegador com `webkitdirectory` ou direto no servidor).
  v5.43: medições lidas da pasta dos invoices (`pasta_invoices_rede`); fotos da `pasta_fotos_rede` (Fornecedor/Invoice/Código/foto,
  `q_importar_foto_da_pasta`, `qualidade_fotos.origem = 'pasta'`, sem termo = não usada); JS `static/pastas_comum.js` (pastas lembradas) e `qualidade_pasta.js`.
  v5.86: leitura automática pelo navegador (`static/qualidade_leitura.js` compartilhado, `qualidade_auto.js` carregado no `base.html` via
  `leitura_auto()`; rota `qualidade_pasta_alvos` filtra as pastas Fornecedor/Invoice dos invoices em andamento; config `qualidade_leitura_auto`/`_min`; v6.04: a rodada só é marcada ao terminar; `alvos` em 2 passos: fornecedores, depois pares).
- `pedidos.py` (v5.03/5.04): leitura do Excel do pedido de compra (`ler_pedido`, campos achados pelo rótulo; prévia editável: `ler_form`, `validar`) e consumo do saldo
  (`alocar`, do pedido de entrega mais antiga para o mais novo). No app.py: `calcular_saldos` (calculado na hora, nunca
  gravado), rotas `pedido*`; consumo só depois de ativado (`configuracoes.pedidos_consumo_desde`, invoices criados a partir
  dela e não históricos). v5.17: consumo ativado por fornecedor (`fornecedores_pedidos`, `consumo_ativos`); extrato do MEGA
  (`ler_extrato_mega`, tabelas `mega_*`, só o último extrato fica) e matriz pedido × item (`montar_matriz`, rota
  `pedidos_matriz`; fonte MEGA ou, com o fornecedor ativado, o sistema); data inicial digitada em `pedido_prazo_inicial`.
- Pasta do invoice na rede (v5.42): ao preencher `data_desembaraco` (`aplicar_etapa`; até v5.79 era `data_chegada`) marca `invoices.pasta_rede_pendente`;
  `criar_pastas_no_servidor` cria Fornecedor/Invoice em `configuracoes.pasta_invoices_rede` quando o servidor enxerga a rede,
  senão o aviso do topo (`aviso_pastas_rede`, `static/pastas_rede.js`, File System Access API) cria pelo navegador.
- Dados diários do MEGA (v5.88): `static/mega_pasta.js` (navegador da Engenharia, pasta lembrada `mega`) → rotas
  `inspecoes_pasta_conferir`/`inspecoes_pasta_enviar`; cada conteúdo entra uma vez (`mega_dados_arquivos.hash` UNIQUE, nomes vistos em
  `mega_dados_vistos`); importação sem prévia por `preparar_planilha_mega` + `aplicar_importacao_mega` (as mesmas da importação manual).
  v6.00: o arquivo diário só tem novidades, então a importação só acrescenta (`eventos_a_somar`); "Substituir o período" é opção da prévia.
- `templates/`: uma tela por arquivo; `rel_*.html` + `_rel_*.html` são a aba Relatórios. `static/style.css`, `filtros.js`
  (filtros de coluna: `data-filtro="lista|texto|nenhum"`), `graficos.js`.

## Conceitos centrais (app.py)
- `calcular(inv)` monta o invoice com todos os derivados; `situacao(r)`: CRIACAO → COLETA → EMBARQUE → DESEMBARACO →
  CHEGADA → INSPECAO → PAGAMENTO → DEDUCAO → LIBERACAO → SWIFT → CONCLUIDO (ou CANCELADO).
- `CAMPOS_ETAPA` (campo, rótulo, tipo, obrigatório) define as etapas logísticas; `aplicar_etapa` grava.
- `criacao_faltando`, `etapa_faltando`, `listar_pendencias` (aba Pendências), `progresso_fluxo` (Painel).
- Perfis: `admin` (Administrador: pode tudo), `engenharia` (v5.58: Engenharia de Processos sem Usuários/Sistema/E-mails/
  Carga de histórico/excluir invoice), `importacao`, `financeiro`, `consulta`, `cqr`. `pode(perfil)`; `eh_engenharia()` = admin ou
  engenharia; rotas `@somente_engenharia` × `@somente_admin`. Relatórios por setor (v5.60): `AREAS_RELATORIO`,
  `areas_relatorio()` (importacao→importação, engenharia→qualidade, financeiro→financeiro; admin/consulta→todas). Nas pendências o setor da Engenharia continua com a chave `admin`.
- Inspeção: eventos em `inspecao_eventos`, agrupados por `grupo` = `inv:<id>` (ligado ao invoice) ou `xls:<invoice do Excel>`.
  Vínculo pela NF de entrada ou pelo número (`vincular_eventos`, `religar_grupos`, `conferir_vinculos`). A importação só
  acrescenta (v6.00); a opção de substituir troca os eventos no período de laudos do arquivo (`janela_laudos`). Reclassificações em `inspecao_reclass`.
  Relatório de qualidade (v6.09): categoria e falha atuais da base, já reclassificadas (`q_falha`).
- Desconto: `calcular_desconto_inspecao(r)` (política por fornecedor; `original=True` = categorias do MEGA); versões em
  `relatorios_versoes`; envio/registro aplica a versão ao desconto (`aplicar_versao_no_desconto`).
- Invoices `historico=1` (carga de histórico) não geram pendências de cadastro/logística.
- Erros dos fluxos automáticos (v6.02): `registrar_erro(chave, fluxo, …)` / `resolver_erro(chave)` gravam em `erros_automaticos` e aparecem no
  sino para `usuarios_erros()` (config `erros_auto_usuarios`); o navegador avisa por `ErrosAuto.falhou` (`ERROS_NAVEGADOR`). Todo fluxo automático novo deve usar os dois.
- Notificações por e-mail comparam "fotografias" do invoice (`processar_notificacoes`).

## Regras que o usuário pediu (manter)
- Nome do fornecedor sempre como cadastrado no sistema (nunca em maiúsculas), inclusive nos e-mails.
- Qualquer número sem dados suficientes aparece como "—", nunca zero inventado. Moedas diferentes nunca se somam.
- Cada download (Excel/PDF) recalcula com os dados atuais; tela, Excel e PDF usam as mesmas funções.
- Mudanças em dados existentes: migração única marcada em `configuracoes` (ex.: chave `v471_fim_inspecao`).

## Como trabalhar
- **Versão**: a cada entrega, incrementar `VERSAO` em `app.py` (ex.: "4.87" → "4.88") e o título do `README.md`, e
  acrescentar no README um parágrafo "vX.YY: …" explicando a mudança em linguagem de usuário.
- **Commits**: mensagem "vX.YY: resumo em português", autor "Matheus Martins", seguindo as linhas de atribuição indicadas
  pela sessão; push direto em `main` (autorizado), com nova tentativa em caso de erro de rede.
- **Nunca** colocar no repositório (que é público): senhas (ex.: SMTP), o link da pasta do OneDrive, e-mails pessoais, dados
  reais de fornecedores/inspeção, nem identificadores de modelo de IA. Antes do commit, apagar `instance/backups/*antes-de-*`.
- **Testes**: não há suíte no repositório. Teste com um banco temporário:
  `DESCONTOS_DB=<scratchpad>/t/r.db PYTHONPATH=$PWD python3 script.py`, usando `app.app.test_client()`
  (configuração inicial em `/configuracao-inicial` com o código de `instance/codigo_instalacao.txt`; pegar o `csrf_token`
  de uma página depois do login). Para ver telas: Playwright (Chromium já instalado) com o servidor em uma porta local.
- Dependências: `pip install --ignore-installed blinker -r requirements.txt` (o blinker do Debian atrapalha o pip).
- Respostas ao usuário: em português, objetivas, dizendo o que mudou, como usar e o que foi testado; pedir reload/atualização.
