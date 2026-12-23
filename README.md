# Controle de Invoices e Descontos (v6.09)

Sistema único que controla o ciclo completo de cada invoice de fornecedor, da criação até o pagamento completo,
reunindo **Importação**, **Engenharia de Processos** (inspeção e descontos) e **Financeiro** (pagamentos).
Valores em **dólar, euro ou real**. Visual na identidade da **Quinelato** (azul #327FEF, fonte Plus Jakarta Sans e logo, conforme quinelato.com.br). Arquivos (Swift de cada pagamento e documentos dos lançamentos financeiros) são **anexados direto no sistema** e ficam no servidor.

## Hospedagem na nuvem: PythonAnywhere (recomendado)

O sistema fica no ar 24h em `https://matheusmartins8327.pythonanywhere.com`, sem depender de nenhum computador ligado.
Os usuários acessam pelo navegador, de qualquer lugar (o link pode ser salvo no OneDrive, Teams ou favoritos).

### Instalação (uma única vez, ~10 minutos)
1. Crie uma conta gratuita em https://www.pythonanywhere.com/registration/register/beginner/ com o usuário **matheusmartins8327**.
2. Aba **Web** → **Add a new web app** → **Next** → **Manual configuration** → **Python 3.11** → **Next**.
3. Aba **Consoles** → **Bash**. Cole o comando abaixo e tecle Enter:
   ```
   bash <(curl -s https://raw.githubusercontent.com/matheusmartins8327/controle-descontos/main/deploy/pythonanywhere_instalar.sh)
   ```
   No final aparece o **código de instalação** (6 dígitos). Anote.
4. Aba **Tasks** → em *Scheduled tasks*, escolha um horário de madrugada (ex.: 03:00 UTC) e cadastre o comando:
   ```
   bash ~/controle-descontos/deploy/tarefa_diaria.sh
   ```
5. Abra `https://matheusmartins8327.pythonanywhere.com`, informe o código de instalação e crie sua conta de administrador.

### Atualizações
- **Automáticas:** a tarefa diária faz backup do banco e instala a versão mais recente publicada no GitHub.
- **Na hora:** menu **Sistema** → **Verificar e instalar atualização** (somente administrador).

### Cuidados
- No plano gratuito, o PythonAnywhere pede que você clique em **"Run until 3 months from today"** (aba **Web**) a cada 3 meses; eles avisam por e-mail antes. O plano pago (~US$ 5/mês) remove essa exigência.
- Backups ficam em `controle-descontos/instance/backups` (aba **Files** do PythonAnywhere, de onde podem ser baixados).
- Para levar dados de um computador para o servidor: aba **Files** → `controle-descontos/instance/` → **Upload** do arquivo `descontos.db` e depois **Reload** na aba **Web**.

## Uso em um computador local (alternativa)

## Como abrir no Windows (passo a passo)

**1. Instale o Python (só na primeira vez)**
- Acesse https://www.python.org/downloads/ e clique em **Download Python**.
- Abra o instalador e, **antes de clicar em "Install Now", marque a caixa "Add python.exe to PATH"** (na parte de baixo da primeira tela).
- Conclua a instalação.

**2. Extraia a pasta do sistema**
- Clique com o botão direito no arquivo `controle-descontos.zip` → **Extrair tudo…**
- Escolha um local fixo, por exemplo `C:\ControleDescontos`. Não rode o sistema de dentro do .zip nem da pasta Downloads, porque o banco de dados fica dentro desta pasta.

**3. Abra o sistema**
- Dentro da pasta extraída, dê **dois cliques** em **`Iniciar Controle de Descontos.bat`**.
- Na primeira vez ele prepara o sistema (precisa de internet, leva 1–2 minutos).
- O navegador abre sozinho em **http://localhost:5000**. Na primeira vez, crie a sua conta de administrador.
- Se o Windows perguntar sobre o **Firewall**, clique em **Permitir** (redes privadas) para que os colegas consigam acessar.
- **Mantenha a janela preta aberta** enquanto o sistema estiver em uso. Fechar a janela desliga o sistema.

**4. Acesso dos outros usuários**
- A janela preta mostra o endereço para a rede, por exemplo `Outros na rede: http://192.168.0.15:5000`.
- Os colegas abrem esse endereço no navegador deles (estando na mesma rede da empresa). Não precisam instalar nada.
- O computador onde o sistema roda precisa estar ligado e com a janela aberta.

### Pelo cmd (alternativa)
```
cd C:\ControleDescontos
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py
```

### Problemas comuns
| Sintoma | Solução |
|---|---|
| `'python' não é reconhecido…` ou abre a Microsoft Store | Python não instalado ou sem "Add to PATH". Reinstale marcando a opção. |
| `No such file or directory: app.py` | O cmd não está na pasta do sistema. Use `cd` para a pasta onde extraiu, ou use o arquivo `.bat`. |
| Colegas não conseguem acessar | Verifique se a janela está aberta, se estão na mesma rede e se o Firewall permitiu o Python. |
| Porta 5000 ocupada | Rode `set PORT=5050` antes de `python app.py` e acesse `:5050`. |

## Atualizações automáticas

Toda vez que o sistema é aberto pelo `Iniciar Controle de Descontos.bat`, ele verifica no GitHub se há uma versão nova e se atualiza sozinho:
- Antes de atualizar, é feito um **backup automático do banco** em `instance\backups` (mantém os 20 mais recentes).
- A pasta `instance` (seus dados) nunca é alterada pela atualização.
- Sem internet, o sistema abre normalmente com a versão atual.
- Se o sistema estiver aberto, **feche a janela preta e abra novamente** para receber a atualização.

## Fluxo do invoice

| # | Etapa | Quem informa | Informações |
|---|-------|--------------|-------------|
| 1 | Criação do invoice | Importação | Fornecedor, nº, moeda, **data de assinatura**, **condição de pagamento** (uma ou mais parcelas), agente de carga, despachante, grupo de consolidação, coleta programada e itens (código, descrição, quantidade e preço original) e o **invoice assinado** (arquivo anexado, obrigatório), digitados ou **carregados de uma planilha Excel**. Aparece a **janela de descontos aprovados** do fornecedor (mesma moeda) para deduzir um ou mais, total ou parcialmente; o **valor final** é calculado após as deduções |
| 2 | Coleta | Importação | Data da HAWB e data real de coleta |
| 3 | Embarque | Importação / Financeiro | ETD e ETA planejados (obrigatórios para salvar), ETD e ETA reais; **banco de débito** (Financeiro, obrigatório para concluir a etapa) |
| 4 | Desembaraço | Importação | Data de emissão da DUIMP (e o arquivo da DUIMP, opcional) → data de parametrização, canal (Verde, Amarelo ou Vermelho), exigências da ANVISA, data de desembaraço e **número da NF**. DUIMP e boleto do ICMS seguem por e-mail, fora do sistema (não são anexados nem guardados) |
| 5 | Transporte Terrestre | Importação | Data programada de chegada (obrigatória), data real de chegada na fábrica e **NF Liberada** (sem essa marcação o fluxo não segue para a Inspeção) |
| 6 | Inspeção | Engenharia (administrador) | Fim da inspeção e se há desconto; se sim: valor, data do relatório e aprovação do fornecedor (Enviado → Aprovado) |
| 7 | Pagamento | Financeiro | Pagamento de cada parcela (integral, ou parcial quando há valor segurado), com Swift |
| 8 | Dedução e liberação | Importação / Financeiro | O desconto é deduzido em próximo(s) invoice(s); quando eles chegam, o Financeiro libera o valor segurado, com Swift |

**DUIMP enviada ao banco (v4.33):** depois de preenchida a data de emissão da DUIMP, o Financeiro marca na etapa Desembaraço
a caixa **DUIMP enviada ao banco**. Não trava o processo, mas enquanto não for marcada fica uma pendência do Financeiro.
(Invoices que já tinham chegado à fábrica antes desta versão não geram essa pendência.)

**E-mail do relatório de inspeção (v4.67):** mostra também o **desenvolvimento da qualidade** do fornecedor nos últimos 5
invoices inspecionados (ou quantos houver), com unidades, % A+B e a barra A/B/C/D de cada um. O invoice do relatório é sempre
o último da lista: só entram os inspecionados antes dele (pela data de inspeção; na mesma data, pela ordem do número do invoice),
inclusive os que só existem na base do MEGA (relação de nomes MEGA × sistema). Categorias finais, já com as reclassificações.
v4.68: a % de cada categoria fica em colunas próprias (A, B, C, D) e a barra só tem as cores, com cada parte na largura exata da
sua porcentagem; invoices do Excel que trazem o nome do fornecedor junto ("TECHNIMEN - 01-QNT-26-27") aparecem só com o número.
v4.69: a barra tem largura fixa (180 px) para caber em qualquer janela de e-mail. **Abrir no Outlook** baixa o e-mail pronto
(.eml marcado como não enviado, com destinatários, assunto, texto, assinatura e o Excel anexo): o Outlook do computador o abre
como e-mail novo, que sai pela conta logada nele. Depois do envio, "Registrar como enviado" atualiza o desconto do invoice.
v4.70: o arquivo do Outlook leva só a versão HTML do e-mail (a alternativa em texto simples fazia o Outlook abrir sem formatação).
**Apagar versão do desconto** (admin, só a última, na tela de inspeção do invoice): se já foi registrada/enviada, desfaz o efeito —
revisão: o desconto volta ao valor anterior; versão 1: o desconto é apagado e o invoice volta a aguardar o relatório. Bloqueado se o
desconto já foi usado em deduções/liberações que o valor anterior não comporta. Fica registrado no histórico do invoice.
v4.71: ao enviar/registrar o relatório ao fornecedor, a **data real do fim da inspeção** passa a ser a última REPORT DATE dos
eventos do invoice (com registro no histórico quando muda). Na atualização, os invoices com relatório já enviado/registrado são
ajustados uma vez.
v4.72: o Excel do relatório de inspeção não é mais anexado à mão no invoice (nem na revalidação): o relatório é feito pela
plataforma, que guarda as versões, os eventos e o Excel gerado no envio.
v4.74: no invoice, a seção Inspeção e desconto tem o botão **Fazer o relatório de desconto**, que abre os eventos de inspeção
do invoice direto no fechamento (cálculo, versões e envio); sem eventos ligados, o botão fica desabilitado com o aviso.
v4.75: a importação de inspeções aceita o formato novo do MEGA (INSPECAO_RECEBIMENTOS.xlsm, aba DADOS): RAZAO = fornecedor,
PRODUTO = PRODUCT, QUANTIDADE_INSP = QUANTITY, DESCR_CRITERIO = categoria, ACAO = COMMENTARY, DATA_DO_LAUDO = REPORT DATE,
PROFORMA = INVOICE (o formato antigo continua valendo). A família em inglês, que o formato novo não traz, vem da base (mesma
família ou mesmo produto). Como a planilha nova é semanal (só os eventos novos), a importação troca, em cada invoice, só os
eventos com laudo dentro do período que a planilha cobre e mantém os anteriores (a prévia mostra o período e os mantidos).
v4.76: nas Pendências da Engenharia de Processos aparecem sempre os descontos ainda não aprovados (inclusive de invoices da carga de
histórico): "Enviar o relatório" (não enviado) e "Desconto aguardando aprovação do fornecedor" (enviado; em vermelho depois do
prazo de 7 dias do e-mail, para marcar como aprovado).
v4.77: ao deduzir um desconto aprovado num próximo invoice (na criação do invoice e no bloco de deduções do invoice), aparecem o
valor do desconto e a **observação escrita** nele (o texto automático "Relatório de inspeção · versão N" não aparece).
v4.78: invoices **aguardando inspeção** aparecem sempre nas Pendências da Engenharia de Processos, inclusive os da carga de
histórico (que pulam a logística e começam na inspeção): "Aguardando inspeção: registrar o fim da inspeção" e, com a data
registrada, "Relatório de Inspeção Pendente".
v4.79: a pendência "Desconto aguardando aprovação do fornecedor" tem como data o envio do relatório + 7 dias (prazo dado no
e-mail). Data do envio: envio/registro do relatório pela plataforma; sem ele, quando o desconto foi marcado como enviado; por
último, a data do relatório. Depois da data, fica vencida (vermelho) para marcar como aprovado.
v4.81: **Fornecedor sem desconto** (configuração do fornecedor; só a Engenharia de Processos altera): ligado, o desconto de todos
os invoices do fornecedor fica em 0 — a inspeção é concluída sem desconto quando o invoice chega na fábrica e o relatório da
plataforma calcula C e D a 0% — e o pagamento após a HAWB é liberado automaticamente ao Financeiro. Descontos já registrados
não mudam; desligado, tudo volta à política e à liberação manual.
v4.82: o invoice pode ser salvo **sem o código** (escolhido pelo fornecedor): fica como prévia, com o número provisório
"SEM CÓDIGO n", e o cadastro só é concluído quando o código for informado (fica no histórico). Na importação de inspeções, o
número provisório nunca liga eventos, e a parte do invoice do Excel que é só o nome do fornecedor ("GEMKIND" em
"GEMKIND - GK-114-26") não vale como número do invoice.
v4.83: **conferência dos vínculos da inspeção**: eventos ligados a um invoice do sistema que não batem mais com ele (nem pela NF
de entrada, nem pelo número) voltam a ser um invoice "Excel" separado. Roda uma vez ao abrir Inspeções depois da atualização,
a cada importação, ao salvar o invoice ou a NF, e pelo botão "Conferir vínculo com o invoice" na tela de eventos (Engenharia).
Invoices com relatório já enviado não mudam.
v4.84: na aba Pendências, o filtro "O que fazer" é uma lista com o tipo de pendência (ex.: "Coleta: completar a etapa",
"Pagar invoice", "Desconto aguardando aprovação do fornecedor"), sem os detalhes variáveis de cada linha.
v4.85: os eventos de inspeção (Excel) são ligados ao invoice assim que a **NF de entrada** (ou o número) é salva no invoice — na
tela do invoice, na aba Importação ou na edição — e também ao abrir a tela de Inspeções ou os eventos de um invoice do Excel
(que levam direto ao invoice do sistema). Antes, isso só acontecia na importação da planilha.
v4.86: reclassificação com **"Só parte da quantidade"**: a quantidade informada recebe a nova categoria/falha e o restante do
evento mantém a classificação original (ex.: 5 peças C "TRINCAS / REGULAGEM" → 4 B "REGULAGEM" + 1 C original). Bloqueia
quantidade maior que a do evento, não inteira ou zero, já na tela (com a quantidade máxima na dica e confirmação da divisão);
a quantidade igual à do evento reclassifica o evento inteiro.
v4.88: **Base de dados de inspeção → "Exportar Excel"**: baixa os eventos do filtro da tela (fornecedor, invoice, item,
categoria, defeito, período, só reclassificados), de todas as páginas. Se houver filtros nas colunas da tabela, vão só as
linhas visíveis. A planilha traz fornecedor, invoice, NF, item, descrição, lote, quantidade, categoria final e original,
comentário (atual, original e em inglês), datas, inspetor e os dados da reclassificação, com os filtros usados no título.
v4.89: a exportação da base de dados de inspeção não derruba mais o site com muitos eventos: a planilha é gravada linha
a linha (60 mil eventos: de ~40 s e 650 MB de memória para ~8 s e 80 MB).
v4.90: **Sistema → "Verificar e instalar atualização"** não dá mais "Internal Server Error": se o backup do banco falhar
(ex.: espaço em disco esgotado no plano gratuito), as cópias antigas são apagadas e o backup é refeito; se ainda assim não
der, a atualização continua com um aviso, e qualquer outra falha aparece na tela com o motivo. Os backups passam a ser no
máximo 15 cópias e ~150 MB (antes, 30 cópias), e a tela Sistema mostra quanto eles ocupam.

v4.91: nova aba **Relatórios de Qualidade**: um relatório por item do invoice, inteiro em inglês, para o fornecedor (só itens
com peça B, C ou D ou medida fora da especificação). O **CQR** (novo perfil, que só vê esta aba) envia as fotos dos defeitos na
hora da inspeção, escolhendo o invoice, o item e o defeito em listas; as fotos ficam "Aguardando dados" até a importação da base
do MEGA, que traz as quantidades. O **Catálogo de defeitos** padroniza os nomes (português para o CQR, inglês para o relatório) e
liga os termos do MEGA a cada defeito como sinônimos; defeito novo sugerido pelo CQR fica provisório até a Engenharia de Processos
aprovar, mesclar com um existente ou recusar (o sistema mostra os nomes parecidos para evitar repetição). Em cada item: ocultar os
defeitos que não vão ao fornecedor (sem mudar o desconto, e as reclassificações do desconto não mudam o relatório), medições
(cotas A a K e dureza), observação em inglês, prévia do PDF, **aprovar** ou **devolver ao CQR**. Itens a aprovar aparecem em
Pendências; mudança depois da aprovação deixa o relatório "Desatualizado". C + D acima de 20% faz o relatório pedir uma solução
ao fornecedor (o limite não aparece no relatório). O envio diário automático dos aprovados fica desativado por enquanto: baixe os
PDFs (um por item ou .zip do invoice) e use "Marcar como enviado".

v4.92: a aba **Relatórios** agora é organizada em três áreas, escolhidas no topo da tela: **Importação** (Indicadores,
Itens por situação, Importações por canal, Relatório mensal e Resumo semanal), **Qualidade** (Descontos e
Reclassificações) e **Financeiro** (ainda sem relatórios próprios; por enquanto indica o Fluxo de pagamentos). Dentro de
cada área, os relatórios aparecem como sub-abas, como antes. A aba **Relatórios de Qualidade** (relatórios por item
ao fornecedor, usada pelo CQR) continua separada, com um atalho a partir de Relatórios → Qualidade.

v4.93: a barra de abas do topo, que já não tinha espaço, virou um **menu lateral** à esquerda, organizado por áreas:
**Acompanhamento** (Painel, Pendências), **Importação** (Processos de importação, Fornecedores), **Financeiro** (Fluxo de
pagamentos, Lançamentos financeiros), **Descontos e qualidade** (Descontos e inspeções, Relatórios de qualidade),
**Análises** (Relatórios) e, para o Administrador, **Administração** (Usuários, E-mails automáticos, Sistema, Carga de
histórico — antes escondidos no menu da conta). O botão **Novo invoice** fica no alto do menu. A seta ao lado do logo
**recolhe o menu** para só os ícones (o nome aparece ao passar o mouse), deixando mais espaço para as tabelas; a escolha
fica lembrada no navegador. No celular, o menu abre pelo botão ☰ e fecha com Esc ou tocando fora. O item da tela atual
fica destacado (inclusive nas telas internas, como o detalhe do invoice ou a base de inspeção). Novas telas entram no menu
com uma linha em `templates/base.html`, no grupo certo, sem apertar as demais.

v4.94: o menu lateral agora **abre sozinho quando o mouse chega perto da borda esquerda** e fecha quando o mouse se
afasta. Não há mais seta para expandir ou recolher. Fechado, ele mostra só os ícones; aberto, fica por cima da tela
(o conteúdo não se mexe). Há um pequeno atraso para não abrir quando o mouse só passa pela borda. Pelo teclado (Tab),
o menu abre ao receber o foco, e o Esc fecha. No celular continua igual: botão ☰ para abrir, × ou toque fora para fechar.

v4.95: novo relatório **Relatórios → Qualidade → Evolução do fornecedor**: um gráfico de barras 100% empilhadas mostra, ao
longo do tempo, o % de peças A, B, C e D, com a linha do % de C + D por cima. Duas configurações: **Por mês** (uma barra por
mês do período; mês sem inspeção aparece com "—") e **Por invoice** (uma barra por invoice, na ordem do primeiro laudo). Em
cima de cada barra aparece o **total de peças inspecionadas** daquele mês ou invoice. Os filtros (período, fornecedor,
família e item) atualizam o gráfico na hora, sem recarregar a página, e cada um só oferece o que existe nos filtros acima
dele (ex.: só as famílias do fornecedor escolhido). Abaixo do gráfico, a tabela com as quantidades e os %, e os botões
Baixar PDF e Baixar Excel geram os arquivos com os mesmos filtros. A data de cada evento é a REPORT DATE (data do laudo) ou,
sem ela, a data da inspeção; vale a categoria final (depois das reclassificações).

v4.96: no relatório **Evolução do fornecedor**, o título do gráfico mostra sempre o período analisado. **Por mês**, vale o
período escolhido em De/Até (padrão: os últimos 12 meses), ex.: "jan/26 a dez/26 (12 meses)". **Por invoice**, o padrão
passa a ser os **últimos 10 invoices** dos filtros escolhidos (ex.: do fornecedor filtrado), de qualquer data, e o título
mostra as datas dos laudos do primeiro ao último. No campo **Mostrar** dá para trocar para os últimos 5, 20, 30 ou 50
invoices, ou para "Todos do período" (aí voltam os campos De/Até). Cartões, tabela, Excel e PDF seguem a mesma escolha.

v4.97: no gráfico da **Evolução do fornecedor**, a linha preta do % de C + D virou uma **linha azul com o % de A + B**
(peças aprovadas), mais grossa e com pontos destacados. A tabela continua mostrando também o % de C + D.

v4.98: na aba **Processos de importação** dá para **anexar a DUIMP sem abrir o invoice**. Na linha de cada invoice aparece o
botão **Anexar DUIMP** (sem precisar expandir) ou o selo verde **✔ DUIMP** (clique para abrir o arquivo); ao expandir, o card
**Desembaraço** mostra os arquivos da DUIMP, **Anexar outro** e **Dados da DUIMP / fator**. Ao anexar um PDF, abre a conferência
dos dados da DUIMP como antes e, ao salvar, o sistema volta para a aba Importação com o invoice aberto.

v4.99: na aba Importação o anexo da DUIMP fica logo **abaixo da data de emissão da DUIMP**, como na tela do invoice, e nomes
de arquivo compridos são cortados com "…" (não passam mais por cima dos outros campos). Na conferência dos dados da DUIMP:
**ICMS** e **Frete internacional + taxas** vêm vazios (com "Criar lançamento": só lança se você digitar o valor); a linha
**Multa / taxas adicionais** só aparece se já houver valor ou lançamento; e há duas linhas novas, vazias e com "Criar lançamento":
**Armazenagem** (escolha zona primária ou secundária) e **Desconsolidação** (nova categoria de custo, entra no fator).

v5.00: Relatórios de Qualidade sem cadastro próprio de defeitos: **os defeitos são os termos da falha do MEGA** (os mesmos
da base de inspeção), com o nome em inglês do glossário de **Termos de tradução** (o mesmo do relatório de desconto). Na foto,
o CQR escolhe entre os defeitos encontrados no item, no invoice ou já registrados na base (ou escreve, se ainda não estiver no
MEGA); termo sem tradução pode ser traduzido direto na tela do item. As **medições são lidas dos PDFs "RCQ 43 - Registro de
Inspeção"**: envie um ou vários por item (ou vários de uma vez na tela do invoice, cada um vai para o item do código escrito
nele). Cada relatório é um lote/sequência diferente: as peças medidas se somam e o relatório ao fornecedor mostra só a
especificação e o menor e o maior valor encontrado em todos eles. O mesmo PDF (mesma sequência) não entra duas vezes, e PDF
de outro item ou de outra fatura é recusado. O Catálogo de defeitos da v4.91 foi retirado.

v5.01: novo campo obrigatório **Chave da DUIMP** (só números) na etapa **Desembaraço**, logo abaixo do anexo da DUIMP, na aba
Importação e na tela do invoice. Quem preenche é a Importação; sem a chave o Desembaraço não é concluído (aparece em "Para
concluir" e nas pendências). Invoices que já tinham concluído o desembaraço antes desta versão ficam dispensados.

v5.02: novo campo obrigatório **Data de liberação da coleta** no cadastro do invoice (etapa 1), à esquerda da data programada
de coleta, preenchido pela Importação. Sem ela o cadastro não é concluído (aparece em "Falta" e nas pendências). Invoices com
cadastro já concluído antes desta versão e os da carga de histórico ficam dispensados.

v5.03: novo menu **Importação → Pedidos de compra**. A Importação clica em **Novo pedido**, anexa o pedido em Excel (formato
padrão, aba "P.O. NUMBER") e o sistema mostra uma **prévia** com número, data do pedido, termo de pagamento, data de entrega,
incoterm e itens (código Quinelato, código do fornecedor, descrição, quantidade e preço unitário). Na prévia escolhem-se o
fornecedor (já sugerido pelo cabeçalho da planilha, ex.: "Orthogent Reference") e a moeda, e o pedido só é gravado ao clicar em
**Publicar pedido**; a planilha fica anexada ao pedido. O número do pedido não se repete: se ele já existir, a prévia avisa e
mostra as informações do pedido que está no sistema. Cada pedido mostra o que foi embarcado e o **saldo a embarcar** por item,
com o prazo (no prazo, vence em até 30 dias, atrasado, embarcado no prazo ou com atraso, conferido pela **data de liberação da
coleta** do invoice); a tela **Saldo a embarcar** lista todos os itens em aberto por data de entrega (Excel e PDF) e o Painel mostra os
pedidos atrasados. Os itens dos invoices consomem o saldo pelo mesmo fornecedor e código Quinelato, **sempre do pedido de entrega
mais antiga para o mais novo** (ex.: embarque de 300 com pedidos de 200, 50 e 300 consome 200 + 50 + 50), só de pedidos com data
igual ou anterior à do invoice; editar ou cancelar o invoice devolve o saldo. A tela do invoice ganhou o quadro "Pedidos de
compra" (de quais pedidos sai cada item, preço diferente do pedido, quantidade acima do saldo ou item sem pedido). **Período de
teste:** por enquanto nenhum invoice consome saldo (o quadro do invoice mostra só uma simulação). Quando o teste terminar, o
Administrador usa **Ativar consumo de saldo** na tela Pedidos de compra: só invoices criados a partir desse momento consomem; os
anteriores e a carga de histórico nunca consomem. A Importação pode cancelar um pedido (com motivo) e o Administrador pode excluir
um pedido publicado por engano (libera o número).

v5.04: a **prévia do pedido de compra é editável**: número, data do pedido, data de entrega, termo de pagamento, incoterm e
todos os itens (códigos, descrição, quantidade e preço) podem ser ajustados antes de publicar, além de incluir ou remover
itens. O que a planilha não trouxe (ex.: sem "DELIVERY DATE") aparece destacado para digitar. Ao publicar, o sistema confere
de novo (campos obrigatórios, quantidade e preço maiores que zero, número já cadastrado) e registra no histórico do pedido o
que foi ajustado em relação à planilha.

v5.05: a **Data de liberação da coleta** e a **Data programada de coleta** saíram do cadastro do invoice e foram para a
etapa **Coleta**, que agora fica nesta ordem: Data de liberação da coleta (obrigatória), Data programada de coleta, Data real
de coleta e Data da HAWB. O cadastro inicial não pede mais essas datas. Invoices que já tinham concluído a coleta e os da carga de histórico
ficam dispensados da data de liberação. O preenchimento por grupo de consolidação também inclui as quatro datas da Coleta.

v5.06: nova condição de pagamento **"Após o pedido"**: a parcela vence na **data do pedido + X dias**. No cadastro do invoice
há o campo **Data do pedido**, obrigatório quando houver parcela desse tipo (sem ele o cadastro não é concluído). Pode ser
combinada com as outras (ex.: 30% antecipado + 70% 45 dias após o pedido) e também usada na condição padrão do fornecedor e na carga
de histórico. Como a antecipada, a parcela após o pedido não depende da liberação da Engenharia de Processos (só as após a HAWB dependem).

v5.07: na aba **Processos de importação**, os cartões do topo passam a se chamar **Cadastro de Fatura**, **Coleta no
Fornecedor**, **Transporte Aéreo**, **Desembaraço** e **Transporte Terrestre** (sem o número da etapa; as quantidades continuam
as mesmas). Novo filtro **Código do item**: mostra só os invoices que têm o item e, na linha de cada um, a quantidade dele no
invoice (o mesmo item em mais de uma linha é somado; parte do código também encontra).

v5.08: nos relatórios da área **Qualidade**, o indicador passa a ser o **% de peças A + B** (aprovadas) no lugar do % de
C + D: na Evolução do fornecedor (cartão, coluna da tabela, Excel e PDF) e nos Descontos (cartão "Peças A + B", vermelho
quando fica abaixo de 95%, e gráfico do PDF "% de peças A + B por fornecedor").

v5.09: novo relatório **Relatórios → Qualidade → Matriz de fornecedores**: uma linha por item (com a família e a descrição)
e uma coluna por fornecedor, com o **% de peças A + B** que cada fornecedor teve naquele item (embaixo, as peças
inspecionadas; ao passar o mouse, também o número de invoices). As células são coloridas: verde a partir de 95%, amarelo de
80 a 95% e vermelho abaixo de 80%; "—" = o fornecedor não teve o item inspecionado no período. Os **filtros rápidos** ficam
no cabeçalho das colunas Família (lista) e Item (busca pelo código ou pela descrição) e, ao filtrar, as colunas passam a
mostrar só os fornecedores que já tiveram aqueles itens inspecionados. O período vem com os **últimos 365 dias** e pode ser
mudado em De/Até. **Baixar Excel** traz a matriz com os mesmos filtros (aba "% A + B" e aba "Peças inspecionadas"). A data
de cada evento é a REPORT DATE (ou, sem ela, a data da inspeção) e vale a categoria final.

v5.10: na **Matriz de fornecedores**, uma linha **"Total do filtro"** no rodapé da matriz (sempre visível, mesmo rolando a
tabela) mostra o **% de A + B de cada fornecedor** considerando todos os itens do filtro atual. O cálculo soma as peças de
todos esses itens (ponderado pelas peças, não a média dos %), e embaixo aparecem as peças e quantos itens entraram na conta.
O total muda na hora ao filtrar família ou item, usa as mesmas cores da matriz e também aparece no Excel.
v5.11: fornecedor configurado como **"Sem desconto"** não gera mais pendência de envio de relatório: nem "Enviar o
relatório de inspeção (desconto) ao fornecedor" nem "Relatórios de qualidade pendentes de aprovação / em preparação". Na aba
Qualidade, os itens desses fornecedores aparecem como **"Sem relatório (fornecedor sem desconto)"** (contados na coluna
"Sem relatório"); relatórios que já tinham sido enviados continuam no histórico. Desligando a marcação, tudo volta ao normal.
v5.12: os **Relatórios de qualidade** por item ficam **desativados** até a mudança de processo acontecer: a aba some do
menu, não aparecem pendências de relatórios de qualidade e o perfil CQR vê só um aviso. O restante do sistema funciona como
antes. Para ligar ou desligar: Administração → Sistema → "Relatórios de qualidade por item". Fotos, medições e aprovações já
cadastradas ficam guardadas.

v5.13: no relatório **Relatórios → Qualidade → Descontos**, o período (De/Até) passa a valer pela **data do relatório
enviado ao fornecedor** (envio ou registro pela plataforma ou, sem isso, quando o desconto foi marcado como enviado), e não
mais pela data de fim da inspeção. Invoices inspecionados sem desconto (não há relatório a enviar) continuam entrando pela
data de fim da inspeção; desconto cujo relatório ainda não foi enviado fica fora do período e aparece em "Em aberto". O
gráfico "Descontos por mês" também usa a data do envio. A tabela **Em aberto** ganhou a coluna **Relatório enviado** ("não
enviado" quando ainda falta enviar), e o Excel/PDF trazem a mesma coluna (a aba "Descontos" mostra o envio e o fim da
inspeção).

v5.14: no relatório **Descontos**, a tabela **Em aberto** passa a vir em ordem de **data do relatório enviado, do mais
recente ao mais antigo**. Os descontos com relatório ainda não enviado ficam no topo (são os que faltam enviar) e os
descontos avulsos (sem relatório) no fim. O Excel e o PDF seguem a mesma ordem. A tabela também ganhou **filtros por coluna** (lista de
fornecedores e de situações; busca por invoice e pela data do envio, ex.: "11/2026") e ordenação ao clicar no título de
cada coluna, como na aba Descontos e inspeções.

v5.15: o **Banco de débito** não trava mais o processo: a etapa de Embarque é concluída sem ele e o invoice segue para as
próximas etapas. O campo continua como **pendência do Financeiro** (aba Pendências e e-mail ao cadastrar o ETA real) até ser preenchido.

v5.16: a **Data da HAWB** também não trava mais o processo: a Coleta é concluída com a data de liberação e a data real de
coleta, e o invoice segue. Depois da coleta, a HAWB vazia fica como **pendência da Importação** ("Informar a data da HAWB")
até ser preenchida. Enquanto isso, as parcelas após a HAWB ficam sem vencimento (a definir), como antes.

v5.17: nova **Matriz de pedidos em aberto** (Pedidos de compra → "Matriz de pedidos em aberto (MEGA)"). A Importação importa o
**extrato de pedidos do MEGA** (o .xls do relatório, como sai do sistema); a prévia mostra o saldo por fornecedor, os pedidos
novos e encerrados e as datas programadas que mudaram desde o último extrato (essas mudanças ficam guardadas como histórico de
reprogramação). Escolhendo o fornecedor, a matriz mostra os **pedidos nas colunas**, do mais atrasado à esquerda para o mais
recente à direita, com a **data inicial de entrega** logo abaixo do número (digitada ali mesmo, salva na hora e mantida entre
extratos; pedidos sem data ficam depois, pelo número), os **códigos nas linhas** e a quantidade ainda não cumprida de cada item
em cada pedido, com o total por pedido, por item e do fornecedor. O que já tem processo de importação (embarcado, ainda não
recebido) fica fora por padrão; a opção "Incluir o que está em trânsito" soma essa quantidade. Passando o mouse numa quantidade
aparecem as datas programadas atuais; há filtro de código e Excel no mesmo layout. Fornecedores que não são de importação podem
ser ocultados (Administrador). O **controle de saldo pelos invoices passa a ser ativado fornecedor a fornecedor**: na ativação, os
pedidos em aberto do fornecedor no extrato que ainda não estão no sistema são trazidos (saldo ainda não embarcado, sem preço,
com a data inicial como prazo; todos precisam ter a data inicial); a partir daí os invoices novos dele consomem o saldo e a
matriz dele passa a vir do sistema. Fornecedores ainda não ativados seguem sem essa exigência (a tela do invoice não cobra pedido
deles).

v5.18: controle de **envio do processo ao agente de carga e ao despachante**, visível só para a Importação (e a Engenharia
de Processos). Na aba Processos de importação (ao abrir o invoice) e na seção Logística do invoice há duas caixas de marcar com
o nome cadastrado: "Agente de carga: …" e "Despachante: …". Enquanto não marcadas, geram a pendência da Importação "Enviar o
processo ao agente de carga/despachante (nome)", sem travar o processo. Só aparecem depois do cadastro concluído e quando o nome
está informado; invoices que já chegaram à fábrica e os da carga de histórico não viram pendência.

v5.19: na aba Processos de importação, as marcações de envio ao **agente de carga** e ao **despachante** passaram para a
linha de cada invoice (sem precisar abrir), ao lado do anexo da DUIMP; aparecem também em invoices com cadastro incompleto.
Na tela do invoice continuam no topo da seção Logística.

v5.20: a tela **Fornecedores MEGA × sistema** (Descontos e inspeções → Inspeções) passou a listar também os fornecedores do
extrato de pedidos do MEGA, com a quantidade de pedidos em aberto, e mostra se o nome do sistema existe no cadastro de
Fornecedores. Filtros "Sem fornecedor no cadastro" e "Com pedidos em aberto no MEGA". Na matriz de pedidos há o botão
"Relacionar nomes de fornecedores", e na prévia do extrato o aviso "não encontrado" leva direto para a relação.

v5.21: quando o invoice ainda não tem **agente de carga** ou **despachante** cadastrado, ao lado da marcação de envio aparece
um campo para escrever o nome e **Salvar** (ou Enter): o nome fica gravado no cadastro do invoice (com registro no histórico) e a
marcação de envio passa a valer. Funciona na linha do invoice da aba Processos de importação e na seção Logística do invoice.

v5.22: a aba **Processos de importação** passou a usar a largura toda da tela (antes ficava limitada ao centro), e a linha de
cada invoice mostra o **valor do invoice** ao lado do fornecedor.

v5.23: gráficos dos relatórios com **aparência revista** (Qualidade → Descontos e Reclassificações, e o mesmo padrão nos
gráficos de barras da Importação): números no formato brasileiro (ex.: "12,7 mil" na ponta da barra e "US$ 10 mil" no eixo;
o valor exato aparece ao passar o mouse), "%" no eixo dos percentuais, barras mais finas com a ponta arredondada, grade
discreta só no eixo dos valores e a mesma fonte da tela. Os rankings com nomes longos (% de desconto por fornecedor,
desconto reduzido por fornecedor e peças reclassificadas por motivo) viraram **barras horizontais**, do maior para o menor,
com os nomes legíveis sem inclinar; a altura do gráfico cresce com o número de fornecedores. No gráfico de qualidade por
fornecedor, as partes A/B/C/D ganharam uma separação branca.
v5.24: **Base de dados de inspeção** com filtro de **Família** (lista com as famílias que vêm do MEGA). A família também
aparece numa coluna da tabela da tela e na planilha do **"Exportar Excel"** (coluna "Família", ao lado da descrição; "—"
quando o evento não tem família), e o filtro escolhido vai para o título da planilha.

v5.25: na linha de cada invoice da aba **Processos de importação**, o botão de anexar a DUIMP saiu (a DUIMP continua sendo
anexada ao abrir o invoice, no card Desembaraço) e no lugar entrou a escolha do **aeroporto de chegada** da carga: **GRU** ou
**VCP**. A escolha é salva na hora (com registro no histórico) e aparece também no cadastro, na tela do invoice. Só a Importação
(e a Engenharia de Processos) altera; os demais perfis só veem.

v5.26: na linha de cada invoice da aba Processos de importação, as marcações de **agente** e **despachante** ficaram centralizadas
na altura, alinhadas com o restante da linha.

v5.27: **Número da HAWB para UPS** — quando o agente de carga é a UPS, a etapa de Coleta ganha o campo opcional "Número da HAWB", preenchido pela Importação; não gera pendência e não trava a etapa. **Grupo de consolidação na aba Importação** — o grupo saiu do cadastro do invoice. Na aba Processos de importação, o botão "+ Criar grupo de consolidação" cria um grupo vazio (numerado em sequência); dentro do grupo, "Adicionar invoice ao grupo" lista os invoices que ainda não têm ETD planejado, não são de carga de histórico e não estão em outro grupo. No mesmo lugar dá para retirar um invoice do grupo e excluir um grupo que ficou vazio. Os grupos que já existiam continuam iguais.
v5.28: na tela **Descontos**, novo filtro **"Em inspeção"**: invoices que já chegaram na fábrica e ainda não têm a data de fim da inspeção, para acompanhar (do que chegou há mais tempo para o mais recente). Cada linha mostra a data de chegada, há quantos dias está na fábrica e quantos eventos de inspeção já foram importados (com a data do último laudo). Esses invoices também aparecem em "Em aberto" e "Todos". Fornecedores "Sem desconto" não entram, porque a inspeção deles é concluída sozinha na chegada.

v5.29: **Taxas extras do fornecedor (itens sem código)** — no cadastro do invoice, uma linha de item sem código passa a ser entendida como taxa extra do fornecedor (embalagem, seguro, manuseio…). Ela entra no valor total do invoice, mas fica fora do FOB do fator de importação e não consome saldo dos pedidos de compra. Para concluir o cadastro, a taxa precisa de descrição, quantidade e preço, e o invoice precisa de ao menos um item com código. A planilha de itens também aceita essas linhas. Na tela do invoice, a taxa aparece marcada como "taxa extra".

v5.30: **Chave da DUIMP aceita letras** — o campo "Chave da DUIMP" (etapa Desembaraço) passou a aceitar texto livre, como "26Amk021258070". Continua obrigatório.

v5.31: **Exigência da ANVISA com botões** — no Desembaraço (aba Importação e tela do invoice) há dois botões: "Exigência solicitada" e "Sem exigência". Os campos da exigência (descrição, situação, ação tomada e prazo de resposta) só aparecem com "Exigência solicitada", e a situação já vem como "Pendente". Ao salvar "Sem exigência", os dados da exigência são apagados, e o invoice não conta como exigência pendente nos relatórios. Os invoices que já tinham dados de exigência ficam marcados como "Exigência solicitada".
v5.32: **Regras de exclusão da inspeção** (Inspeções de recebimento → "Regras de exclusão", só a Engenharia de Processos): eventos da planilha do Agregador MEGA que não entram na base. Vêm preenchidas com critério (DESCR_CRITERIO) "N" e ação (ACAO) "IMPORT"; os inspetores (NOME_USUARIO_INSPECAO) a desconsiderar são digitados na tela, um por linha. A comparação ignora maiúsculas, acentos e espaços a mais. Na importação, esses eventos são descartados antes da prévia, que mostra quantos saíram e por qual regra. Na mesma tela, a lista dos eventos **já carregados** que batem com as regras (por invoice) e o botão **"Remover da base"**, com backup do banco antes; invoices com relatório já enviado ao fornecedor só entram marcando a opção.
v5.33: no Excel do relatório de inspeção enviado ao fornecedor (aba "Discount Policy"), os itens do invoice que não foram inspecionados (sem quantidade em A, B, C ou D) não aparecem mais; o total do desconto não muda.
v5.34: **gráficos do e-mail ao fornecedor legíveis com muitos itens** (ex.: invoice com 200 códigos). A qualidade por item virou uma tabela com as porcentagens de A, B, C e D em colunas e uma barra de largura fixa; com mais de 15 itens, aparecem os 15 com mais não conformidades (piores primeiro) e o restante numa linha "Other N items" (dizendo quantos são 100% A). O gráfico de defeitos / 1000 peças mostra os 15 itens mais altos. Com mais de 12 itens (ou mais de 10 tipos de defeito), a matriz defeito × item (que ficava enorme na largura) vira um ranking dos principais defeitos e uma tabela com os 15 itens com mais defeitos nas linhas e os 6 principais defeitos nas colunas (mais "Other defects" e o total de todos os itens). Um aviso no e-mail indica que todos os itens estão no Excel anexado. Com poucos itens, o e-mail mostra tudo, como antes. No teste com 200 itens, o e-mail passou de ~9.500 × 7.700 px para ~2.400 px de altura na largura normal da tela.

v5.35: novo relatório **Relatórios → Qualidade → Comparativo de fornecedores**, só para comparar a qualidade entre
fornecedores. Cartões com os fornecedores comparados, peças inspecionadas, % de A + B geral e o **melhor** e o **pior**
fornecedor; gráfico com o % de A/B/C/D de cada fornecedor, do melhor para o pior; e o **ranking** com posição, invoices,
itens, peças, % de A + B (com barra colorida: verde a partir de 95%, amarelo de 80 a 95%, vermelho abaixo de 80%), a
diferença para o geral (em pontos percentuais), a **tendência** (2ª metade do período × 1ª metade, ▲/▼) e os % de A, B, C
e D. Filtros: período (padrão: últimos 365 dias), família, item, fornecedores (escolha vários), **amostra mínima** (padrão
100 peças: quem inspecionou menos fica fora do ranking, marcado como "amostra pequena") e **só itens em comum** (compara
apenas os itens que 2 ou mais fornecedores tiveram, para uma comparação justa). Baixar PDF e Excel com os mesmos filtros.

v5.36: **Bloco de notas na aba Importação** — no topo da aba Processos de importação há um "Bloco de notas" livre, sem ligação com nenhum invoice, para lembretes e anotações. Cada usuário tem o seu (só quem escreveu vê). As notas são salvas sozinhas enquanto você escreve, e também pelo botão "Salvar notas".

v5.37: **Pendências do Financeiro só com pagamentos próximos** — na aba Pendências, o pagamento de um invoice só aparece quando já está vencido (em vermelho) ou vence em até 7 dias (em amarelo). Pagamentos com vencimento mais distante, ou que ainda dependem da data da HAWB, aparecem apenas no Fluxo de pagamentos. O resumo semanal do Financeiro por e-mail continua listando também os próximos vencimentos.

v5.38: **medições lidas da pasta da rede** nos Relatórios de qualidade. A pasta é organizada como **Fornecedor › Invoice › PDFs de medição (RCQ 43)**. Na aba Relatórios de qualidade, "Escolher a pasta e ler as medições…" lê de uma vez todos os PDFs da pasta escolhida (por exemplo, a pasta Teste inteira): o **invoice vem do nome da pasta** (o trecho do invoice no nome do arquivo não é usado) e o **item vem do código no começo do nome do arquivo** (ex.: so.710.02-100-148-26003.pdf → SO.710.02), conferido com o código escrito no PDF. Só os PDFs novos ou alterados são enviados; arquivo alterado substitui a medição anterior; o mesmo relatório (mesma sequência) não conta duas vezes; medição apagada no sistema não volta na leitura seguinte. Os arquivos com problema (pasta de fornecedor ou invoice não encontrada, código do nome diferente do PDF, item fora do invoice) aparecem listados com o motivo. Quando o sistema estiver num servidor que enxerga a rede, basta informar o caminho em Sistema → Relatórios de qualidade e usar "Ler a pasta da rede agora". Corrigido também o texto da coluna "Situação do invoice" nas telas de qualidade.

v5.39: **Filtros automáticos no Fluxo de pagamentos** — basta escolher uma opção em qualquer caixa de seleção (período, moeda, fornecedor, custo estimado, valores estimados) e a tela já se atualiza; não há mais o botão "Filtrar".

v5.40: **Custo estimado vencido no Fluxo de pagamentos** — os impostos de nacionalização estimados passam a aparecer como "Vencido" (linha em vermelho) quando a última data da janela de pagamento já passou e o desembaraço ainda não foi registrado.

v5.41: **Memória de cálculo do fator de importação** — no invoice, o bloco "Fator de importação" ganhou o link "Ver tudo o que entra na fórmula", que abre o cálculo passo a passo com todos os componentes, mesmo os ainda sem dado (mostrados como "—"): valor dos itens, deduções e taxas extras (FOB), cada pagamento com a sua cotação e a taxa da DUIMP (câmbio), o FOB em R$, todas as categorias de custo não recuperável, os impostos recuperáveis (que não entram) e a conta final do fator.

v5.42: **Pasta do invoice criada na rede na chegada** — quando a data real de chegada na fábrica é preenchida, o sistema cria a pasta *Fornecedor › Número do invoice* dentro da pasta configurada em **Sistema → Pastas dos invoices na rede** (a do fornecedor é reaproveitada se já existir, senão é criada; o nome do fornecedor é o cadastrado no sistema; caracteres que o Windows não aceita viram "-"). Se o servidor enxerga a rede, ele cria sozinho. No PythonAnywhere (que não enxerga a rede), aparece no topo das páginas, para a Importação e a Engenharia, o aviso "pasta(s) de invoice a criar na rede" com o botão **Criar agora**: no Chrome ou no Edge, na primeira vez escolha a pasta configurada e permita a gravação; depois basta clicar. Cada pasta criada fica registrada no histórico do invoice. Invoices da carga de histórico e os que já tinham chegado antes desta versão não geram pasta.

v5.43: **Pasta das fotos na rede e leitura das duas pastas nos Relatórios de qualidade** — além da pasta dos invoices (*Fornecedor › Invoice*, onde o CQR salva os relatórios de medição RCQ 43), o sistema cria uma segunda estrutura para as fotos dos defeitos: *Fornecedor › Invoice › Código do item*, com uma subpasta para cada código cadastrado no invoice. Ela é configurada em **Sistema → Pastas dos invoices na rede → Pasta das fotos dos defeitos** e criada no mesmo momento e pelo mesmo aviso "Criar agora" da pasta do invoice. Na aba Relatórios de qualidade, os botões **Ler as medições** e **Ler as fotos** leem as duas pastas: no Chrome ou no Edge a pasta é escolhida só na primeira vez e fica lembrada; nos outros navegadores, escolhe-se a pasta a cada leitura. Só os arquivos novos ou alterados são enviados, e as fotos são reduzidas antes do envio. As fotos podem ter qualquer nome; elas aparecem na tela do item em **"Fotos da pasta da rede ainda não usadas"**, e quem monta o relatório escolhe o defeito de cada foto e clica em "Usar no relatório" (dá para trocar o defeito ou "Tirar do relatório" depois). Foto da pasta sem defeito não vai ao fornecedor e não trava a aprovação. Foto alterada na pasta troca a imagem e mantém o defeito; foto apagada no sistema não volta. Só são carregadas fotos de invoices com relatórios de qualidade em andamento. A pasta das medições passa a ser a própria pasta dos invoices (o campo separado da v5.38 saiu do Sistema).

v5.44: ao **criar um usuário** (ou trocar a senha dele em Usuários), o administrador pode definir uma senha de qualquer tamanho; o mínimo de 8 caracteres saiu dessa tela. A senha inicial continua obrigatória ao criar o usuário.

v5.45: **Soma das quantidades no invoice** — na tabela de itens do invoice, a linha "Valor total do invoice" mostra também a soma das quantidades, na coluna Quantidade. As taxas extras (linhas sem código) não entram nessa soma.

v5.46: **Relatório de qualidade: % de peças fora por cota, medidas editáveis e fotos ligadas de uma vez** — o sistema passa a ler cada peça dos PDFs de medição (RCQ 43) e mostra, por cota, quantas das peças medidas ficaram fora da faixa especificada (ex.: cota E com 4 de 20 peças fora = 20%). A leitura é conferida com o resumo de máximo e mínimo do PDF; se não bater, a % fica "—". O PDF ao fornecedor ganhou a coluna "Parts out of spec". Na tela do item, a tabela "Vai ao fornecedor" ficou editável (especificado mín./máx., encontrado mín./máx., peças fora e peças medidas): mudar a faixa especificada refaz na hora a contagem de peças fora; o que for mudado à mão fica destacado e o botão "Voltar aos valores dos PDFs" desfaz os ajustes. As fotos da pasta da rede ainda não usadas agora têm um único botão, "Usar as fotos escolhidas no relatório", que salva o defeito de todas de uma vez. Os PDFs de medição já cadastrados são lidos de novo sozinhos; relatórios aprovados que têm medições ficam "Desatualizados" e precisam ser aprovados de novo, porque passam a mostrar a nova coluna.

v5.47: **Gráfico de colunas com a tendência de A no relatório de qualidade** — abaixo das barras do histórico do item com o fornecedor, o PDF mostra o mesmo histórico em colunas verticais (% de A, B, C e D por lote) com a % de A de cada lote ligada por uma linha azul (variabilidade) e a linha de tendência de A em azul tracejado. Embaixo aparecem o índice de melhora (pontos percentuais de A ganhos ou perdidos por lote, pela reta de tendência) e a variabilidade de A (desvio padrão entre os lotes). O histórico usa somente o invoice atual e os 5 anteriores; lotes mais antigos não entram. Com um único lote, o gráfico não aparece.

v5.48: **Recorrência de defeitos no relatório de qualidade** — no histórico do item (abaixo do gráfico de colunas), o PDF mostra a tabela "Defect recurrence": cada defeito encontrado no lote atual e a porcentagem de peças inspecionadas com esse defeito em cada lote, do 5º invoice anterior até o atual (que fica destacado na última coluna). "–" = defeito não encontrado no lote; as células ficam mais vermelhas quanto maior a porcentagem. Os defeitos ocultados de cada invoice não entram, e lotes mais antigos que os 5 anteriores nunca aparecem.

v5.49: **Aguardando retirada no aeroporto** — na aba Importação, um invoice desembaraçado que ainda não tem a data programada de chegada aparece com o status "Aguardando retirada no aeroporto" (com "sem previsão de entrega" ao lado). Com a data preenchida, volta a "Desembaraçado — em transporte para a Quinelato".

v5.50: **Medições peça a peça** — na tela do item do relatório de qualidade, a tabela de medições só deixa editar o especificado mínimo e máximo. Encontrado mín./máx., peças fora, peças medidas e % fora são calculados pelo sistema a partir da medida de cada peça nos relatórios de medição (RCQ) e aparecem só para consulta; ao mudar a faixa especificada, as peças fora e o % são recalculados na hora (na tela, no PDF e no envio). A leitura peça a peça ficou mais robusta (relatórios com várias páginas, colunas desalinhadas, dureza medida só em parte das peças) e, quando um PDF não pode ser lido peça a peça, a tela mostra o motivo. Os PDFs já enviados são relidos automaticamente.

v5.51: **Gráfico de colunas do histórico** — no PDF do relatório de qualidade, o gráfico de colunas por lote não mostra mais a linha azul com o % de A de cada lote; fica só a linha tracejada de tendência de A.

v5.52: **PDF ao fornecedor sem a quantidade medida** — na inspeção dimensional, a coluna "Parts out of spec" mostra só a porcentagem de peças fora (ex.: 7.7%), sem "(2/26)", e a nota não diz mais quantas peças foram medidas (a tela interna continua mostrando peças fora e medidas). No gráfico de colunas do histórico, abaixo de cada coluna aparece a quantidade total de peças do item no invoice (lotes que só existem na planilha do MEGA usam as peças inspecionadas).

v5.53: **Relatórios de qualidade só dos próximos invoices** — a aba Relatórios de qualidade (inclusive "Todos os invoices com inspeção"), as pendências de qualidade e a leitura das pastas da rede passam a considerar só os invoices cuja data real de chegada na fábrica for registrada a partir desta versão (por qualquer tela). Invoices que já tinham chegado, os de histórico e os cancelados ficam de fora.

v5.54: **Novo fluxo dos relatórios de qualidade** — 1) **Envio para aprovação**: o CQR liga as fotos aos defeitos, confere fotos e medições, revisa o relatório (inclusive os textos em inglês) e clica em "Enviar para aprovação" (na tela do item ou marcando vários itens na tela do invoice); 2) **Pendente de aprovação**: a Engenharia de Processos aprova ou devolve ao CQR com a justificativa, e o CQR corrige e envia de novo; 3) **Enviado**: os aprovados aguardam o envio ao fornecedor (o envio automático diário continua desativado; por enquanto, marque como enviado). Fora do fluxo, a coluna **Aguardando dados** diz o que falta em cada item: relatório de medição e/ou inspeção de recebimento (extrato do Agregador MEGA). Item que não terá medição pode ser marcado pelo CQR como "sem relatório de medição". A última coluna conta os itens que não geram relatório. Dados mudados depois da aprovação fazem o item voltar a "Pendente de aprovação".

v5.55: **Pastas da rede criadas automaticamente** — ao registrar a data real de chegada, as pastas Fornecedor › Invoice (medições) e Fornecedor › Invoice › Códigos (fotos) são criadas sozinhas: pelo servidor, quando ele enxerga a rede, ou pelo navegador de quem estiver usando o sistema (Chrome/Edge), sem aviso, quando a pasta da rede já foi autorizada nele. O aviso com o botão só aparece quando falta autorizar; basta autorizar uma vez escolhendo "Permitir em todas as visitas". Pastas que já existem (mesmo com maiúsculas/minúsculas ou espaços diferentes) são reaproveitadas, nunca duplicadas.

v5.56: **Um único responsável pela criação das pastas** — em Sistema › Pastas dos invoices na rede, escolha o usuário cujo navegador cria as pastas (nem todos têm acesso à pasta da rede). Só ele vê o aviso e só o navegador dele cria as pastas, automaticamente, assim que abre o sistema. Sem escolha, vale qualquer usuário da Engenharia de Processos; a Importação deixa de ver o aviso.

v5.57: **Trocar de conta** — no menu da conta (canto superior direito) aparece a lista das contas que já entraram neste navegador: um clique entra na outra conta sem digitar a senha de novo. **+ Adicionar outra conta** abre a tela de entrada mantendo as contas já salvas; o **×** ao lado de uma conta a esquece neste navegador. A tela de entrada também mostra as contas salvas. Por segurança: **Sair** tira a conta atual da lista (para entrar nela de novo, só com a senha); **Sair de todas as contas** esquece todas; a conta salva deixa de valer quando a senha é trocada (inclusive quando o administrador a redefine), quando o usuário é desativado ou depois de 30 dias sem entrar nela pela senha. Ficam salvas até 5 contas por navegador. Use só em computador de uso pessoal.

v5.58: novo perfil **Engenharia de Processos** no cadastro de usuários (Administração → Usuários). Ele faz tudo o que era do setor da Engenharia: inspeções e importação da planilha do MEGA, reclassificações, descontos e versões do relatório ao fornecedor, descontos avulsos, liberação/bloqueio do pagamento após a HAWB, cancelamento de invoices, pedidos de compra (ativar consumo, excluir), correções em lançamentos e aprovação dos relatórios de qualidade. Recebe as pendências e os e-mails do setor da Engenharia (junto com o Administrador) e vê "Minhas pendências" da Engenharia. Ficam **só com o Administrador**: Usuários, Sistema, E-mails automáticos, Carga de histórico, "Tratar como histórico" e excluir invoices. Os usuários atuais não mudam: para separar, crie a sua conta com o perfil Engenharia de Processos e deixe a conta de administrador só para a administração.

v5.59: ajustes de permissão e da aba Relatórios de qualidade. A **Engenharia de Processos** deixa de ver a aba **Lançamentos Financeiros** (nem no menu, nem pelo endereço, nem o atalho no invoice) e passa a **editar a aba Fornecedores**. As marcações de **envio do processo ao agente de carga e ao despachante** (na tela do invoice e na aba Importação), inclusive escrever o nome quando falta, agora são **só da Importação** (e do Administrador); a Engenharia continua vendo, sem poder alterar. Na aba **Relatórios de qualidade**, as colunas passam a ser, nesta ordem: **Aguardando dados**, **Enviar para aprovação**, **Pendente de aprovação**, **Enviado ao fornecedor** e **Sem relatório**.

v5.60: na aba **Relatórios**, cada setor vê só a sua área: **Importação** → Importação (Indicadores, Itens por situação, Importações por canal, Relatório mensal, Resumo semanal); **Engenharia de Processos** → Qualidade (Evolução, Comparativo e Matriz de fornecedores, Descontos, Reclassificações); **Financeiro** → Financeiro. **Consulta** e **Administrador** continuam vendo as três áreas. Quem tem uma área só não vê os botões das outras (o título mostra "Relatórios · Qualidade", por exemplo); abrir um relatório de outra área pelo endereço leva ao primeiro relatório do seu setor, e o download (Excel/PDF) de outra área é recusado.

v5.61: a **Engenharia de Processos** também pode **instalar as atualizações do sistema**: no menu lateral, em Administração, aparece **Atualizar sistema**, com o mesmo botão **"Verificar e instalar atualização"** da tela Sistema (backup automático do banco antes, e o sistema reinicia sozinho). O restante da tela Sistema continua só com o Administrador.

v5.62: **Pastas de novo depois de apagar a data de chegada** — antes, se a pasta já tinha sido criada uma vez, apagar a data real de chegada (e a pasta na rede) e preencher a data de novo não pedia a pasta outra vez. Agora, toda vez que a data é preenchida de novo, as pastas voltam a ser pedidas (as que ainda existirem são reaproveitadas, sem duplicar); apagar a data cancela o pedido da pasta ainda não criada. Na atualização, os invoices com chegada registrada a partir da v5.53 pedem as pastas de novo uma vez.

v5.63: **Autorização das duas pastas da rede** — o navegador só aceita um pedido de autorização por clique, então o segundo pedido (pasta das fotos) dava o erro "User activation is required to request permissions". Agora cada clique autoriza uma pasta: o primeiro autoriza a dos invoices e já cria as pastas dela; o botão passa a "Autorizar a pasta das fotos" para o segundo clique. Pasta já autorizada não é perguntada de novo, e o que já está autorizado é criado automaticamente mesmo que a outra pasta ainda falte.

v5.64: **Prazo da inspeção nos Relatórios de qualidade** — na lista de invoices da aba, a coluna "Situação do invoice" deu lugar ao **Prazo da inspeção**: data real de chegada na fábrica + 60 dias, com "faltam N dia(s)" (em destaque nos últimos 7 dias), "vence hoje" ou "vencido há N dia(s)" em vermelho. Quando todos os itens já foram enviados ao fornecedor ou não geram relatório, aparece "concluída". A coluna pode ser ordenada pelo prazo.

v5.65: **Lista dos Relatórios de qualidade sem rolagem lateral e flag de finalizado** — os títulos das colunas quebram em duas linhas e ficaram mais curtos ("Enviar p/ aprovação", "Enviado"), então a lista cabe na tela sem barra de rolagem para os lados. Nova coluna **Finalizado**: a Engenharia de Processos marca (ou desmarca) que a inspeção e os relatórios do invoice foram finalizados; o prazo passa a mostrar "finalizada", a marcação fica no histórico do invoice e a coluna tem filtro Sim/Não.

v5.66: **Abas escondidas para o Financeiro** — o perfil Financeiro não vê mais no menu, nem consegue abrir pelo endereço, as abas Processos de importação, Pedidos de compra, Fornecedores, Descontos e inspeções e Relatórios de qualidade. O invoice continua abrindo normalmente pelo Painel, pelas Pendências e pelo Fluxo de pagamentos; dentro dele, os links para pedidos, desconto avulso e eventos de inspeção aparecem só como texto para o Financeiro. O aviso de pedidos de compra atrasados também sai do Painel do Financeiro.

v5.67: **Aguardando emissão da NF** — na aba Importação, um invoice com a data de desembaraço preenchida e ainda sem o número da NF aparece como "Desembaraçado — aguardando emissão da NF". Com a NF informada, segue para "Aguardando retirada no aeroporto" (sem data programada de chegada) ou "Desembaraçado — em transporte para a Quinelato".

v5.68: **Fixar o menu lateral** — à esquerda do logo, no alto do menu, há um ícone de alfinete. Clicando nele, o menu fica sempre aberto e o conteúdo da tela passa a começar ao lado dele (o menu para de recolher sozinho). Clicando de novo, o menu volta a abrir só com o mouse perto da borda esquerda. A escolha fica guardada na conta de cada usuário: vale em qualquer computador em que a pessoa entrar e não muda nada para os outros usuários. No celular, o menu continua abrindo pelo botão ☰.

v5.69: o alfinete de **fixar o menu lateral** passou para a direita do logo, junto da borda do menu.

v5.70: **Itens do invoice nos Relatórios de qualidade** — a coluna "% C+D" saiu e o cabeçalho da tabela (com os filtros) fica fixo no topo ao rolar a página. Nova coluna **Inspecionar**, marcada por padrão: desmarcar um item (CQR ou Engenharia de Processos) indica que ele não será inspecionado — vai para "Sem relatório (sem inspeção)", não gera relatório nem pendência e conta na coluna Sem relatório da lista; marcar de novo volta ao fluxo (fica no histórico do invoice). Na tela do item, a **faixa especificada** (mínimo e máximo) passa a ser editada só pela Engenharia de Processos; o CQR só vê.

v5.71: **Problemas encontrados por conjunto de defeitos no relatório de qualidade** — na seção 1 (Inspection result) do PDF, a tabela das categorias ganhou a coluna "Problems found": em cada categoria (B, C, D), uma linha por conjunto de defeitos encontrados juntos na mesma peça, com a quantidade de peças (ex.: "180 pcs Finish / Tip rounding / Regulation"), da maior para a menor, com os defeitos na ordem escrita no MEGA e em inglês do glossário. Os relatórios já aprovados voltam a "Pendente de aprovação", porque o conteúdo do PDF mudou.

v5.72: **Flag Inspecionar sem recarregar a página** — na tela dos itens do invoice (Relatórios de qualidade), marcar ou desmarcar Inspecionar grava na hora e atualiza só a linha do item (Sim/Não e a situação), sem recarregar a página nem voltar ao topo.

v5.73: **Causa raiz a partir de 40% de C + D** — o relatório de qualidade do item passa a pedir ao fornecedor a causa raiz e uma solução quando as peças C + D somam **40% ou mais** das inspecionadas (antes: acima de 20%). Relatórios aprovados de itens entre 20% e 40% voltam a "Pendente de aprovação", porque o PDF muda.

v5.74: **Flag Inspecionar sem confirmação** — marcar ou desmarcar Inspecionar na tela dos itens do invoice grava direto, sem a janela de confirmação.

v5.75: **Tabela dos itens do invoice cabe na tela** — na tela do invoice dos Relatórios de qualidade, os botões Abrir/PDF voltam a ficar dentro da linha (estavam fora do fundo da tabela), os títulos quebram em duas linhas, os filtros ocupam só a largura da coluna e o "Falta:" ficou mais curto ("medição", "inspeção de receb."; o texto completo aparece ao passar o mouse). A tabela cabe sem barra de rolagem lateral a partir de 1024 px de largura.

v5.76: **Resumo da leitura das pastas fechado** — ao ler as medições ou as fotos da pasta da rede (Relatórios de qualidade), o resumo "Ver arquivo por arquivo" fica sempre fechado, com sucesso ou com erro; clique nele para abrir. A linha com os totais (lidos, já lidos, com problema) continua aparecendo.

v5.77: **Status automático na lista dos Relatórios de qualidade** — a coluna Finalizado (marcada à mão) virou a coluna **Status**, calculada pelo sistema: **Finalizado** quando todos os relatórios do invoice foram aprovados ou enviados (os itens sem relatório não contam) e **Em andamento** nos demais casos. Ao abrir a aba, a lista já vem filtrada em "Em andamento"; escolha "Todos" ou "Finalizado" no filtro da coluna para ver os outros. Nas tabelas com filtros, um filtro padrão pode ser definido (`data-padrao`).

v5.78: **Invoice fica na aba Importação até a NF liberada e a chegada** — o invoice só sai da aba Processos de importação quando a "NF Liberada" está marcada **e** a "Data real de chegada na fábrica" está preenchida. Antes, bastava uma das duas.

v5.79: **Aguardando liberação da NF** — na aba Importação, um invoice com a data real de chegada na fábrica preenchida e sem a "NF Liberada" marcada aparece com o status "Aguardando liberação da NF".

v5.80: **Pastas da rede criadas no desembaraço** — a criação automática das pastas do invoice (Fornecedor › Invoice, e a das fotos) agora acontece quando a **data de desembaraço** é preenchida, e não mais quando a data real de chegada na fábrica é cadastrada. Se a data de desembaraço for apagada e preenchida de novo, as pastas são pedidas outra vez (as que já existirem são reaproveitadas, nunca duplicadas). Os invoices que já estão desembaraçados e ainda não chegaram passam a pedir a pasta na atualização.

v5.81: **Sistema mais rápido** — as páginas agora são enviadas comprimidas, de 30 a 40 vezes menores (o Painel com 300 invoices passou de 467 KB para 13 KB, e a aba Importação de 3 MB para 63 KB). O navegador guarda o estilo, os scripts e as imagens até a próxima versão, sem baixá-los a cada clique. Ao salvar, o cálculo das notificações por e-mail só roda quando algo foi realmente gravado; fixar o menu, trocar de conta e as ações que não gravam nada (como um formulário recusado) não o disparam mais. Quando roda, é depois de a resposta já ter saído. Os e-mails continuam sendo gerados do mesmo jeito. Opcional no PythonAnywhere: na aba Web, em "Static files", aponte a URL `/static/` para a pasta `static` do projeto; assim esses arquivos saem direto do servidor web, sem ocupar o sistema.

v5.82: **Telas com a lista de invoices mais rápidas** — o Painel, as Pendências, a aba Importação, os Relatórios e os Lançamentos financeiros leem os dados de todos os invoices de uma vez, em vez de consultar o banco invoice por invoice (cerca de 15 consultas por tela no lugar de mais de 3 mil com 300 invoices). No teste essas telas ficaram de 20% a 40% mais rápidas, e o mesmo vale para o cálculo das notificações depois de cada gravação. Nada muda no que aparece: o conteúdo das telas foi comparado e saiu idêntico ao da versão anterior.

v5.83: **Aba Importação mais leve** — o formulário das etapas de cada invoice só é carregado quando você abre o invoice (clicando na linha). Antes a página trazia o formulário de todos os invoices, mesmo fechados. No teste com 300 invoices, a página caiu de 3 MB para 1 MB e passou a abrir quase duas vezes mais rápido. Ao abrir um invoice aparece "Carregando…" por um instante. Depois de salvar, o invoice volta aberto com o formulário já pronto. "Expandir todos" busca os formulários em lotes de 20. Nada mudou nos campos, nas regras ou em quem pode editar.

v5.84: **Ajuste fino do valor do invoice** — uma linha de item sem código pode ter preço negativo (ex.: "ROUNDING" com −0,02) para acertar o total com o invoice do fornecedor. Como as demais linhas sem código, o ajuste entra só no valor total: fica fora da inspeção, do fator de importação, do saldo dos pedidos e da soma das quantidades. Itens com código continuam sem aceitar preço negativo.

v5.85: **Desligar o fator de importação temporariamente** — em Sistema → "Fator de importação", o administrador pode desativar o fator. Desativado: ao anexar a DUIMP, o arquivo é só guardado (sem leitura do PDF nem tela de conferência), o link "Dados da DUIMP / fator" some, a seção do fator no invoice mostra só o aviso e a coluna Fator sai do Painel. Os dados da DUIMP e os lançamentos já salvos ficam guardados e voltam a contar ao ativar de novo.

v5.86: **Leitura automática das medições e fotos** — o sistema passa a conferir sozinho as pastas da rede dos relatórios de medição (RCQ 43) e das fotos dos defeitos, sem precisar clicar em "Ler": logo ao abrir a aba Relatórios de qualidade e, com qualquer tela do sistema aberta, a cada 5 minutos (intervalo ajustável em Sistema, onde também dá para desligar). Funciona no Chrome/Edge de quem usa os Relatórios de qualidade e já autorizou as pastas com "Permitir em todas as visitas". Só são percorridas as pastas dos invoices com relatórios de qualidade em andamento e só os arquivos novos ou alterados são enviados; um arquivo mexido há menos de 1 minuto (ainda sendo copiado) fica para a rodada seguinte, e um arquivo com problema só é lido de novo quando mudar. Fora da aba, aparece um aviso discreto quando algo novo é lido. O botão "Ler" continua funcionando como antes.
v5.87: **Defeitos internos** (Inspeções de recebimento → "Regras de exclusão"): defeitos registrados no MEGA só para a equipe interna, como "ACABAMENTO (FÁBRICA)", que o sistema não considera. Na importação, o termo sai da falha do evento, então não aparece no desconto, nos relatórios, no e-mail ao fornecedor nem nas telas; a peça que só tinha defeitos internos passa a A (a mesma regra dos defeitos ocultados nos relatórios de qualidade). A comparação é pelo termo inteiro ("ACABAMENTO (FÁBRICA)" não retira "ACABAMENTO") e ignora maiúsculas e acentos. A prévia da importação diz quantos eventos tiveram o defeito retirado. Na mesma tela, "Retirar da base" aplica a regra aos eventos já importados, com backup antes; invoices com relatório já enviado só entram marcando a opção, e categorias reclassificadas à mão são mantidas.

v5.88: **Dados diários do Agregador MEGA lidos da pasta** — as planilhas salvas todo dia na pasta de dados da Inspeção de Recebimento (OneDrive) passam a ser importadas sozinhas, sem precisar escolher o arquivo. Na tela Inspeções de recebimento, clique uma vez em "Ler a pasta agora", escolha a pasta e, no Chrome/Edge, "Permitir em todas as visitas"; a partir daí o navegador confere a pasta ao abrir essa tela e, com qualquer tela do sistema aberta, a cada 15 minutos (ajustável ou desligável em Sistema). Os arquivos são importados do mais antigo para o mais novo, sem prévia (todos os invoices novos ou com mudança; os com relatório já enviado não mudam). Cada arquivo entra uma única vez: o sistema guarda a "impressão digital" do conteúdo, então o mesmo arquivo não é importado de novo nem com outro nome, nem se já tiver sido importado à mão (a importação manual também avisa). A tela mostra os arquivos lidos, com o resultado de cada um.

v5.89: **Item 100% A também tem relatório de qualidade** — nos Relatórios de qualidade, um item inspecionado sem nenhuma peça B, C ou D (e sem medição fora) deixa de ficar como "Sem relatório": ele segue o mesmo fluxo dos demais (Em preparação → aprovação → envio) e gera pendência. O PDF sai com o subtítulo "no nonconformities found". "Sem relatório" agora é só para itens desmarcados para inspeção ou de fornecedor sem desconto.

v5.90: **Relatório de qualidade só com o item inspecionado por completo** — como o MEGA pode dividir o lote de um item em vários blocos, o relatório de qualidade de um item só é liberado quando a quantidade inspecionada alcança a quantidade do item no invoice. Até lá o item fica em "Aguardando dados" com "Falta: inspeção incompleta (50 de 100)", e na lista dos invoices aparece "N com inspeção incompleta". Quando os blocos restantes são importados do MEGA, o item segue sozinho para "Em preparação". Itens que não estão cadastrados no invoice (sem quantidade para comparar) não são travados.

v5.91: **Quantidade do invoice na tabela de itens** — na tela de relatórios de qualidade do invoice, a nova coluna "Qtd. no invoice" (à esquerda de "Inspecionadas") mostra a quantidade de cada item no invoice para comparar com o que já foi inspecionado. Quando a inspeção ainda está incompleta, o número de inspecionadas fica em laranja (passe o mouse para ver quantas peças faltam).

v5.92: **Uma linha por cota nos defeitos da qualidade** — nos relatórios de qualidade, uma falha do MEGA com várias cotas (ex.: "CORRIGIR COTA C, D, F") passa a virar um defeito para cada cota ("CORRIGIR COTA C", "CORRIGIR COTA D", "CORRIGIR COTA F"): na escolha do defeito de cada foto, na tabela de não conformidades e no PDF. Assim a foto da cota C vai para a linha da cota C. A tradução para o inglês vem da que já existe nos Termos de tradução ("Correct dimension C, D, F" → "Correct dimension C"), sem precisar cadastrar nada. O relatório de desconto continua igual.

v5.93: **Perfil Agente de carga (parceiro externo)** — novo perfil de usuário para o agente de carga. Ao criar o usuário em Usuários, escolha o perfil "Agente de carga" e informe o nome do agente como a Importação escreve no campo "Agente de carga" do invoice (ex.: FOX). O agente entra direto na tela "Meus processos" e não acessa mais nada da plataforma. Ele vê só os processos em andamento em que a Importação informou o nome dele como agente de carga, com número do invoice, fornecedor, grupo de consolidação e situação (sem valores, itens, despachante, desembaraço ou transporte terrestre). Ele preenche o aeroporto de chegada e as datas de Coleta e Embarque, com as mesmas regras da aba Importação. Toda alteração fica no histórico do processo, visível para o agente e para a equipe interna. Em todo o sistema, o histórico das etapas passou a mostrar a data anterior e a nova (ex.: "Data real de coleta: 10/11/2026 → 12/11/2026").

v5.94: **Agente de carga: concluídos, grupos de consolidação e observações** — na tela do agente, o processo passa para "Concluído" quando ele preenche o ETA real (data real de chegada). O botão "Ver concluídos" mostra esses processos, que ainda podem ser corrigidos. O agente também cria grupos de consolidação, adiciona e retira os seus processos, exclui um grupo vazio criado por ele e preenche as datas de Coleta e Embarque para o grupo todo. Cada processo ganhou o campo "Observações" do agente: a equipe interna vê o texto na tela do invoice e na aba Importação, e toda alteração entra no histórico.

v5.95: **Agente de carga vê o documento do invoice** — ao abrir um processo na tela do agente, aparece o link "Documento do invoice" (o arquivo anexado no cadastro), que abre a visualização com a opção de baixar. O agente abre só o documento do invoice dos seus próprios processos. Os outros anexos (DUIMP, pagamentos etc.) continuam bloqueados para ele.

v5.96: **Master/House Number do agente e sino de alterações dos agentes** — na tela do agente de carga, abaixo do aeroporto, há dois campos de texto livre: "Master Number" e "House Number". A equipe interna vê os números na tela do invoice e na aba Importação. Para as contas de Importação (e o Administrador) há um sino à esquerda do nome do usuário logado. Ele lista tudo o que uma conta de agente adicionou ou alterou, no formato "valor anterior → valor novo", com o processo, o agente e a hora. O número em vermelho mostra quantas alterações ainda não foram vistas e some quando o sino é aberto. Clicar numa alteração abre o processo na aba Importação.

v5.97: **Agente da conta externa escolhido numa lista** — no cadastro de usuário com perfil "Agente de carga", o campo "Nome do agente de carga" virou uma caixa de seleção. Ela lista os agentes já informados no campo "Agente de carga" dos invoices, com quantos invoices cada um tem, e evita erro de digitação.

v5.98: **Correção de invoice já pago** — corrigir os itens para o total bater com o valor pago não é mais bloqueado por engano. (1) O total da tela de edição agora é calculado como o sistema grava: antes ela arredondava cada linha e podia mostrar centavos a mais ou a menos. (2) Se o invoice tem valor segurado e o novo total cobre o que já foi pago, o segurado diminui até o que sobra, com aviso e registro no histórico; o desconto por qualidade continua inteiro para dedução. (3) Quando o novo total fica mesmo abaixo do pago, a mensagem mostra a conta e a diferença. (4) O preço unitário mantém até 6 casas decimais na edição, na carga por planilha e na tela do invoice: antes a edição mostrava 2 casas e salvar arredondava o preço.

v5.99: **Leitura da pasta do MEGA mais segura** — a leitura automática nunca apaga eventos: se um arquivo da pasta (por exemplo, mais antigo que o último importado) fosse retirar da base eventos que não estão nele, ele não é importado e aparece como "Conferir" na lista de arquivos lidos, com o motivo; para valer, use "Importar (com prévia)". E quando o navegador perde a autorização da pasta, aparece um aviso em qualquer tela com o botão "Autorizar e ler agora" (antes a leitura parava sem avisar).

v6.00: **Arquivos do MEGA só acrescentam** — como o arquivo diário traz só as novidades, a importação (pela pasta e à mão) passa a acrescentar apenas os eventos que ainda não estão na base: nada é apagado, a ordem dos arquivos não importa e o que já existe não entra de novo. Na prévia da importação manual há a opção "Substituir o período", só para extrações completas, mostrando quantos eventos sairiam. Na primeira leitura depois da atualização, os arquivos da pasta são relidos para devolver o que alguma importação anterior tenha retirado.

v6.01: **Quadro das pastas só para a Engenharia** — na aba Relatórios de Qualidade, o quadro "Medições e fotos da pasta da rede" (botões de leitura, escolha de pasta e arquivos com problema) não aparece mais para o perfil CQR. O envio de fotos e a escolha dos defeitos na tela do item continuam iguais.

v6.02: **Erros dos processos automáticos no sino** — quando algo automático falha, o aviso aparece no sino, no alto da tela, para a conta ADM e a do Matheus Alvim (dá para mudar as contas em Sistema → "Erros dos fluxos automáticos"). São avisadas falhas em: e-mails automáticos e resumos do Financeiro (inclusive fluxo ligado sem destinatário e agendador diário parado), leitura da pasta do MEGA, leitura das medições e fotos, criação das pastas na rede, leitura da DUIMP, backup do banco e atualização. O mesmo problema repetido não gera outro aviso (só mostra quantas vezes repetiu), e o aviso é fechado sozinho quando o processo volta a funcionar; também há o botão "Marcar como resolvido". As alterações dos agentes de carga continuam no sino como antes.

v6.03: **Sino dos agentes só para a Importação** — o sino com as alterações feitas pelos agentes de carga aparece apenas nas contas de Importação; a conta de Administrador não recebe mais essas notificações.

v6.04: **Leitura automática de medições e fotos corrigida** — trocar de tela durante a leitura a cancelava e ela só recomeçava no intervalo seguinte; agora recomeça na tela seguinte (vale também para a pasta do MEGA). A leitura ficou mais rápida: só abre as pastas dos fornecedores com invoice em andamento, várias ao mesmo tempo. Quando o navegador perde a autorização das pastas, a Engenharia vê um aviso em qualquer tela, com o botão para autorizar. O quadro das pastas mostra o andamento da leitura e avisa quando não há arquivos nas pastas dos invoices em andamento.

v6.05: **A Importação pode apagar um invoice** — nas contas de Importação há o botão "Apagar invoice" no topo da tela do invoice e, na aba Importação, ao abrir o processo. Para confirmar é preciso digitar o número do invoice; um backup do banco é feito antes. A Importação não apaga invoices com pagamento, desconto por qualidade, dedução, inspeção ou lançamento já feito no MEGA: nesses casos, só o Administrador. Também foi corrigida a exclusão de invoices alterados por agentes de carga, que dava erro.

v6.06: **Apagar eventos da base de inspeção** — na Base de dados de inspeção, a Engenharia de Processos e o Administrador marcam os eventos (ou todos os do filtro), informam o motivo e clicam em "Apagar eventos". Os eventos saem de todos os cálculos e não voltam nas próximas importações do MEGA, nem pela pasta nem à mão. O botão "Eventos apagados" mostra o que foi apagado, por quem, quando e por quê, e permite restaurar. Invoices com relatório já enviado ao fornecedor ficam protegidos: só entram marcando a opção ao lado do botão, e o desconto já enviado não muda. A exclusão e a restauração ficam no histórico do invoice.

v6.07: **Falha corrigida vale no relatório de qualidade** — quando a Engenharia corrige a falha encontrada na base de inspeção (por exemplo, a cota cadastrada errada no MEGA), o relatório de qualidade, a lista de defeitos das fotos e o histórico do item passam a usar a falha corrigida. A categoria continua sendo a original do MEGA: reclassificar para o desconto não muda as porcentagens de A, B, C e D. A tradução de uma cota também serve para as outras quando a letra vem no meio do texto ("COTA F REFUGADA" → "COTA G REFUGADA").

v6.08: **Ocultar a tabela de medições do fornecedor** — na tela do item, no quadro Aprovação, a Engenharia pode ocultar (ou voltar a mostrar) a tabela de medições no PDF. Os dados continuam no sistema. Num relatório já aprovado, a mudança pede nova aprovação; num já enviado, é preciso desfazer o envio antes. Se houver cota fora do especificado, a tela avisa.

v6.09: **Relatório de qualidade segue a categoria reclassificada** — reclassificar a categoria (A, B, C, D) na base de inspeção passa a valer também no relatório de qualidade, no histórico do item e nas fotos, como já acontecia com a falha desde a v6.07. Relatórios já aprovados cujo conteúdo mudar voltam para aprovação. O que for ocultado no relatório de qualidade continua sem mudar o desconto.

**Aba Relatórios (v4.66):** relatórios da importação, todos calculados a partir das datas dos processos (nada digitado à mão),
com as mesmas regras de status da aba Importação e recalculados a cada abertura/download (tela, Excel e PDF nunca se contradizem;
"—" = sem dados suficientes; invoices da carga de histórico ficam de fora). Regras em `relatorios_imp.py`, arquivos em `exportar_imp.py`
(Excel com openpyxl, PDF com reportlab; gráficos da tela com Chart.js 4.4.1 servido pelo próprio sistema em `static/vendor`).
- **Indicadores**: 10 cartões, gráficos de visão geral e por fornecedor / agente de carga / despachante (barras com o valor e "Nome (n)").
- **Itens por situação**: item a item dos processos não entregues; Excel com as abas "Visao Geral Processos" e "Visao Item a Item"; CSV; PDF.
- **Importações por canal**: processos parametrizados no período no canal escolhido (cabeçalho amarelo), Excel e PDF.
- **Relatório mensal**: linha do tempo, chegadas, entregas, parametrizações por canal, pontualidade, peças, processos em aberto
  "como estavam na data final" e pendências herdadas; Excel com várias abas e PDF em paisagem.
- **Resumo semanal**: escolha dos processos e texto-resumo de cada um; PDF e Excel.
- **Descontos** (v4.73): período (padrão desde a v4.80: o último mês fechado que teve inspeção concluída) e fornecedor; 5 cartões (invoices inspecionados, total de descontos,
  % sobre o valor inspecionado, % de peças C+D, saldo a deduzir), descontos por mês, % de desconto por fornecedor, qualidade
  A/B/C/D por fornecedor (piores primeiro) e a lista do que está em aberto (aguardando envio/aprovação ou com saldo); PDF e Excel.
- **Reclassificações** (v4.87): reclassificações feitas no período e o **desconto reduzido** por elas. Por invoice, o valor é
  exato (desconto calculado com as categorias originais do MEGA − desconto atual); por reclassificação, estimado com o preço FOB e
  os % de C e D do item. Cartões, desconto reduzido por mês e por fornecedor, peças por motivo, tabela por invoice e a lista
  detalhada (categoria e falha antes/depois, motivo, quem fez); PDF e Excel.
- **Alertas** no Painel: ETA vencida, prazo de resposta da exigência vencido, parado em canal amarelo/vermelho há 5+ dias, entrega
  prevista vencida, HAWB não preenchida, sem atualização há 7+ dias.
No Desembaraço há também **Ação tomada na exigência** e **Prazo de resposta da exigência** (opcionais).
A aba **Lançamentos Financeiros** não mostra mais os processos concluídos (a não ser que ainda tenham custo a lançar no MEGA);
eles ficam no filtro "Processos concluídos".

**Aba Importação (v4.33):** lista os invoices em andamento nas etapas 1 a 5 (cadastro até o Transporte Terrestre), com
contagem por etapa (clique para filtrar), busca, a **última informação adicionada** no cronograma do fluxo e as datas principais (HAWB, ETA, chegada). Ao abrir
um invoice, todas as informações das etapas 2 a 5 aparecem lado a lado para editar e salvar de uma vez (mesmas regras da tela
do invoice). Cadastros incompletos levam a "Completar cadastro". Todos veem; só a Importação edita.
Invoices com a **NF Liberada** marcada ou com a **data real de chegada na fábrica** preenchida saem da aba.
Cada linha mostra só o invoice, o fornecedor e o **status** do processo (v4.65), na ordem: Entregue na Quinelato · Desembaraçado — em
transporte para a Quinelato · canal amarelo/vermelho: Em análise pelo fiscal / Exigência finalizada / Exigência cumprida / Retido —
exigência pendente (campo **Situação da exigência** no Desembaraço) · Liberado — canal verde · Em canal — aguardando parametrização ·
DUIMP emitida · Chegou no Brasil · Em trânsito · Coletado — aguardando embarque · Aguardando coleta (com o detalhe de datas e as cores).
Invoices com o mesmo **grupo de consolidação** (carga consolidada) aparecem juntos, um embaixo do outro, num quadro
"Grupo de consolidação N"; a busca também aceita o número do grupo.
Em cada grupo, **Preencher Coleta e Embarque para todo o grupo** grava de uma vez as datas da Coleta (HAWB, coleta real) e do
Embarque (ETD/ETA planejados e reais) em todos os invoices do grupo em andamento. Só os campos preenchidos são aplicados
(vazios não apagam nada); o banco de débito continua por invoice (Financeiro); invoices com cadastro incompleto não recebem.

**Grupo de consolidação no cadastro (v4.34):** ao clicar no campo aparece a lista dos grupos já usados, do maior para o menor,
com a quantidade de invoices e os fornecedores de cada um. Clique para escolher ou digite um novo.

**Painel e Pendências (v4.39):** o **Painel** mostra o desenvolvimento do fluxo completo de cada invoice: uma coluna por etapa
(Cadastro, Coleta, Embarque, Desembaraço, Transporte Terrestre, Inspeção, Pagamento, Dedução/liberação, Concluído) com ✓ e a
data quando concluída, ● na etapa atual, ○ a fazer e – quando não se aplica (sem desconto). A aba **Pendências** reúne as
pendências de todos os setores (as do seu setor no topo), com a contagem por setor e de vencidas.

**DUIMP obrigatória (v4.43):** a etapa Desembaraço só é concluída com o **arquivo da DUIMP anexado** (além das datas, canal e
número da NF). Invoices que já tinham data de desembaraço antes desta versão ficam dispensados.

**Cotação no pagamento (v4.43):** em invoices em moeda estrangeira (USD, EUR, CHF), o registro de pagamento pede a **cotação da
moeda no momento do pagamento** (R$ por 1 unidade). Desde a v4.48 não é obrigatória ao registrar: sem ela, fica a
pendência do Financeiro "Informar a cotação do pagamento" até ser informada em Corrigir. A tabela de pagamentos mostra a cotação e o valor em reais, e a
cotação pode ser corrigida em "Corrigir". Invoices em reais não têm o campo.

**Filtros no painel:** as tabelas de Pendências e de Invoices têm filtro em cada coluna (lista ou texto) e ordenação ao clicar no título da coluna.

**Salvar sempre funciona**: no cadastro basta fornecedor e nº do invoice; nas etapas logísticas, qualquer informação pode ser salva a qualquer momento, **desde que o cadastro esteja completo** (a etapa 2, Coleta, só começa com todas as informações obrigatórias do cadastro). A etapa só é concluída (e o processo só avança) quando todas as informações obrigatórias (*) estão preenchidas. O painel mostra as **pendências de todos os setores** (as do setor de quem está logado no topo, as dos outros setores abaixo; cada setor só preenche a sua parte) com o que falta em cada etapa e também as informações não obrigatórias ainda vazias (exceto Exigências da ANVISA e Grupo de consolidação), até serem preenchidas.

O invoice fica **Concluído** quando está pago, o desconto (se houver) foi deduzido e liberado, e todos os pagamentos têm Swift.

### Itens e carga por planilha
- **Valor total do invoice** = soma de quantidade × preço original de cada item. **Valor final** = valor total − deduções de descontos aplicadas no invoice.
- Com desconto deduzido no invoice, aparecem duas colunas calculadas (somente exibição): **Preço com desconto** = preço original × (total com desconto ÷ total original) e **Total com desconto** por item, cuja soma é exatamente o total original − descontos aplicados.
- Para invoices extensos, use **Carregar itens de uma planilha Excel** na criação (ou correção) do invoice: colunas **Código, Descrição, Quantidade, Preço Original** (o botão **Baixar modelo** traz a planilha pronta). Aceita .xlsx e .csv, até 2.000 itens; linhas inválidas são apontadas pelo número.
- Código, quantidade e preço são obrigatórios em cada item.
- **Exportar itens para Excel**: na tela do invoice (itens salvos) ou no cadastro/correção (o que está na tela, antes de salvar), com Código, Descrição, Quantidade, Preço Original, Total e, havendo desconto, Preço com Desconto, Total com Desconto e os totais.

### Regras de pagamento
- **Condição de pagamento em parcelas** que somam 100% (ex.: 25% antecipado + 75% 60 dias após a HAWB).
- **Vencimento de cada parcela**: antecipada = data de **conclusão do cadastro (etapa 1)** + 5 dias úteis (antes disso, sem vencimento); a prazo = data da HAWB (registrada na Coleta) + dias. **Antes da HAWB, a parcela a prazo fica sem vencimento** (não há estimativa).
- Pagamentos são distribuídos nas parcelas por ordem de vencimento; o valor segurado sai das parcelas que vencem por último.
- **Valor segurado**: com desconto, o invoice é pago menos o valor do desconto. Só é possível segurar o que ainda não foi pago: se o invoice já foi pago (ex.: antecipado), o desconto é apenas deduzido no próximo invoice.
- **Liberação do segurado**: conforme os invoices com a dedução chegam à fábrica. Se o desconto for revalidado para baixo (ou zerado), a diferença fica disponível na hora. Cada parcela liberada vence na **data real de chegada na fábrica do invoice deduzido + 5 dias úteis**; enquanto esse invoice não chega, não há vencimento ("aguardando a chegada na Quinelato"). A diferença de uma revalidação para baixo vence na data da revalidação + 5 dias úteis.
- **Swift**: pode ser anexado depois (fica pendente), mas o processo só termina com todos os Swifts.

### Fluxo de pagamentos (Financeiro)
Menu **Fluxo de pagamentos**: previsão por mês e por moeda de
- invoices a pagar (confirmados, estimados e vencidos);
- liberações do valor segurado (disponíveis e previstas pela chegada dos invoices com dedução);
- custo estimado de importação (40% do invoice), visível a partir do embarque.

Filtros por período, moeda e fornecedor e **exportação para Excel (CSV)**.

### Excluir um invoice (Administrador)
Na tela do invoice → **Ações do administrador → Excluir este invoice definitivamente**, digitando o número do invoice para
confirmar. Apaga o invoice e tudo o que depende dele (itens, condição, desconto, pagamentos e Swifts, lançamentos e arquivos,
DUIMP, histórico e e-mails). Deduções ligadas a outros invoices também são removidas (o sistema avisa antes e registra no
histórico dos outros invoices). Backup do banco antes da exclusão.

### Apagar todos os invoices (Sistema)
Para recomeçar com dados reais, o Administrador pode, em **Sistema → Apagar todos os invoices** (digitando APAGAR),
remover todos os invoices e o que depende deles (itens, condições, descontos, deduções, pagamentos e Swifts,
lançamentos financeiros e arquivos, histórico e e-mails sobre eles). Usuários, configurações, conta de envio,
destinatários e agendador são mantidos; fornecedores também, a não ser que se marque a opção. Backup do banco antes.

### Liberação do pagamento após a HAWB (Engenharia de Processos)
As parcelas "X dias após a HAWB" ficam **bloqueadas** para o Financeiro, mesmo vencidas, até a Engenharia de Processos
(Administrador) clicar em **Liberar pagamento ao Financeiro** na seção Pagamentos do invoice (com observação opcional).
Enquanto bloqueadas: a pendência é da Engenharia ("Liberar o pagamento ao Financeiro"), o Fluxo de pagamentos mostra
"Bloqueado (Engenharia)" e o Financeiro só consegue registrar pagamento das parcelas antecipadas. Ao liberar, o
Financeiro recebe o e-mail "Pagamento liberado pela Engenharia de Processos". A liberação pode ser desfeita.
Os pagamentos abatem primeiro as parcelas antecipadas e depois as após a HAWB.

**Pagar também o valor segurado (v4.49, caso excepcional):** o Financeiro pode registrar o pagamento do invoice inteiro,
incluindo o valor segurado (ex.: invoice de US$ 1.000 com US$ 100 segurados → pagamento de US$ 1.000). O sistema pede
confirmação, o segurado deixa de ficar retido (não haverá liberação dele) e **o desconto continua aparecendo para a Importação
deduzir no próximo invoice**. Corrigir ou excluir o pagamento devolve o valor ao segurado.

### Carga de histórico (temporária)
Menu da conta → **Carga de histórico** (só Administrador): cadastra processos do passado de uma vez (fornecedor, nº,
moeda, assinatura, HAWB, valor total, condição de pagamento, desconto e status, valor segurado e pagamentos realizados).
O invoice fica marcado como "Histórico": a logística não é cobrada, o valor total vira um item único, a parcela após a
HAWB entra liberada, os pagamentos informados não pedem Swift e a carga não envia e-mails. Depois ele segue o fluxo
normal. **Para remover a ferramenta:** apagar o bloco "CARGA DE HISTÓRICO" do app.py, o template carga_historico.html e
o link no base.html (os invoices carregados continuam válidos).
**Importar planilha** (na mesma tela): Excel com as colunas A Fornecedor, B Invoice, C Moeda (Dólar/Euro/CHF/Real),
D Data de assinatura, E HAWB, F Total, G % adiantamento, H % depois de HAWB, I dias depois de HAWB e J Valor pago.
Mostra uma prévia (com os erros de cada linha) e só grava ao confirmar. O valor pago vira um pagamento com data
estimada pelo vencimento (limitada a hoje). Moedas aceitas no sistema: USD, EUR, CHF e BRL.

### Horário
Todo o sistema usa o **horário de Brasília** (UTC−3), independentemente do fuso do servidor (o PythonAnywhere roda em
UTC). Na atualização para a v4.21, os horários já gravados num servidor em UTC são convertidos uma única vez.

### Esqueci minha senha
Na tela de login, **Esqueci minha senha**: o usuário informa o e-mail e recebe (pela conta de envio da aba E-mails) um
**código de 6 dígitos** válido por 15 minutos, que digita junto com a nova senha. Sem links no e-mail; o código só vale
uma vez, é cancelado após 5 erros, há limite de 3 pedidos por hora e a tela não revela se o e-mail está cadastrado.
O código não fica guardado no histórico de e-mails. O Administrador continua podendo redefinir senhas em Usuários.

### Fornecedores: condição padrão e lembretes
Em **Fornecedores → Configurar**, a Importação cadastra para cada fornecedor:
- **Condição de pagamento padrão**: ao escolher o fornecedor na criação do invoice, a condição é preenchida (continua editável).
- **Lembretes**: aparecem numa janela ao escolher o fornecedor na criação do invoice. **OK** dá o lembrete como visto (não
  aparece mais; fica no histórico com quem e quando); **Me lembre no próximo invoice** fecha e ele volta na próxima criação.

### Anexos: arquivos guardados no sistema (v4.31)
Todo anexo (invoice assinado, DUIMP, Swift de cada pagamento, documentos dos lançamentos financeiros) é **enviado pelo
navegador e guardado no servidor** (pasta `instance/arquivos`, fora do GitHub), até 10 MB por arquivo. Ao clicar no nome,
o arquivo abre numa **nova aba de visualização** (PDF, imagens, planilhas .xlsx, textos/CSV/XML e Word .docx são
mostrados na própria tela; os demais tipos mostram só os dados do arquivo), com o botão **Baixar cópia**.
- **Invoice assinado** é obrigatório para concluir o cadastro (etapa 1); pode ser anexado na criação ou depois, na tela do invoice.
  Na criação há dois campos: **Arquivo 1** (obrigatório) e **Arquivo 2** (opcional).
- Na seção **Pagamentos** do invoice há o botão **Abrir** do invoice assinado, para o Financeiro conferir antes de pagar.
- Quem anexa pode excluir: Importação (invoice assinado, DUIMP), Financeiro (Swift), quem anexou ou o Administrador (lançamentos).
- Os caminhos na pasta da rede cadastrados nas versões 4.27 a 4.30 continuam aparecendo (somente consulta, com **Copiar**),
  mas não geram mais pendência de "arquivo não encontrado".
- O espaço ocupado pelos anexos aparece em **Sistema**.

### Invoices da carga de histórico (v4.51)
Não geram pendências. As etapas até a chegada (cadastro, coleta, embarque, desembaraço e transporte) são puladas (aparecem como
concluídas no Painel). A inspeção e o desconto em diante são preenchidos na tela do invoice (a inspeção pode ser registrada
mesmo sem data de chegada). Na carga, se não for informado desconto, a inspeção fica para a Engenharia registrar.
Invoices cadastrados pelo fluxo normal também podem ser **tratados como histórico** (v4.52): em Sistema → "Tratar invoices como
histórico" (vários números de uma vez) ou no invoice → Ações do administrador → "Tratar como histórico" (com "Voltar ao fluxo
normal" para desfazer).

### Inspeções de recebimento e tradução por termo (v4.53 — fase 1 dos relatórios de desconto)
Em **Descontos → Inspeções de recebimento** (Engenharia de Processos importa; todos consultam):
- **Importação semanal** da planilha extraída do Agregador MEGA (.xlsx), com **prévia**: invoices novos, com mudança, sem mudança e
  com relatório já enviado (estes não mudam; só avisa). A primeira carga pode ser a base completa desde 2025.
- **Vínculo com o invoice** pela **NF de entrada** (NUMERO_NF = número da NF do Desembaraço). Sem NF cadastrada, pelo número do invoice
  da coluna INVOICE (sem o nome do fornecedor do fim); sem vínculo, o invoice aparece como está no Excel. NF vazia na planilha gera aviso.
- **Fornecedores MEGA × sistema** (v4.59): relação entre o nome do fornecedor no MEGA e no sistema (ex.: "DR. FRIGZ INTERNATIONAL
  PVT LTD" = "Dr. Frigz"), editável em Inspeções → Fornecedores MEGA × sistema. As telas mostram o nome do sistema e, sem NF, o
  invoice é procurado pelo número dentro do fornecedor (o Excel escreve "26000069 - DR.FRIGZ" ou "ORTHOGENT - 92-786-OGE-342").
- Como não há código único do evento, a comparação é por invoice: os eventos são trocados pelos da extração mais recente e as
  **reclassificações já feitas são mantidas** para o mesmo evento. Categoria diferente do critério do MEGA (feita na planilha) fica
  registrada como reclassificação.
- A coluna "Última inclusão" da lista é a maior **REPORT DATE** dos eventos do invoice. Ao registrar o fim da inspeção no invoice,
  a data vem preenchida com essa REPORT DATE (pode ser alterada).
- Tela de cada invoice: resumo por item (A/B/C/D, inspecionado × quantidade do invoice) e os eventos com o defeito em inglês.
- **Termos de tradução**: cada comentário é separado em termos (por "/" e ";"); cada termo é traduzido uma única vez e o texto em
  inglês junta as traduções com " / " (formato atual). O glossário inicial vem da aba "Tradução Ações" da planilha. Termos sem
  tradução ficam pendentes (e vão impedir o relatório ao fornecedor). Eventos com REPORT DATE anterior a 01/07/2026 (antes da
  padronização dos termos) não geram pendência de tradução.
- A aba "Acompanhamento de Relatórios" da planilha não é mais necessária: o acompanhamento é o da aba Descontos.

### Fechamento do relatório de desconto (v4.56 — fase 2)
Na tela de inspeção de cada invoice (ligado ao sistema), seção **Fechamento do relatório de desconto** (só a Engenharia de Processos altera):
- **Cálculo** por item: desconto = preço FOB (item do invoice) × (qtd. C × % de C + qtd. D × % de D), sobre a **categoria final**.
- **Políticas de desconto** (Inspeções → Políticas de desconto): padrão C 80% e D 100%; por fornecedor, % fixo ou **% de C por faixa
  de A+B do item** (Orthogent: ≥90% → 0; ≥80% → 50%; ≥70% → 60%; abaixo → 80%; D 100%).
- **Ajustes** de % por item ou geral do invoice, sempre com motivo e histórico (item vale mais que o geral; vazio volta à política).
- **Reclassificação** (v4.60: muda a categoria e/ou corrige a **falha encontrada** — o comentário; a original fica guardada) (em lote, marcando grupos item → defeito ou eventos, ou **parcial**, dividindo um evento), sempre com motivo.
  O histórico é interno: o fornecedor recebe só a categoria final. As reclassificações e divisões são mantidas nas próximas importações.
- **Base de dados de inspeção** (botão na aba Descontos, v4.57): todos os eventos de todos os invoices, com filtros (fornecedor e
  invoice em listas de seleção, item, categoria, defeito, período da REPORT DATE, só reclassificados), 300 por página, e a mesma reclassificação
  (em lote, parcial ou para todos os eventos do filtro), com motivo.
- **Versões do desconto**: a versão 1 e as revisões (com motivo). Se a quantidade inspecionada não bate com o invoice (amostras ou
  inspeção em andamento), aparece uma tela de confirmação antes de salvar.

### Relatório ao fornecedor (v4.61 — fase 3)
Na tabela de versões do fechamento, a última versão tem **"Gerar relatório e e-mail (prévia)"**:
- **Excel em inglês**, só com os dados do invoice: *Inspection Results* (item → defeito × A/B/C/D, com grupos que abrem e fecham),
  *Discount Policy* (cálculo), *Data Base* e *Price (FOB)* ocultas. Categoria final apenas (sem histórico de reclassificação).
- **E-mail** no modelo atual (saudação, resumo A/B/C/D com %, legenda, qualidade por item e análise de defeitos em tabelas coloridas,
  link do OneDrive, texto do desconto com prazo de 7 dias, assinatura), **com prévia e textos editáveis** antes do envio.
  E-mails do fornecedor e cópia interna ficam salvos para os próximos relatórios.
- v4.63: o fornecedor aparece sempre com o **nome cadastrado no sistema** (e-mail, assunto, Excel e nome do arquivo).
- v4.62: o texto cita só o código do invoice (sem o nome do fornecedor); se o invoice já foi **pago integralmente**, o texto do
  desconto diz que o valor será deduzido do próximo invoice (nada retido neste); **assinatura padrão da empresa** (nome e cargo,
  imagem/banner enviada uma vez na prévia e embutida no e-mail, avisos legais em português e inglês).
- **Ao enviar** (ou "Registrar sem enviar e-mail", se enviado por fora): versão 1 cria o desconto do invoice (status Enviado ao
  fornecedor, com o Excel como relatório de inspeção); revisões fazem a **revalidação** do desconto com o motivo da versão e o Excel
  revisado. A importação semanal deixa de alterar os eventos do invoice.
- Bloqueios: termos sem tradução, versão que não é a última, já enviada, ou eventos/cálculo alterados depois da versão.

### Fator de importação (v4.44)
**Fator = 1 + custos não recuperáveis ÷ FOB em R$** (mesma conta da planilha de Follow Up de Importação).
- **FOB**: valor final do invoice (depois das deduções de desconto), convertido pelo **câmbio dos pagamentos** registrados
  (média ponderada das cotações). Enquanto não há pagamento com cotação, usa a **taxa da DUIMP** como estimativa.
- **Custos**: lançamentos financeiros do invoice, por **categoria fixa** (aba Lançamentos Financeiros): II, Taxa Siscomex, frete
  internacional + taxas, AFRMM, armazenagens, fretes de remoção e nacional, GRU/Anuência, LI/LPCO, sindicato, honorários e ISS do
  despachante, multa. **IPI, PIS, COFINS e ICMS são recuperáveis** e não entram no fator (aparecem como % do FOB).
- **DUIMP**: ao anexar o PDF da DUIMP, o sistema lê número, data de registro, taxa de câmbio, FOB, frete, valor aduaneiro e os
  tributos e abre a tela **Dados da DUIMP** para a Importação conferir. Ao salvar, os tributos viram lançamentos financeiros (sem
  duplicar: se já existir, oferece atualizar). Os tributos federais vêm do "Demonstrativo dos Débitos" (extrato completo da
  DUIMP); taxa, frete e ICMS vêm do texto do despachante (modelos M3 e Fischer/FER já reconhecidos). O que não for lido é digitado.
- O fator aparece na seção **Fator de importação** do invoice (com o detalhamento) e na coluna **Fator** do Painel: em negrito
  verde quando final (invoice concluído, DUIMP conferida, pagamentos com cotação e todos os custos com categoria), em itálico
  quando provisório.
- Lançamentos antigos com tipo livre foram convertidos para a categoria correspondente quando possível; os demais (ex.:
  Capatazia, Seguro) ficam marcados para escolher a categoria e não entram no fator até isso.

### Inspeção em duas partes (v4.45)
A Engenharia de Processos registra primeiro só a **data do fim da inspeção**, com "Tem desconto?" = **A definir**. Enquanto o
resultado não for definido, fica a pendência **"Relatório de Inspeção Pendente"** para a Engenharia (o invoice continua em
"Aguardando inspeção"). Depois, em "Definir o resultado da inspeção", escolhe Não (pagamento integral) ou Sim (valor, data do
relatório e relatório em Excel). Sem a data, a pendência é "Registrar o fim da inspeção".

### Envio do relatório ao fornecedor (v4.46)
Ao cadastrar o desconto, a **data do relatório** e a **aprovação do fornecedor** vêm em branco. Sem aprovação escolhida, o desconto
fica como **"Relatório pendente de envio"** (pendência da Engenharia: enviar o relatório ao fornecedor). O botão **"Marcar relatório
como enviado ao fornecedor"** passa para "Enviado" e, depois, "Marcar desconto como aprovado". A aba **Descontos** tem filtros
por coluna, mostra também os invoices com **relatório de inspeção pendente** (fim da inspeção registrado, resultado a definir) e
filtros rápidos para cada situação.

### Relatório de inspeção obrigatório (v4.41)
- Ao registrar a inspeção **com desconto**, é obrigatório anexar o **relatório de inspeção em Excel** (.xlsx, .xlsm ou .xls);
  sem ele o desconto não é cadastrado.
- Ao **revalidar** o desconto para um valor diferente de 0, além do motivo é obrigatório anexar a **revisão do relatório**
  em Excel. Revalidar para 0 dispensa o arquivo.
- Os relatórios ficam na seção Inspeção do invoice (relatório do desconto e, na tabela de revalidações, o relatório de cada
  revisão), abrem na tela de visualização e não podem ser excluídos (fazem parte do histórico). Descontos registrados antes
  desta versão mostram "Não anexado" e aceitam o relatório em "Editar inspeção".

### Descontos avulsos (v4.38)
Descontos para um fornecedor **sem invoice de origem** (acordo comercial, crédito de frete etc.), cadastrados **somente pela
Engenharia de Processos** na aba **Descontos → Descontos avulsos**: fornecedor, moeda, valor e **justificativa obrigatória**
(do que se trata).
- Aparecem para a Importação na janela de descontos ao cadastrar o próximo invoice do fornecedor (mesma moeda), junto com os
  descontos aprovados de invoices, e também em "Descontos deduzidos neste invoice" para deduzir depois. Podem ser usados
  total ou parcialmente, em um ou mais invoices.
- O histórico fica na aba: valor, quem cadastrou e quando, cada dedução (invoice, valor, data) e o saldo. No invoice, a dedução
  mostra a justificativa e fica no histórico do invoice.
- A Engenharia pode **encerrar o saldo** (com motivo): o restante deixa de aparecer para dedução; as deduções já feitas permanecem.
- Não têm valor segurado nem liberação (não há invoice de origem retido).

### Correções
Quem lança cada informação pode corrigi-la: a Importação corrige dados, itens, condição, etapas e deduções; o Financeiro corrige pagamentos, Swifts e banco de débito; o Administrador corrige a inspeção (o valor do desconto, pela revalidação). Toda correção fica no histórico com o valor anterior e o novo.

## Usuários e perfis
- Até **20 usuários ativos**.
- **Administrador** (Engenharia de Processos): inspeção, descontos, revalidação, cancelamentos, usuários e sistema; pode executar qualquer etapa.
- **Importação**: criação do invoice, etapas logísticas e deduções.
- **Financeiro**: banco de débito, pagamentos, liberações e Swifts.
- **Consulta**: somente leitura.

## Backup

Os dados ficam em `instance\descontos.db`. **Copie a pasta `instance` periodicamente** para um local seguro (rede, OneDrive etc.).

## Próximas versões (planejado)
- Relatórios e indicadores (tempo por etapa, pontualidade ETD/ETA, ranking de qualidade, custo real × estimado).
- Notificações de pendências.
- Pedidos de compra: programação de embarques por mês (ASAP + meses) com reprogramação e histórico, e o controle de
  acuracidade de entrega pelos prazos iniciais (a data inicial de entrega e o histórico de datas do MEGA já são guardados).

## Histórico
A versão 3.0 recomeçou os registros do zero. Usuários e fornecedores foram mantidos; os dados da versão 2 (controle só de descontos) ficam preservados no banco com o prefixo `legacy_v2_`.

## E-mails automáticos (v4.0)
Configurados pelo Administrador na aba **E-mails** (canto superior, ao lado de Usuários/Sistema): conta de envio (servidor SMTP: conta corporativa ou Gmail),
destinatários (Para/Cc) e ativação de cada fluxo, horário do resumo diário e histórico de tudo que foi enviado.

| E-mail | Quando | Sugestão de destino |
|---|---|---|
| Pagamento programado | Parcela antecipada (conclusão do cadastro + 5 dias úteis) ou parcela após a HAWB fica com data e valor definidos | Financeiro |
| Pagamento alterado | Muda a data ou o valor de uma parcela já programada (HAWB corrigida, itens, dedução…) ou o invoice é cancelado | Financeiro |
| Impostos de nacionalização | ETA planejado cadastrado/alterado (pagar entre ETA −1 e +3 dias úteis) e ETA real (ETA real a +2 dias úteis) | Financeiro |
| Pagamento liberado pela Engenharia de Processos | Engenharia libera o pagamento das parcelas após a HAWB | Financeiro |
| Pendência do Financeiro na etapa de Embarque (banco de débito) | ETA real cadastrado e banco ainda vazio | Financeiro |
| DUIMP registrada: impostos aptos a lançamento no MEGA | Data de emissão da DUIMP cadastrada (ou corrigida) | Anny (Financeiro), Cc Gabriel (Importação) |
| Desconto cadastrado: segurar valor | Desconto registrado na inspeção (a dedução em outro invoice só fica disponível após a aprovação) | Financeiro, Cc Importação |
| Valor segurado liberado | Invoice com a dedução chega à fábrica (pagar até chegada + 5 dias úteis) ou revalidação para baixo | Financeiro |
| Chegada de invoice com dedução | Chegada real na fábrica de invoice que recebeu dedução de outro invoice | Engenharia de Processos |
| Resumo semanal | Toda segunda-feira às 8h (Brasília): todas as pendências do Financeiro (vencidos, semana, próximos, sem data) | Financeiro |
| Pendências vencidas ou que vencem hoje | Todos os dias às 8h (Brasília), só se houver algo vencido ou vencendo no dia | Financeiro |

**Cópia de segurança dos destinatários:** na aba E-mails, "Guardar configuração atual" salva Para/Cc/ativo de todos os
fluxos; "Restaurar configuração guardada" volta a ela (útil para testes com outros destinatários).

Funcionamento: a cada alteração salva, o sistema compara a previsibilidade de cada invoice com a última notificada e
gera os e-mails das diferenças (fila na tabela `emails`, enviados logo após a página responder; até 3 tentativas).
Ao instalar a v4.0, a situação atual é registrada sem enviar nada sobre o histórico. Dias úteis = segunda a sexta
(feriados não são considerados). A senha da conta de envio fica só no banco do servidor (pasta `instance/`). Criptografia SSL/TLS (465) ou STARTTLS (587).
No plano gratuito do PythonAnywhere só é possível enviar pelo Gmail; servidor próprio exige plano pago.
Os resumos são disparados por um agendador externo gratuito (cron-job.org) que chama, todo dia às 8h de Brasília,
o endereço secreto exibido na aba E-mails (o passo a passo está na própria aba). Se o agendador falhar, os resumos
saem no primeiro acesso ao sistema depois das 8h. Cada resumo sai no máximo uma vez por dia.

## Lançamentos Financeiros (v4.6)
Aba separada do fluxo de invoices, para a **Importação apontar os custos de cada importação** (COFINS, ICMS, PIS,
armazenagem…) que o **Financeiro deve lançar no MEGA** (ERP da Quinelato). Todo invoice cadastrado aparece automaticamente com um painel.

- **Importação** (e Administrador): inclui, corrige e exclui custos: tipo de pagamento (livre, com sugestões), valor em R$
  e data do pagamento. Todos os campos são opcionais (a linha só não pode ficar totalmente vazia).
- **Financeiro** (e Administrador): marca **Lançado no MEGA** em cada custo (fica registrado quem e quando); pode desmarcar.
- Se a Importação altera um custo já lançado no MEGA, ele volta para "a lançar" com o aviso **"Alterado: conferir no MEGA"**.
  Custo já lançado no MEGA só pode ser excluído depois que o Financeiro desmarcar (o Administrador pode excluir direto).
- Quadros com o que falta lançar no MEGA, filtro "Com custos a lançar no MEGA", busca e exportação para Excel (CSV).
- Botão **Avisar o Financeiro** (Importação), em cada invoice com custos a lançar: envia na hora o e-mail
  "Custos a lançar no MEGA" com tudo o que falta lançar daquele invoice (e mensagem opcional). Destinatários
  configurados na aba E-mails (sugestão: Anny em Para e o restante do Financeiro em Cc).
- **Arquivos por lançamento** (guias, boletos, comprovantes, planilhas…): Importação, Financeiro e Administrador anexam
  pelo botão **Anexar** de cada custo (vários arquivos, até 10 MB cada; PDF, imagens, Excel, Word, XML, ZIP…). Qualquer
  usuário logado abre/baixa; só quem anexou (ou o Administrador) exclui. Os arquivos ficam no servidor, na pasta
  `instance/arquivos` (fora do GitHub), e seguem anexados no e-mail "Avisar o Financeiro" (até 20 MB no total).
- Não gera pendências; os e-mails só saem pelo botão. Tudo fica no histórico do invoice.
