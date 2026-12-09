"""v5.03: pedidos de compra (Purchase Order) — leitura do Excel padronizado e consumo do saldo pelos invoices.

Regras puras, sem Flask nem banco:
- ``ler_pedido(arquivo)`` lê a aba do pedido procurando os campos pelo rótulo (não pela posição da célula).
- ``alocar(linhas, embarques)`` consome o saldo do mais antigo para o mais novo (data de entrega, depois o número do
  pedido) para cada fornecedor e código Quinelato.

Futuro (pedido do usuário): reprogramação da data de entrega. Por isso a data de entrega fica gravada também em cada
item (``pedido_itens.data_entrega``): a alocação já usa a data do item, então reprogramar um item ou o pedido inteiro
será só mudar essa data (com histórico).
"""
import unicodedata
from datetime import date, datetime, timedelta

import openpyxl

TOLERANCIA_QTD = 1e-9


def _norm(texto):
    t = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(t.replace(":", " ").replace("/", " ").split())


def normalizar_codigo(codigo):
    """Código Quinelato para comparação entre pedido e invoice (sem espaços, maiúsculo)."""
    return "".join(str(codigo or "").split()).upper()


def _texto(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def _data(v):
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    t = _texto(v)
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d.%m.%Y", "%m/%d/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(t, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    t = _texto(v).replace(" ", "")
    if not t:
        return None
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


# rótulo normalizado (começo do texto da célula) -> campo do cabeçalho
ROTULOS = [
    ("purchase order", "numero"),
    ("p.o. number", "numero"),
    ("po number", "numero"),
    ("terms of payment", "termo_pagamento"),
    ("payment terms", "termo_pagamento"),
    ("delivery terms", "incoterm"),
    ("incoterm", "incoterm"),
    ("delivery date", "data_entrega"),
    ("date", "data_pedido"),
]
# cabeçalho da tabela de itens (normalizado) -> campo
COLUNAS = {
    "quinelato reference": "codigo", "quinelato code": "codigo", "codigo quinelato": "codigo",
    "description": "descricao", "descricao": "descricao",
    "qty": "quantidade", "quantity": "quantidade", "quantidade": "quantidade",
    "price": "preco", "unit price": "preco", "preco": "preco", "preco unitario": "preco",
    "total": "total",
}


def _valor_ao_lado(ws, cel):
    """Primeiro valor preenchido à direita do rótulo, na mesma linha."""
    for col in range(cel.column + 1, min(ws.max_column, cel.column + 6) + 1):
        v = ws.cell(cel.row, col).value
        if v is not None and _texto(v) != "":
            return v
    return None


def _achar_aba(wb):
    for ws in wb.worksheets:
        for row in ws.iter_rows(max_row=min(ws.max_row, 40)):
            for c in row:
                if _norm(c.value) in ("quinelato reference", "quinelato code"):
                    return ws, c.row
    return None, None


def ler_pedido(arquivo):
    """Lê o Excel do pedido. Retorna (dados, avisos, erros).

    dados = {numero, data_pedido, termo_pagamento, incoterm, data_entrega, fornecedor_planilha, aba,
             itens: [{codigo, codigo_fornecedor, descricao, quantidade, preco}], total_planilha, qtd_planilha}
    ``erros`` impedem a publicação; ``avisos`` só alertam.
    """
    wb = openpyxl.load_workbook(arquivo, data_only=True)
    ws, linha_cab = _achar_aba(wb)
    if ws is None:
        return None, [], ["Não encontrei a tabela de itens (coluna \"Quinelato Reference\") na planilha."]
    dados = {"aba": ws.title, "numero": "", "data_pedido": None, "termo_pagamento": "", "incoterm": "",
             "data_entrega": None, "fornecedor_planilha": "", "itens": [], "total_planilha": None, "qtd_planilha": None}
    erros, avisos = [], []
    # cabeçalho: rótulos acima da tabela de itens
    for row in ws.iter_rows(max_row=linha_cab - 1):
        for c in row:
            n = _norm(c.value)
            if not n or not isinstance(c.value, str):
                continue
            for rotulo, campo in ROTULOS:
                if n.startswith(rotulo) and not dados.get(campo):
                    v = _valor_ao_lado(ws, c)
                    if campo in ("data_pedido", "data_entrega"):
                        dados[campo] = _data(v)
                    else:
                        dados[campo] = _texto(v)
                    break
    # colunas da tabela de itens
    cols = {}
    for c in ws[linha_cab]:
        n = _norm(c.value)
        if not n:
            continue
        if n in COLUNAS and COLUNAS[n] not in cols:
            cols[COLUNAS[n]] = c.column
        elif n.endswith(" reference") and n != "quinelato reference" and "codigo_fornecedor" not in cols:
            cols["codigo_fornecedor"] = c.column  # ex.: "Orthogent Reference" -> fornecedor "Orthogent"
            dados["fornecedor_planilha"] = _texto(c.value)[:-len(" reference")].strip()
    for obrig, rot in (("codigo", "Quinelato Reference"), ("descricao", "Description"), ("quantidade", "QTY"),
                       ("preco", "Price")):
        if obrig not in cols:
            erros.append(f"A tabela de itens não tem a coluna \"{rot}\".")
    if erros:
        return dados, avisos, erros
    vistos = {}
    for r in range(linha_cab + 1, ws.max_row + 1):
        val = {k: ws.cell(r, col).value for k, col in cols.items()}
        codigo = _texto(val.get("codigo"))
        if not codigo:
            # linha de total: sem código e com quantidade/total preenchidos
            if _num(val.get("quantidade")) is not None or _num(val.get("total")) is not None:
                dados["qtd_planilha"] = _num(val.get("quantidade"))
                dados["total_planilha"] = _num(val.get("total"))
            continue
        it = {"codigo": codigo, "codigo_fornecedor": _texto(val.get("codigo_fornecedor")) or None,
              "descricao": _texto(val.get("descricao")), "quantidade": _num(val.get("quantidade")),
              "preco": _num(val.get("preco")), "linha": r}
        if it["quantidade"] is None or it["quantidade"] <= 0:
            erros.append(f"Linha {r} ({codigo}): quantidade vazia ou zero.")
        if it["preco"] is None or it["preco"] <= 0:
            erros.append(f"Linha {r} ({codigo}): preço unitário vazio ou zero.")
        tot = _num(val.get("total"))
        if tot is not None and it["quantidade"] and it["preco"] and abs(tot - it["quantidade"] * it["preco"]) > 0.011:
            avisos.append(f"Linha {r} ({codigo}): o total da planilha ({tot:.2f}) não é quantidade × preço.")
        chave = normalizar_codigo(codigo)
        if chave in vistos:
            avisos.append(f"O código {codigo} aparece mais de uma vez (linhas {vistos[chave]} e {r}): as quantidades "
                          "ficam em linhas separadas do mesmo pedido.")
        vistos.setdefault(chave, r)
        dados["itens"].append(it)
    if not dados["numero"]:
        erros.append("Não encontrei o número do pedido (\"Purchase order\") na planilha: preencha na prévia.")
    if not dados["data_pedido"]:
        erros.append("Não encontrei a data do pedido (\"Date\") na planilha: preencha na prévia.")
    if not dados["data_entrega"]:
        erros.append("Não encontrei a data de entrega (\"DELIVERY DATE\") na planilha: preencha na prévia.")
    elif dados["data_pedido"] and dados["data_entrega"] < dados["data_pedido"]:
        avisos.append("A data de entrega é anterior à data do pedido.")
    if not dados["termo_pagamento"]:
        avisos.append("O termo de pagamento (\"TERMS OF PAYMENT\") está vazio.")
    if not dados["itens"]:
        erros.append("O pedido não tem itens.")
    qtd = sum(i["quantidade"] or 0 for i in dados["itens"])
    total = sum((i["quantidade"] or 0) * (i["preco"] or 0) for i in dados["itens"])
    if dados["qtd_planilha"] is not None and abs(dados["qtd_planilha"] - qtd) > 0.001:
        avisos.append(f"A quantidade total da planilha ({dados['qtd_planilha']:g}) não bate com a soma dos itens ({qtd:g}).")
    if dados["total_planilha"] is not None and abs(dados["total_planilha"] - total) > 0.011:
        avisos.append(f"O valor total da planilha ({dados['total_planilha']:.2f}) não bate com a soma dos itens "
                      f"({total:.2f}).")
    return dados, avisos, erros


def alocar(linhas, embarques):
    """Consome o saldo dos pedidos do mais antigo para o mais novo.

    linhas: dicts com id, fornecedor_id, codigo (normalizado), quantidade, data_entrega, data_pedido, numero.
    embarques: dicts com invoice_id, item_id, fornecedor_id, codigo (normalizado), quantidade, data_invoice
               (data de assinatura), já na ordem em que os invoices foram feitos.
    Um embarque só consome pedidos com data do pedido igual ou anterior à data do invoice.
    Retorna (consumos, excedentes):
      consumos: [{linha_id, invoice_id, item_id, quantidade}]
      excedentes: [{invoice_id, item_id, codigo, quantidade}] (embarcado sem saldo de pedido)
    """
    saldo = {l["id"]: float(l["quantidade"] or 0) for l in linhas}
    fila = {}
    for l in sorted(linhas, key=lambda l: (l["data_entrega"] or "9999-12-31", str(l["numero"]), l["id"])):
        fila.setdefault((l["fornecedor_id"], l["codigo"]), []).append(l)
    consumos, excedentes = [], []
    for e in embarques:
        resta = float(e["quantidade"] or 0)
        if resta <= 0:
            continue
        for l in fila.get((e["fornecedor_id"], e["codigo"]), []):
            if resta <= TOLERANCIA_QTD:
                break
            if saldo[l["id"]] <= TOLERANCIA_QTD:
                continue
            if e.get("data_invoice") and l.get("data_pedido") and l["data_pedido"] > e["data_invoice"]:
                continue
            q = min(resta, saldo[l["id"]])
            saldo[l["id"]] -= q
            resta -= q
            consumos.append({"linha_id": l["id"], "invoice_id": e["invoice_id"], "item_id": e.get("item_id"),
                             "quantidade": q})
        if resta > TOLERANCIA_QTD:
            excedentes.append({"invoice_id": e["invoice_id"], "item_id": e.get("item_id"), "codigo": e["codigo"],
                               "quantidade": resta})
    return consumos, excedentes


def ler_form(form):
    """v5.04: dados do pedido como ficaram na prévia (o usuário pode ajustar o que veio da planilha)."""
    dados = {"numero": (form.get("numero") or "").strip(), "data_pedido": _data(form.get("data_pedido")),
             "termo_pagamento": " ".join((form.get("termo_pagamento") or "").split()),
             "incoterm": " ".join((form.get("incoterm") or "").split()),
             "data_entrega": _data(form.get("data_entrega")), "itens": []}
    campos = [form.getlist(c) for c in ("item_codigo", "item_codforn", "item_desc", "item_qtd", "item_preco")]
    for n, (cod, codf, desc, qtd, preco) in enumerate(zip(*campos), 1):
        if not any((x or "").strip() for x in (cod, codf, desc, qtd, preco)):
            continue  # linha apagada / vazia
        dados["itens"].append({"codigo": cod.strip(), "codigo_fornecedor": codf.strip() or None,
                               "descricao": " ".join(desc.split()), "quantidade": _num(qtd), "preco": _num(preco),
                               "linha": n})
    return dados


def validar(dados):
    """Erros que impedem publicar o pedido (depois dos ajustes da prévia)."""
    erros = []
    if not dados["numero"]:
        erros.append("Informe o número do pedido.")
    if not dados["data_pedido"]:
        erros.append("Informe a data do pedido.")
    if not dados["data_entrega"]:
        erros.append("Informe a data de entrega.")
    if not dados["itens"]:
        erros.append("O pedido não tem itens.")
    for n, it in enumerate(dados["itens"], 1):
        nome = it["codigo"] or f"item {n}"
        if not it["codigo"]:
            erros.append(f"Item {n}: informe o código Quinelato.")
        if it["quantidade"] is None or it["quantidade"] <= 0:
            erros.append(f"{nome}: quantidade vazia ou zero.")
        if it["preco"] is None or it["preco"] <= 0:
            erros.append(f"{nome}: preço unitário vazio ou zero.")
    return erros


# ---------------------------------------------------------------------------
# v5.17: extrato de pedidos do MEGA (Gd_Relatorio.xls) e matriz pedido × item
# ---------------------------------------------------------------------------
COLUNAS_MEGA = {
    "pedido": "pedido", "emissao": "emissao", "cod for": "cod_for", "fornecedor": "fornecedor", "seq": "seq",
    "cod item": "cod_item", "alternativo": "codigo", "descricao": "descricao", "qtde": "qtde", "recebido": "recebido",
    "saldo receber": "saldo", "dt programada": "dt_programada", "processo import.": "processo",
    "processo import": "processo",
}
OBRIGATORIAS_MEGA = ("pedido", "fornecedor", "codigo", "saldo", "dt_programada")


def _norm_cab(t):
    return _norm(str(t or "").replace("_", " "))


def _planilha_linhas(conteudo):
    """Linhas (listas de valores) da primeira aba: .xls antigo (xlrd) ou .xlsx (openpyxl). Datas viram date."""
    if conteudo[:4] == b"\xd0\xcf\x11\xe0":  # .xls (formato binário antigo do Excel, como o MEGA exporta)
        import xlrd
        wb = xlrd.open_workbook(file_contents=conteudo)
        ws = wb.sheet_by_index(0)
        linhas = []
        for r in range(ws.nrows):
            lin = []
            for c in range(ws.ncols):
                cel = ws.cell(r, c)
                if cel.ctype == xlrd.XL_CELL_DATE:
                    lin.append(xlrd.xldate_as_datetime(cel.value, wb.datemode).date())
                else:
                    lin.append(cel.value)
            linhas.append(lin)
        return linhas
    import io
    wb = openpyxl.load_workbook(io.BytesIO(conteudo), data_only=True, read_only=True)
    return [list(r) for r in wb.worksheets[0].iter_rows(values_only=True)]


def _data_mega(v, coluna_data):
    """Data do MEGA: no .xls a coluna pode vir como número de série do Excel (ex.: 45880)."""
    if isinstance(v, (int, float)) and not isinstance(v, bool) and coluna_data and 20000 < v < 80000:
        return (date(1899, 12, 30) + timedelta(days=int(v))).isoformat()
    return _data(v)


def ler_extrato_mega(conteudo):
    """Lê o extrato de pedidos do MEGA. Retorna (linhas, erros). Cada linha é uma parcela (pedido + SEQ + data
    programada) com quantidade, recebido, saldo a receber e o processo de importação (se já embarcou)."""
    tabela = _planilha_linhas(conteudo)
    cab_i, cols = None, {}
    for i, lin in enumerate(tabela[:15]):
        mapa = {}
        for j, v in enumerate(lin):
            n = _norm_cab(v)
            if n in COLUNAS_MEGA and COLUNAS_MEGA[n] not in mapa:
                mapa[COLUNAS_MEGA[n]] = j
        if all(k in mapa for k in OBRIGATORIAS_MEGA):
            cab_i, cols = i, mapa
            break
    if cab_i is None:
        return [], ["Não encontrei o cabeçalho do extrato do MEGA (colunas PEDIDO, FORNECEDOR, ALTERNATIVO, "
                    "SALDO_RECEBER e DT_PROGRAMADA)."]
    linhas, erros = [], []
    for n, lin in enumerate(tabela[cab_i + 1:], start=cab_i + 2):
        val = {k: (lin[j] if j < len(lin) else None) for k, j in cols.items()}
        pedido = _texto(val.get("pedido"))
        if not pedido:
            continue
        saldo = _num(val.get("saldo"))
        qtde, receb = _num(val.get("qtde")), _num(val.get("recebido"))
        if saldo is None:
            erros.append(f"Linha {n} (pedido {pedido}): saldo a receber vazio.")
            continue
        linhas.append({
            "pedido": pedido, "emissao": _data_mega(val.get("emissao"), True),
            "cod_for": _texto(val.get("cod_for")) or None, "fornecedor": " ".join(_texto(val.get("fornecedor")).split()),
            "seq": int(_num(val.get("seq")) or 0), "cod_item": _texto(val.get("cod_item")) or None,
            "codigo": _texto(val.get("codigo")), "descricao": " ".join(_texto(val.get("descricao")).split()),
            "qtde": qtde, "recebido": receb, "saldo": saldo,
            "dt_programada": _data_mega(val.get("dt_programada"), True),
            "processo": _texto(val.get("processo")) or None,
        })
    if not linhas:
        erros.append("O extrato não tem linhas de pedido.")
    return linhas, erros


def _num_pedido(numero):
    try:
        return (0, float(str(numero).replace(",", ".")), str(numero))
    except ValueError:
        return (1, 0.0, str(numero))


def ordenar_pedidos(numeros, data_inicial):
    """Do mais atrasado (data inicial mais antiga) à esquerda para o mais recente; sem data cadastrada, depois,
    pelo número do pedido em ordem crescente."""
    com = sorted((n for n in numeros if data_inicial.get(n)), key=lambda n: (data_inicial[n], _num_pedido(n)))
    sem = sorted((n for n in numeros if not data_inicial.get(n)), key=_num_pedido)
    return com + sem


def montar_matriz(celulas, data_inicial, transito=False):
    """Matriz pedido (colunas) × código (linhas) da quantidade em aberto.

    celulas: dicts {pedido, codigo, descricao, aberto, transito, detalhe} — 'aberto' = saldo ainda não embarcado,
             'transito' = saldo já atribuído a um processo de importação (embarcado, ainda não recebido).
    transito=True soma também o que está em trânsito.
    """
    valor = {}
    desc, det = {}, {}
    for c in celulas:
        q = (c["aberto"] or 0) + ((c["transito"] or 0) if transito else 0)
        if q <= TOLERANCIA_QTD:
            continue
        k = (c["pedido"], c["codigo"])
        valor[k] = valor.get(k, 0) + q
        desc.setdefault(c["codigo"], c.get("descricao") or "")
        if c.get("detalhe"):
            det.setdefault(k, []).extend(c["detalhe"])
    pedidos = ordenar_pedidos({p for p, _c in valor}, data_inicial)
    codigos = sorted({c for _p, c in valor})
    tot_ped = {p: 0 for p in pedidos}
    linhas = []
    for cod in codigos:
        cel = [valor.get((p, cod)) for p in pedidos]
        for p, v in zip(pedidos, cel):
            tot_ped[p] += v or 0
        linhas.append({"codigo": cod, "descricao": desc[cod], "celulas": cel,
                       "detalhes": [det.get((p, cod), []) for p in pedidos], "total": sum(v or 0 for v in cel)})
    return {"pedidos": [{"numero": p, "data_inicial": data_inicial.get(p), "total": tot_ped[p]} for p in pedidos],
            "linhas": linhas, "total": sum(tot_ped.values())}


def matriz_xlsx(m, titulo):
    """Excel da matriz no mesmo layout da tela (pedido e data inicial no topo, totais por pedido, item e geral)."""
    import io
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Matriz de pedidos"
    azul, cinza = PatternFill("solid", fgColor="327FEF"), PatternFill("solid", fgColor="EEF1F6")
    branco, negrito = Font(bold=True, color="FFFFFF"), Font(bold=True)
    ws.cell(1, 1, titulo).font = Font(bold=True, size=13)
    ws.cell(3, 1, "Código").font = branco
    ws.cell(3, 2, "Descrição").font = branco
    ws.cell(4, 1, "Data inicial de entrega").font = negrito
    n = len(m["pedidos"])
    for j, p in enumerate(m["pedidos"], start=3):
        ws.cell(3, j, p["numero"]).font = branco
        c = ws.cell(4, j, date.fromisoformat(p["data_inicial"]) if p["data_inicial"] else "—")
        c.number_format = "DD/MM/YYYY"
        c.font = negrito
        c.alignment = Alignment(horizontal="center")
    ws.cell(3, n + 3, "Total do item").font = branco
    for j in range(1, n + 4):
        ws.cell(3, j).fill = azul
        ws.cell(4, j).fill = cinza
    for i, l in enumerate(m["linhas"], start=5):
        ws.cell(i, 1, l["codigo"])
        ws.cell(i, 2, l["descricao"])
        for j, v in enumerate(l["celulas"], start=3):
            if v:
                ws.cell(i, j, v)
        ws.cell(i, n + 3, l["total"]).font = negrito
    fim = 5 + len(m["linhas"])
    ws.cell(fim, 1, "Total do pedido").font = negrito
    for j, p in enumerate(m["pedidos"], start=3):
        ws.cell(fim, j, p["total"]).font = negrito
    ws.cell(fim, n + 3, m["total"]).font = negrito
    for j in range(1, n + 4):
        ws.cell(fim, j).fill = cinza
    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 40
    for j in range(3, n + 4):
        ws.column_dimensions[get_column_letter(j)].width = 11
    ws.freeze_panes = "C5"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
