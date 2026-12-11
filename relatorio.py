"""Relatório de inspeção ao fornecedor (Excel em inglês) e corpo do e-mail (HTML compatível com Outlook).

Funções puras: recebem os dados já calculados pelo app.py (versão do desconto, eventos com o defeito em inglês e os
itens do invoice) e devolvem o arquivo / o HTML. O fornecedor recebe só a categoria final de cada evento.
"""
import io
from collections import Counter, OrderedDict
from html import escape

CORES = {"A": "00C853", "B": "F2C200", "C": "E67E22", "D": "C0141C"}  # mesmas cores do Power BI
CORES_CLARAS = {"A": "D4F0DC", "B": "FFF3C4", "C": "FFE0C2", "D": "FBD5D5"}
LEGENDA = [("A", "The product is approved with no issues"), ("B", "There is a need for minor rework"),
           ("C", "There is a need for major rework"), ("D", "The item is rejected")]


def pct_br(v, casas=1):
    return f"{v * 100:.{casas}f}%".replace(".", ",")


def num_br(v, casas=0):
    """Quantidades sem separador de milhar (como no e-mail atual: "4675 units"); valores com 2 casas, com separador."""
    if casas == 0:
        return f"{v:.0f}"
    s = f"{v:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def defeitos(texto_en):
    """Defeitos de um evento ("Finish / Sharpening" -> ["Finish", "Sharpening"]); "Ok" não é defeito."""
    return [p.strip() for p in str(texto_en or "").split("/") if p.strip() and p.strip().lower() != "ok"]


def resumo(eventos):
    """Totais por categoria, por item e matriz defeito × item."""
    tot = Counter()
    por_item = OrderedDict()
    matriz = {}
    for e in eventos:
        q = e["quantidade"] or 0
        tot[e["categoria"]] += q
        it = por_item.setdefault(e["produto"], Counter())
        it[e["categoria"]] += q
        for d in defeitos(e["en"]):
            matriz.setdefault(d, Counter())[e["produto"]] += q
    return tot, por_item, matriz


# ---------------------------------------------------------------------------
# Excel
# ---------------------------------------------------------------------------
def gerar_excel(info, linhas, eventos, itens_fob):
    """info: fornecedor, invoice, moeda, versao, data. linhas: itens da versão do desconto."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    negrito = Font(bold=True)
    cab = PatternFill("solid", fgColor="1F3864")
    fonte_cab = Font(bold=True, color="FFFFFF")
    fino = Side(style="thin", color="D0D7E5")
    borda = Border(left=fino, right=fino, top=fino, bottom=fino)
    moeda = info["moeda"]
    fmt_moeda = '#,##0.00'
    rotulo_inv = f"{info['invoice']} - {info['fornecedor']}"

    def cabecalho(ws, linha, titulos):
        for i, t in enumerate(titulos, start=1):
            c = ws.cell(row=linha, column=i, value=t)
            c.fill, c.font, c.border = cab, fonte_cab, borda
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    # --- Inspection Results (item -> defeito, como a tabela dinâmica) ---
    ws = wb.active
    ws.title = "Inspection Results"
    ws["A1"], ws["B1"] = "SUPPLIER", info["fornecedor"]
    ws["A2"], ws["B2"] = "INVOICE", rotulo_inv
    if info["versao"] > 1:
        ws["A3"], ws["B3"] = "REVISION", info["versao"]
    for c in ("A1", "A2", "A3"):
        ws[c].font = negrito
    cabecalho(ws, 5, ["Item / Defect", "A", "B", "C", "D", "Total"])
    lin = 6
    tot, por_item, _m = resumo(eventos)
    por_item_def = OrderedDict()
    for e in eventos:
        nomes = defeitos(e["en"]) or ["Ok"]
        alvo = por_item_def.setdefault(e["produto"], OrderedDict())
        chave = " / ".join(nomes)
        alvo.setdefault(chave, Counter())[e["categoria"]] += e["quantidade"] or 0
    for produto, defs in por_item_def.items():
        c = por_item[produto]
        valores = [produto] + [c[k] or None for k in "ABCD"] + [sum(c.values())]
        for i, v in enumerate(valores, start=1):
            cel = ws.cell(row=lin, column=i, value=v)
            cel.font, cel.border = negrito, borda
            cel.fill = PatternFill("solid", fgColor="EEF2F9")
        lin += 1
        for nome, cd in defs.items():
            valores = ["    " + nome] + [cd[k] or None for k in "ABCD"] + [sum(cd.values())]
            for i, v in enumerate(valores, start=1):
                ws.cell(row=lin, column=i, value=v).border = borda
            ws.row_dimensions[lin].outlineLevel = 1
            lin += 1
    total = sum(tot.values())
    valores = ["Total"] + [tot[k] for k in "ABCD"] + [total]
    for i, v in enumerate(valores, start=1):
        cel = ws.cell(row=lin, column=i, value=v)
        cel.font, cel.border = negrito, borda
        cel.fill = PatternFill("solid", fgColor="DCE3F0")
    lin += 1
    for i, k in enumerate("ABCD", start=2):
        cel = ws.cell(row=lin, column=i, value=(tot[k] / total) if total else 0)
        cel.number_format = "0.0%"
        cel.fill = PatternFill("solid", fgColor=CORES_CLARAS[k])
    ws.sheet_properties.outlinePr.summaryBelow = False
    ws.column_dimensions["A"].width = 46
    for col in "BCDEF":
        ws.column_dimensions[col].width = 11
    ws.freeze_panes = "B6"

    # --- Discount Policy ---
    ws = wb.create_sheet("Discount Policy")
    ws["A1"] = "Discount Report" + (f" - Revision {info['versao']}" if info["versao"] > 1 else "")
    ws["A1"].font = Font(bold=True, size=14)
    produtos = sum((it["preco"] or 0) * (it["quantidade"] or 0) for it in itens_fob)
    desconto = sum(l["desconto"] or 0 for l in linhas)
    ws["A2"], ws["B2"] = "Supplier", info["fornecedor"]
    ws["A3"], ws["B3"] = "Invoice", rotulo_inv
    ws["D2"], ws["E2"] = f"Products Price {moeda}", round(produtos, 2)
    ws["D3"], ws["E3"] = "Total Discount", round(desconto, 2)
    ws["F2"], ws["G2"] = f"Final Value {moeda}", round(produtos - desconto, 2)
    for c in ("A2", "A3", "D2", "D3", "F2"):
        ws[c].font = negrito
    for c in ("E2", "E3", "G2"):
        ws[c].number_format = fmt_moeda
    ws["E3"].font = Font(bold=True, color="C0141C")
    titulos = ["Item", "A", "B", "Rework Quantity (C)", "Rejected Quantity (D)", "A + B %", f"Price (FOB) {moeda}",
               "Rework Cost (C %)", "Rejection (D %)", f"Discount Price {moeda}"]
    cabecalho(ws, 5, titulos)
    lin = 6
    for l in linhas:
        tot_item = (l["A"] or 0) + (l["B"] or 0) + (l["C"] or 0) + (l["D"] or 0)
        if not tot_item and not l["desconto"]:  # v5.33: item não inspecionado (sem A/B/C/D) não aparece
            continue
        valores = [l["codigo"], l["A"] or None, l["B"] or None, l["C"] or None, l["D"] or None,
                   ((l["A"] + l["B"]) / tot_item) if tot_item else None, l["preco"], (l["pct_c"] or 0) / 100,
                   (l["pct_d"] or 0) / 100, l["desconto"] or 0]
        for i, v in enumerate(valores, start=1):
            cel = ws.cell(row=lin, column=i, value=v)
            cel.border = borda
            if i in (6, 8, 9):
                cel.number_format = "0%"
            if i in (7, 10):
                cel.number_format = fmt_moeda
        lin += 1
    cel = ws.cell(row=lin, column=1, value="Total")
    cel.font = negrito
    cel = ws.cell(row=lin, column=10, value=round(desconto, 2))
    cel.font, cel.number_format = negrito, fmt_moeda
    larguras = [16, 9, 9, 12, 12, 10, 14, 13, 13, 16]
    for i, w in enumerate(larguras, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # --- Data Base (oculta): só os eventos deste invoice, com a categoria final ---
    ws = wb.create_sheet("Data Base")
    cols = ["INVOICE", "NF", "PRODUCT", "DESCRIPTION", "QUANTITY", "CATEGORY", "FOUND DEFECT", "REPORT DATE", "LOT", "FAMILY"]
    cabecalho(ws, 1, cols)
    for i, e in enumerate(eventos, start=2):
        valores = [rotulo_inv, e.get("numero_nf"), e["produto"], e.get("descricao"), e["quantidade"], e["categoria"],
                   e["en"] or "Ok", (e.get("report_date") or "")[:10] or None, e.get("lote"), e.get("family")]
        for j, v in enumerate(valores, start=1):
            ws.cell(row=i, column=j, value=v)
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{max(2, len(eventos) + 1)}"
    for j, w in enumerate([22, 10, 14, 40, 10, 10, 40, 12, 10, 22], start=1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.sheet_state = "hidden"

    # --- Price (FOB) (oculta) ---
    ws = wb.create_sheet("Price (FOB)")
    cabecalho(ws, 1, ["REFERENCE", "DESCRIPTION", "QTY", "UNITY PRICE", "TOTAL PRICE"])
    for i, it in enumerate(itens_fob, start=2):
        ws.cell(row=i, column=1, value=it["codigo"])
        ws.cell(row=i, column=2, value=it["descricao"])
        ws.cell(row=i, column=3, value=it["quantidade"])
        ws.cell(row=i, column=4, value=it["preco"]).number_format = fmt_moeda
        ws.cell(row=i, column=5, value=round((it["preco"] or 0) * (it["quantidade"] or 0), 2)).number_format = fmt_moeda
    for j, w in enumerate([16, 46, 10, 13, 14], start=1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.sheet_state = "hidden"

    saida = io.BytesIO()
    wb.save(saida)
    return saida.getvalue()


def nome_arquivo(info):
    base = f"Inspection Results {info['invoice']} - {info['fornecedor']}"
    if info["versao"] > 1:
        base += f" - Revision {info['versao']}"
    return "".join(ch for ch in base if ch not in '\\/:*?"<>|') + ".xlsx"


# ---------------------------------------------------------------------------
# E-mail (HTML com tabelas e estilos inline: funciona no Outlook, sem imagens)
# ---------------------------------------------------------------------------
def frase_categorias(tot):
    total = sum(tot.values())
    partes = [f"{num_br(tot[k])} ({pct_br(tot[k] / total)}) {'were classified as' if i == 0 else 'as'} {k}"
              for i, k in enumerate("ABCD") if total]
    if len(partes) > 1:
        partes[-1] = "and " + partes[-1]
    return f"We have analysed a total of {num_br(total)} units. " + ", ".join(partes) + "."


def textos_padrao(info, total_desconto, moeda_txt, pago_integral=False):
    """Textos editáveis do e-mail. pago_integral: o invoice já foi pago inteiro, então nada é retido nele e o desconto
    é todo deduzido do próximo invoice."""
    rev = info["versao"] > 1
    aprovacao = ("Please review the discount value and return to us with your approval. "
                 "If we don't receive it within a 7-day period, we will consider it approved.")
    if total_desconto <= 0.005:
        desconto = "No discount will be applied to this invoice."
    elif pago_integral:
        desconto = (f"The total discount for this invoice is {moeda_txt}. As this invoice has already been fully paid, the "
                    "discounted value for all units classified as C and D will be deducted from the next invoice. Please "
                    "review the discount value and return it to us with your approval. If we don't receive it within 7 days, "
                    "we will consider it approved.")
    else:
        desconto = (f"The total discount for this invoice is {moeda_txt}. We will deduct the discounted value for all units "
                    "classified as C and D from the shipment's invoice. Once we agree on a new shipment, we will deduct the "
                    "remaining amount from the current invoice from the new invoice, allowing us to settle the outstanding "
                    "balance on the current invoice. " + aprovacao)
    return {
        "saudacao": f"Dear {info['fornecedor_curto']} team,",
        "introducao": (f"We have revised the inspection results of invoice {info['invoice']} (revision {info['versao']}), "
                       "and below you can find the updated results:" if rev else
                       f"We have finished inspecting the items from invoice {info['invoice']}, and below you can find the results:"),
        "desconto": desconto,
        "fechamento": ("We hope this analysis helps you understand the issues we found and the solution. Feel free to get in "
                       "touch and ask any questions, we will gladly answer as soon as possible. Thank you very much for your "
                       "time and effort."),
    }


# assinatura padrão da empresa (avisos legais em português e inglês, como no Outlook)
AVISO_LEGAL = (
    '<p style="margin:14px 0 0 0;font-family:Calibri,Arial,sans-serif;font-size:7.5pt;color:#1f1f1f;line-height:1.35">'
    "Esta mensagem contém informação confidencial e/ou privilegiada. Se você não for o destinatário ou a pessoa autorizada a "
    "receber esta mensagem, não pode usar, copiar ou divulgar as informações nela contidas ou tomar qualquer ação baseada nessas "
    "informações. Se você recebeu esta mensagem por engano, por favor, avise imediatamente o remetente, respondendo ao e-mail e "
    "em seguida apague-o. Comunicações pela Internet não podem ser garantidas quanto à pontualidade, segurança ou inexistência "
    "de erros ou vírus. O remetente por esta razão não se responsabiliza por qualquer erro, omissão ou mesmo opiniões e "
    "declarações contidas no conteúdo desta mensagem.<br>"
    "Em atenção às hipóteses legais e aos princípios previstos na Lei 13.709/18 - Lei Geral de Proteção de Dados, informações "
    "pessoais aqui tratadas serão de uso restrito e utilizadas exclusivamente para a finalidade à qual se destinam e pelo tempo "
    "necessário ao tratamento, sendo vedado seu uso para finalidades diversas. Caso possua alguma dúvida ou queira informações "
    "sobre o tratamento de seus dados pessoais, consulte nossa "
    '<a href="https://www.quinelato.com.br/politica_de_privacidade">Política de Privacidade</a> ou entre em contato com nosso '
    'Encarregado de Proteção de Dados, através do e-mail: <a href="mailto:dpo@quinelato.com.br">dpo@quinelato.com.br</a>.<br>'
    "-----------------------------------<br>"
    "This e-mail may contain confidential or privileged information and is intended solely for the person to whom it is "
    "addressed. If you have received this e-mail in error, please notify the sender immediately and destroy this e-mail. Any "
    "unauthorized copying, disclosure or distribution of the material in this e-mail is strictly forbidden. We will not be "
    "liable for direct, indirect, special or consequential damages arising from the alteration of this e-mail, or as a result "
    "of any virus being passed on or as a result of transmission of this e-mail in general.<br>"
    "In view of the legal hypotheses and principles provided for in Law 13.709/18 - General Data Protection Law, personal "
    "information treated here will be of restricted use and used exclusively for the purpose for which it is intended and for "
    "the time necessary for the treatment, its use being prohibited for different purposes. If you have any questions or would "
    "like information about the processing of your personal data, please contact our Data Protection Officer via email: "
    '<a href="mailto:dpo@quinelato.com.br">dpo@quinelato.com.br</a>.</p>')


def assinatura(nome, cargo, imagem_src=None):
    p = 'style="margin:0 0 12px 0;font-family:Calibri,Arial,sans-serif;font-size:11pt;color:#1f1f1f"'
    azul = 'style="margin:0;font-family:Aptos,Calibri,Arial,sans-serif;font-size:12pt;color:#1F4E9A"'
    html = (f"<p {p}>Best regards,</p><br>"
            f"<p {azul}>{escape(nome)}</p><p {azul}>{escape(cargo)}</p><br>")
    if imagem_src:
        html += f'<p style="margin:12px 0 0 0"><img src="{escape(imagem_src)}" alt="Quinelato" width="500" style="display:block;max-width:500px;height:auto"></p>'
    return html + AVISO_LEGAL


LARGURA_BARRA = 180  # px: largura fixa cabe em qualquer janela de e-mail (Outlook inclusive)
# v5.34: limites para o e-mail continuar legível com muitos itens (o Excel anexado traz tudo)
LIMITE_ITENS = 15        # itens nos gráficos de qualidade e de defeitos / 1000 e nas linhas da matriz
LIMITE_COLUNAS = 12      # até quantos itens a matriz completa (item nas colunas) ainda cabe
LIMITE_LINHAS_DEF = 10   # tipos de defeito no ranking (e na matriz completa)
LIMITE_DEF_MATRIZ = 6    # tipos de defeito nas colunas da matriz compacta


def larguras_px(valores, total_px):
    """Pixels de cada parte, proporcionais e somando exatamente total_px (parte não zerada tem pelo menos 2 px)."""
    soma = sum(valores) or 1
    px = [0 if not v else max(2, round(v / soma * total_px)) for v in valores]
    if any(px):
        maior = px.index(max(px))
        px[maior] += total_px - sum(px)
    return list(zip("ABCD", px))


def secao_historico(historico, h, td):
    """Desenvolvimento da qualidade nos últimos invoices (o mais antigo em cima; o atual destacado).
    v4.68: as porcentagens ficam em colunas próprias e a barra só tem as cores, com cada parte na largura exata da sua
    porcentagem (texto dentro da barra alargava as partes pequenas e distorcia a proporção)."""
    if not historico or len(historico) < 2:
        return ""
    borda = "border-bottom:1px solid #e3e7ef;"
    linhas = []
    for x in historico:
        total = x["total"] or 1
        peso = "font-weight:bold;" if x["atual"] else ""
        barra = "".join(
            f'<td width="{px}" style="width:{px}px;background:#{CORES[k]};height:16px;'
            f'font-size:1px;line-height:1px;mso-line-height-rule:exactly;padding:0">&nbsp;</td>'
            for k, px in larguras_px([x[k] for k in "ABCD"], LARGURA_BARRA) if px)
        data = f"{x['data'][8:10]}/{x['data'][5:7]}/{x['data'][:4]}" if x.get("data") else ""
        pcts = "".join(f'<td style="{td}{borda}text-align:right;white-space:nowrap;{peso}">'
                       f'{pct_br(x[k] / total) if x[k] else "–"}</td>' for k in "ABCD")
        linhas.append(
            f'<tr><td style="{td}{borda}{peso}white-space:nowrap">{escape(str(x["invoice"]))}{" (this invoice)" if x["atual"] else ""}</td>'
            f'<td style="{td}{borda}white-space:nowrap;color:#555555">{data}</td>'
            f'<td style="{td}{borda}text-align:right;white-space:nowrap">{num_br(x["total"])}</td>'
            f'{pcts}'
            f'<td style="{td}{borda}text-align:right;white-space:nowrap;{peso}">{pct_br((x["A"] + x["B"]) / total)}</td>'
            f'<td width="{LARGURA_BARRA + 8}" style="{borda}padding:4px 0 4px 8px"><table width="{LARGURA_BARRA}" cellpadding="0" '
            f'cellspacing="0" style="border-collapse:collapse;width:{LARGURA_BARRA}px"><tr>{barra}</tr></table></td></tr>')
    th = f"{td}background:#1F3864;color:#fff;white-space:nowrap;"
    cab_cat = "".join(f'<th style="{td}background:#{CORES[k]};color:#fff;text-align:right;white-space:nowrap">{k}</th>'
                      for k in "ABCD")
    return (f"<p {h}><b>Quality development</b> · last {len(historico)} inspected invoices</p>"
            f'<table cellpadding="0" cellspacing="0" style="border-collapse:collapse">'
            f'<tr><th style="{th}text-align:left">Invoice</th><th style="{th}text-align:left">Inspection</th>'
            f'<th style="{th}text-align:right">Units</th>{cab_cat}<th style="{th}text-align:right">A + B</th>'
            f'<th style="{th}text-align:left;padding-left:8px">Distribution</th></tr>' + "".join(linhas) + "</table>")


def corpo_email(info, eventos, textos, link, assinatura_nome, assinatura_cargo, imagem_src=None, historico=None):
    tot, por_item, matriz = resumo(eventos)
    p = 'style="margin:0 0 12px 0;font-family:Calibri,Arial,sans-serif;font-size:11pt;color:#1f1f1f"'
    h = 'style="margin:18px 0 8px 0;font-family:Calibri,Arial,sans-serif;font-size:12pt;color:#1F3864"'
    td = 'font-family:Calibri,Arial,sans-serif;font-size:10pt;padding:3px 6px;'
    partes = [f"<p {p}>{escape(textos['saudacao'])}</p>", f"<p {p}>{escape(textos['introducao'])}</p>",
              f"<p {p}>{escape(frase_categorias(tot))}</p>",
              f"<p {p}><b>Category legend:</b><br>" + "<br>".join(f"{k} – {escape(t)};" for k, t in LEGENDA) + "</p>"]
    # v5.34: gráficos que continuam legíveis com muitos itens (ex.: 200 códigos): barra de largura fixa com as
    # porcentagens em colunas, só os itens que mais importam e o restante resumido numa linha (o detalhe completo
    # está no Excel anexado, aba "Inspection Results").
    borda = "border-bottom:1px solid #e3e7ef;"
    th = f"{td}background:#1F3864;color:#fff;white-space:nowrap;"
    nota = f'style="margin:4px 0 0 0;font-family:Calibri,Arial,sans-serif;font-size:9pt;color:#555555"'

    def barra(valores):
        return (f'<table width="{LARGURA_BARRA}" cellpadding="0" cellspacing="0" style="border-collapse:collapse;'
                f'width:{LARGURA_BARRA}px"><tr>' + "".join(
                    f'<td width="{px}" style="width:{px}px;background:#{CORES[k]};height:14px;font-size:1px;line-height:1px;'
                    f'mso-line-height-rule:exactly;padding:0">&nbsp;</td>'
                    for k, px in larguras_px(valores, LARGURA_BARRA) if px) + "</tr></table>")

    def gravidade(item):
        c = item[1]
        t = sum(c.values()) or 1
        return (-(c["C"] + c["D"]) / t, -(c["B"] + c["C"] + c["D"]) / t, -t)

    total = sum(tot.values()) or 1
    resumo_cat = "".join(f'<td style="{td}background:#{CORES[k]};color:#fff;text-align:center"><b>{k}</b> '
                         f'{num_br(tot[k])} ({pct_br(tot[k] / total)})</td>' for k in "ABCD")
    ordenados = sorted(por_item.items(), key=gravidade)
    if len(ordenados) <= LIMITE_ITENS:
        mostrar, resto = ordenados, []
    else:
        com_nc = [x for x in ordenados if x[1]["B"] + x[1]["C"] + x[1]["D"]]
        mostrar = com_nc[:LIMITE_ITENS]
        vistos = {pr for pr, _c in mostrar}
        resto = [x for x in ordenados if x[0] not in vistos]
    linhas = []
    for produto, c in mostrar:
        t = sum(c.values()) or 1
        pcts = "".join(f'<td style="{td}{borda}text-align:right;white-space:nowrap">{pct_br(c[k] / t) if c[k] else "–"}</td>'
                       for k in "ABCD")
        linhas.append(f'<tr><td style="{td}{borda}white-space:nowrap;font-weight:bold">{escape(str(produto))}</td>'
                      f'<td style="{td}{borda}text-align:right;white-space:nowrap">{num_br(sum(c.values()))}</td>{pcts}'
                      f'<td style="{borda}padding:3px 0 3px 8px">{barra([c[k] for k in "ABCD"])}</td></tr>')
    if resto:
        cr = Counter()
        for _pr, c in resto:
            cr.update(c)
        tr_ = sum(cr.values()) or 1
        so_a = sum(1 for _pr, c in resto if not (c["B"] + c["C"] + c["D"]))
        rotulo = (f"Other {len(resto)} items" + (f" ({so_a} with 100% A)" if so_a else ""))
        pcts = "".join(f'<td style="{td}{borda}text-align:right;white-space:nowrap;color:#555555">'
                       f'{pct_br(cr[k] / tr_) if cr[k] else "–"}</td>' for k in "ABCD")
        linhas.append(f'<tr><td style="{td}{borda}white-space:nowrap;color:#555555;font-style:italic">{rotulo}</td>'
                      f'<td style="{td}{borda}text-align:right;color:#555555">{num_br(sum(cr.values()))}</td>{pcts}'
                      f'<td style="{borda}padding:3px 0 3px 8px">{barra([cr[k] for k in "ABCD"])}</td></tr>')
    cab_cat = "".join(f'<th style="{td}background:#{CORES[k]};color:#fff;text-align:right">{k}</th>' for k in "ABCD")
    titulo_itens = (f"{len(por_item)} items" if not resto else
                    f"{len(por_item)} items · showing the {len(mostrar)} with the most nonconformities")
    partes.append(f"<p {h}><b>Supplier's product quality</b> · {num_br(sum(tot.values()))} units · {titulo_itens}</p>"
                  f'<table cellpadding="0" cellspacing="2" style="border-collapse:separate"><tr>{resumo_cat}</tr></table>'
                  f'<table cellpadding="0" cellspacing="0" style="border-collapse:collapse;margin-top:6px">'
                  f'<tr><th style="{th}text-align:left">Item</th><th style="{th}text-align:right">Units</th>{cab_cat}'
                  f'<th style="{th}text-align:left;padding-left:8px">Distribution</th></tr>' + "".join(linhas) + "</table>"
                  + (f'<p {nota}>All items are detailed in the attached Excel file ("Inspection Results" sheet).</p>' if resto else ""))
    partes.append(secao_historico(historico, h, td))  # v4.67
    # análise de defeitos: defeitos / 1000 peças por item e matriz defeito × item
    if matriz:
        itens_def = [pr for pr in por_item if any(matriz[d][pr] for d in matriz)]
        def_item = {pr: sum(matriz[d][pr] for d in matriz) for pr in itens_def}
        por_mil = sorted(((pr, def_item[pr] / (sum(por_item[pr].values()) or 1) * 1000) for pr in itens_def),
                         key=lambda x: -x[1])
        maior = max((v for _pr, v in por_mil), default=1) or 1
        barras = "".join(
            f'<tr><td style="{td}white-space:nowrap">{escape(str(pr))}</td><td style="padding:2px 0">'
            f'<table cellpadding="0" cellspacing="0" style="border-collapse:collapse"><tr>'
            f'<td width="{max(4, round(v / maior * 300))}" style="background:#1E88E5;height:14px;font-size:1px">&nbsp;</td>'
            f'<td style="{td}">{num_br(v)}</td></tr></table></td></tr>' for pr, v in por_mil[:LIMITE_ITENS])
        mais = len(por_mil) - LIMITE_ITENS
        ordem = sorted(matriz, key=lambda d: -sum(matriz[d].values()))
        total_def = sum(sum(v.values()) for v in matriz.values())
        partes.append(f"<p {h}><b>Defect Analysis</b> · number of defects / 1000 products"
                      + (f" · the {LIMITE_ITENS} highest of {len(por_mil)} items" if mais > 0 else "") + "</p>"
                      f'<table cellpadding="0" cellspacing="0" style="border-collapse:collapse">{barras}</table>'
                      + (f'<p {nota}>Other {mais} items with defects are in the attached Excel file.</p>' if mais > 0 else ""))
        if len(itens_def) <= LIMITE_COLUNAS and len(ordem) <= LIMITE_LINHAS_DEF:
            # poucos itens: a matriz completa, como antes (defeito nas linhas, item nas colunas)
            cab = "".join(f'<th style="{td}background:#1F3864;color:#fff;white-space:nowrap">{escape(str(pr))}</th>' for pr in itens_def)
            corpo = "".join(
                f'<tr><td style="{td}border-bottom:1px solid #e3e7ef">{escape(d)}</td>'
                + "".join(f'<td style="{td}text-align:center;border-bottom:1px solid #e3e7ef">{num_br(matriz[d][pr]) if matriz[d][pr] else ""}</td>'
                          for pr in itens_def)
                + f'<td style="{td}text-align:center;font-weight:bold;border-bottom:1px solid #e3e7ef">{num_br(sum(matriz[d].values()))}</td></tr>'
                for d in ordem)
            tot_col = "".join(f'<td style="{td}text-align:center;font-weight:bold">{num_br(def_item[pr])}</td>' for pr in itens_def)
            partes.append(f'<table cellpadding="0" cellspacing="0" style="border-collapse:collapse;margin-top:10px">'
                          f'<tr><th style="{td}background:#1F3864;color:#fff;text-align:left">Defect</th>{cab}'
                          f'<th style="{td}background:#1F3864;color:#fff">Total</th></tr>{corpo}'
                          f'<tr><td style="{td}font-weight:bold">Total</td>{tot_col}'
                          f'<td style="{td}text-align:center;font-weight:bold">{num_br(total_def)}</td></tr></table>')
        else:
            # muitos itens: ranking dos defeitos + matriz com o item nas linhas e só os principais defeitos nas colunas
            maior_d = sum(matriz[ordem[0]].values()) or 1
            rank = "".join(
                f'<tr><td style="{td}white-space:nowrap">{escape(d)}</td><td style="padding:2px 0">'
                f'<table cellpadding="0" cellspacing="0" style="border-collapse:collapse"><tr>'
                f'<td width="{max(4, round(sum(matriz[d].values()) / maior_d * 300))}" style="background:#E67E22;height:14px;font-size:1px">&nbsp;</td>'
                f'<td style="{td}white-space:nowrap">{num_br(sum(matriz[d].values()))} ({pct_br(sum(matriz[d].values()) / (total_def or 1))})</td>'
                f'</tr></table></td></tr>' for d in ordem[:LIMITE_LINHAS_DEF])
            outros_def = len(ordem) - LIMITE_LINHAS_DEF
            if outros_def > 0:
                q = sum(sum(matriz[d].values()) for d in ordem[LIMITE_LINHAS_DEF:])
                rank += (f'<tr><td style="{td}white-space:nowrap;color:#555555;font-style:italic">Other {outros_def} defect types</td>'
                         f'<td style="{td}color:#555555">{num_br(q)} ({pct_br(q / (total_def or 1))})</td></tr>')
            partes.append(f"<p {h}><b>Main defects</b> · {num_br(total_def)} defects in total</p>"
                          f'<table cellpadding="0" cellspacing="0" style="border-collapse:collapse">{rank}</table>')
            cols = ordem[:LIMITE_DEF_MATRIZ]
            tem_outros = len(ordem) > len(cols)
            linhas_m = sorted(itens_def, key=lambda pr: -def_item[pr])[:LIMITE_ITENS]
            cab = "".join(f'<th style="{td}background:#1F3864;color:#fff">{escape(d)}</th>' for d in cols)
            cab += f'<th style="{td}background:#1F3864;color:#fff">Other defects</th>' if tem_outros else ""
            corpo = ""
            for pr in linhas_m:
                vals = [matriz[d][pr] for d in cols]
                outros = def_item[pr] - sum(vals)
                corpo += (f'<tr><td style="{td}{borda}white-space:nowrap">{escape(str(pr))}</td>'
                          + "".join(f'<td style="{td}{borda}text-align:center">{num_br(v) if v else ""}</td>' for v in vals)
                          + (f'<td style="{td}{borda}text-align:center">{num_br(outros) if outros else ""}</td>' if tem_outros else "")
                          + f'<td style="{td}{borda}text-align:center;font-weight:bold">{num_br(def_item[pr])}</td></tr>')
            tot_col = "".join(f'<td style="{td}text-align:center;font-weight:bold">{num_br(sum(matriz[d].values()))}</td>' for d in cols)
            if tem_outros:
                tot_col += f'<td style="{td}text-align:center;font-weight:bold">{num_br(total_def - sum(sum(matriz[d].values()) for d in cols))}</td>'
            restantes = len(itens_def) - len(linhas_m)
            partes.append(f"<p {h}><b>Defects by item</b>"
                          + (f" · the {len(linhas_m)} items with the most defects (of {len(itens_def)})" if restantes > 0 else "") + "</p>"
                          f'<table cellpadding="0" cellspacing="0" style="border-collapse:collapse">'
                          f'<tr><th style="{td}background:#1F3864;color:#fff;text-align:left">Item</th>{cab}'
                          f'<th style="{td}background:#1F3864;color:#fff">Total</th></tr>{corpo}'
                          f'<tr><td style="{td}font-weight:bold">Total (all items)</td>{tot_col}'
                          f'<td style="{td}text-align:center;font-weight:bold">{num_br(total_def)}</td></tr></table>'
                          + (f'<p {nota}>All items and defects are detailed in the attached Excel file ("Inspection Results" sheet).</p>'
                             if restantes > 0 or tem_outros else ""))
    if link:
        partes.append(f"<p {p}>The individual item quality reports are available at the following link: "
                      f'<a href="{escape(link)}">{escape(info["invoice"])} - {escape(info["fornecedor_curto"])}</a>. '
                      "We offer full support to further understand the issues and solve them.</p>")
    partes.append(f'<p style="margin:16px 0 12px 0;font-family:Calibri,Arial,sans-serif;font-size:11pt;color:#1f1f1f">'
                  f"{escape(textos['desconto'])}</p>")
    partes.append(f"<p {p}>{escape(textos['fechamento'])}</p>")
    partes.append(assinatura(assinatura_nome, assinatura_cargo, imagem_src))
    return ('<div style="font-family:Calibri,Arial,sans-serif;font-size:11pt;color:#1f1f1f;max-width:900px">'
            + "".join(partes) + "</div>")
