"""Relatórios de qualidade por item (v4.91): regras puras, sem banco.

- Contagem das peças do item por categoria e por defeito do catálogo (a partir dos eventos do MEGA, com a categoria e
  a falha ORIGINAIS: as reclassificações do desconto não mudam o relatório de qualidade, e vice-versa).
- Defeitos ocultados pela Engenharia de Processos saem do relatório; a peça cujos defeitos foram todos ocultados conta
  como aprovada (A) para o fornecedor.
- Semelhança de nomes de defeito (para evitar nomes repetidos no catálogo).
- Redução das fotos e PDF do relatório (inteiro em inglês).
"""
import io
import os
import re
import unicodedata

import inspecoes as insp

CATEGORIAS = ["A", "B", "C", "D"]
SIGNIFICADO = {"A": "Approved", "B": "Minor rework", "C": "Major rework", "D": "Scrap"}
LIMITE_CD = 0.40  # v5.73: C + D de 40% ou mais: o relatório pede a causa raiz/solução ao fornecedor (o limite não aparece no relatório)
COTAS = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "Hardness"]

# situação do relatório de cada item
AGUARDANDO = "Aguardando dados"
PREPARACAO = "Em preparação (CQR)"
DEVOLVIDO = "Devolvido ao CQR"
PENDENTE = "Pendente de aprovação"
DESATUALIZADO = "Desatualizado"  # até a v5.53 (dados mudados depois da aprovação: agora volta a "Pendente de aprovação")
APROVADO = "Aprovado (aguardando envio)"
ENVIADO = "Enviado"
SEM_RELATORIO = "Sem relatório (100% A)"
SEM_INSPECAO = "Sem relatório (sem inspeção)"  # v5.70: item desmarcado na tela do invoice
SEM_DESCONTO = "Sem relatório (fornecedor sem desconto)"  # v5.11
# v5.54: fluxo 1) o CQR monta e envia para aprovação, 2) a Engenharia de Processos aprova ou devolve, 3) enviado ao fornecedor
ORDEM_SITUACOES = [PREPARACAO, DEVOLVIDO, PENDENTE, AGUARDANDO, APROVADO, ENVIADO, SEM_RELATORIO, SEM_DESCONTO, SEM_INSPECAO, DESATUALIZADO]
CLASSE_SITUACAO = {PENDENTE: "q-pendente", DESATUALIZADO: "q-pendente", PREPARACAO: "q-preparo", DEVOLVIDO: "q-preparo",
                   AGUARDANDO: "q-espera", APROVADO: "q-ok", ENVIADO: "q-enviado", SEM_RELATORIO: "q-nada", SEM_DESCONTO: "q-nada", SEM_INSPECAO: "q-nada"}
PRAZO_INSPECAO_DIAS = 60  # v5.64: prazo da inspeção a partir da data real de chegada na fábrica
FALTA_MEDICAO = "Relatório de medição"
FALTA_INSPECAO = "Inspeção de recebimento (Agregador MEGA)"
# v5.90: só parte da quantidade do invoice foi inspecionada (o MEGA pode dividir o lote em blocos)
FALTA_INSPECAO_PARCIAL = "Inspeção de recebimento incompleta"
ROTULO_FALTA = {FALTA_MEDICAO: "medição", FALTA_INSPECAO: "inspeção de receb.", FALTA_INSPECAO_PARCIAL: "inspeção incompleta"}
ROTULO_FALTA_LISTA = {FALTA_MEDICAO: "sem medição", FALTA_INSPECAO: "sem inspeção de recebimento",
                      FALTA_INSPECAO_PARCIAL: "com inspeção incompleta"}


def norm_produto(p):
    return re.sub(r"\s+", " ", str(p or "")).strip().upper()


def chave(texto):
    return insp.chave_termo(texto)


# ---------------------------------------------------------------------------
# v5.92: termos com várias cotas ("CORRIGIR COTA C, D, F") viram um defeito por cota ("CORRIGIR COTA C", "… D", "… F"),
# para cada foto ir à cota certa. A tradução vem do glossário: a do termo da cota sozinha, se existir, senão a do termo
# com várias cotas ("Correct dimension C, D, F" → "Correct dimension C").
# ---------------------------------------------------------------------------
_SEP_COTAS = r"\s*(?:,|\bE\b|&|\bAND\b)\s*"
RE_COTAS_PT = re.compile(r"^(.*\bCOTA)S?\s+([A-Z0-9]{1,3}(?:" + _SEP_COTAS + r"[A-Z0-9]{1,3})+)$")
RE_COTA_PT = re.compile(r"^(.*\bCOTA)S?\s+([A-Z0-9]{1,3})$")
RE_COTA_MEIO = re.compile(r"^(.*\bCOTA) ([A-K]) (\S.*)$")  # v6.07: "COTA F REFUGADA" (texto depois da letra)
RE_COTAS_EN = re.compile(r"^(.*?)\s+([A-Z0-9]{1,3}(?:" + _SEP_COTAS + r"[A-Z0-9]{1,3})*)$", re.I)


def _letras(txt):
    return [x for x in re.split(_SEP_COTAS, txt.upper()) if x]


def termos(comentario):
    """Como inspecoes.termos, mas com um termo por cota."""
    saida = []
    for texto, k in insp.termos(comentario):
        m = RE_COTAS_PT.match(k)
        if not m:
            saida.append((texto, k))
            continue
        for L in _letras(m.group(2)):
            novo = f"{m.group(1)} {L}"
            saida.append((novo, insp.chave_termo(novo)))
    return saida


class GlossarioQualidade(dict):
    """Glossário dos relatórios de qualidade: acha a tradução da cota sozinha a partir do termo com várias cotas."""
    def __init__(self, base):
        super().__init__(base)
        self.prefixos = {}  # "CORRIGIR COTA" -> "Correct dimension"
        self.meios = {}  # v6.07: ("COTA", "REFUGADA") -> ("Dimension ", " out of spec")
        for k, en in base.items():
            m = RE_COTA_MEIO.match(k)
            partes = re.split(rf"\b{m.group(2)}\b", str(en or "").strip()) if m else []
            if len(partes) == 2:
                self.meios.setdefault((m.group(1), m.group(3)), partes)
            m = RE_COTAS_PT.match(k) or RE_COTA_PT.match(k)
            n = RE_COTAS_EN.match(str(en or "").strip())
            if m and n and _letras(n.group(2)) == _letras(m.group(2)):
                self.prefixos.setdefault(m.group(1), n.group(1))

    def get(self, k, padrao=None):
        v = dict.get(self, k)
        if v:
            return v
        m = RE_COTA_PT.match(k or "")
        if m and m.group(1) in self.prefixos:
            return f"{self.prefixos[m.group(1)]} {m.group(2)}"
        m = RE_COTA_MEIO.match(k or "")
        if m and (m.group(1), m.group(3)) in self.meios:
            antes, depois = self.meios[(m.group(1), m.group(3))]
            return f"{antes}{m.group(2)}{depois}"
        return padrao

    def __getitem__(self, k):
        v = self.get(k)
        if v is None:
            raise KeyError(k)
        return v

    def __contains__(self, k):
        return self.get(k) is not None


# ---------------------------------------------------------------------------
# Contagem
# ---------------------------------------------------------------------------
def contar(eventos, ocultos=()):
    """eventos: [{categoria, quantidade, comentario}] (categoria e falha atuais da base, com as reclassificações).
    Cada defeito é um termo da falha do MEGA (chave normalizada, a mesma do glossário de tradução).
    ocultos: chaves que não vão ao fornecedor. Devolve {inspecionado, qtd{A..D}, defeitos{chave: {B, C, D}},
    textos{chave: texto original}, sem_defeito{B, C, D}, ocultas (peças que viraram A por ocultação)}."""
    ocultos = set(ocultos)
    qtd = {c: 0 for c in CATEGORIAS}
    defeitos, textos, sem_defeito = {}, {}, {c: 0 for c in "BCD"}
    conjuntos = {}  # v5.71: peças por conjunto de defeitos encontrados juntos (chaves em ordem) → {B, C, D}
    ocultas = 0
    total = 0
    for e in eventos:
        q = e.get("quantidade") or 0
        cat = e.get("categoria")
        if cat not in CATEGORIAS:
            continue
        total += q
        if cat == "A":
            qtd["A"] += q
            continue
        ids = set()
        em_ordem = []  # v5.71: ordem em que a falha foi escrita no MEGA (para o conjunto de defeitos)
        for texto, k in termos(e.get("comentario")):
            if k not in insp.SEM_DEFEITO:
                ids.add(k)
                textos.setdefault(k, texto)
                if k not in em_ordem:
                    em_ordem.append(k)
        visiveis = ids - ocultos
        if ids and not visiveis:
            qtd["A"] += q
            ocultas += q
            continue
        qtd[cat] += q
        if not ids:
            sem_defeito[cat] += q
        for d in visiveis:
            defeitos.setdefault(d, {c: 0 for c in "BCD"})[cat] += q
        cj = conjuntos.setdefault(tuple(sorted(visiveis)), {c: 0 for c in "BCD"} | {"ordem": [k for k in em_ordem if k in visiveis]})
        cj[cat] += q
    return {"inspecionado": total, "qtd": qtd, "defeitos": defeitos, "textos": textos, "sem_defeito": sem_defeito,
            "ocultas": ocultas, "conjuntos": conjuntos}


def termos_do_item(eventos):
    """{chave: texto} dos termos das peças B/C/D do item (inclusive os ocultados)."""
    out = {}
    for e in eventos:
        if e.get("categoria") in ("B", "C", "D"):
            for texto, k in termos(e.get("comentario")):
                if k not in insp.SEM_DEFEITO:
                    out.setdefault(k, texto)
    return out


def medicao_fora(m):
    """True se o valor encontrado sai da faixa especificada (só compara o que foi informado)."""
    emin, emax, fmin, fmax = m["esp_min"], m["esp_max"], m["enc_min"], m["enc_max"]
    if m.get("fora"):
        return True
    achados = [v for v in (fmin, fmax) if v is not None]
    if emin is not None and any(v < emin for v in achados):
        return True
    if emax is not None and any(v > emax for v in achados):
        return True
    return False


def pct_fora(m):
    """Texto da % de peças fora da especificação na cota ("—" sem os dados peça a peça)."""
    if m.get("fora") is None or not m.get("medidas"):
        return None
    return m["fora"] / m["medidas"]


def pede_solucao(qtd, inspecionado):
    return bool(inspecionado) and (qtd["C"] + qtd["D"]) / inspecionado >= LIMITE_CD - 1e-12


# ---------------------------------------------------------------------------
# Medições: PDF "RCQ 43 - Registro de Inspeção" do MEGA (um por lote/sequência; um item pode ter vários)
# ---------------------------------------------------------------------------
_NUM = re.compile(r"-?\d{1,3}(?:\.\d{3})+(?:,\d+)?|-?\d+(?:,\d+)?")
COTAS_PDF = list("abcdefghijk")


def _num_br(s):
    return float(s.replace(".", "").replace(",", "."))


LEITURA_RCQ = 3  # v5.50: leitura mais robusta e com o motivo quando não lê as peças; v5.46: versão da leitura (2 = também os valores de cada peça, para a % fora por cota)


def _fragmentos(leitor):
    """[(página, y, x, texto)] de cada trecho de texto do PDF, com a posição na página."""
    out = []
    for n, pag in enumerate(leitor.pages):
        def visitor(texto, cm, tm, _fd, _fs, n=n):
            if texto and texto.strip():
                x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
                y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
                out.append((n, y, x, texto.strip()))
        pag.extract_text(visitor_text=visitor)
    return out


_NUM_PECA = re.compile(r"(?<![\w,.])-?\d{1,3}(?:\.\d{3})+(?:,\d+)?(?![\w,])|(?<![\w,.])-?\d+(?:,\d+)?(?![\w,.])")


def _pecas_posicao(frag, medidas):
    """Estratégia 1: posição de cada trecho de texto na página (colunas pelos títulos a … k e Dureza)."""
    colx = {}
    for _n, _y, x, t in frag:  # títulos das colunas: a b c … k (separados ou num trecho só)
        partes = t.split()
        if partes and all(p_ in COTAS_PDF for p_ in partes):
            if len(partes) == 1:
                colx.setdefault(partes[0].upper(), x)
    tol = [(x, t) for _n, _y, x, t in frag if re.fullmatch(r"\d+(?:,\d+)?", t)]
    dur = [x for _n, _y, x, t in frag if t.strip().lower().startswith("dureza")]
    if dur:
        colx["Hardness"] = dur[0]
    elif "K" in colx and tol:  # sem o título: valor isolado à direita da coluna k (linha de tolerância)
        direita = [x for x, _t in tol if x > colx["K"] + 10]
        if direita:
            colx["Hardness"] = min(direita)
    falta = [c for c in medidas if c not in colx]
    if falta:
        return None, "colunas não encontradas no PDF (" + ", ".join(falta) + ")"
    pos = sorted(((c, colx[c]) for c in medidas), key=lambda p_: p_[1])
    linhas = {}
    for n, y, x, t in frag:  # agrupa por linha (mesma página, y a menos de 1,5 pt)
        chave = next((k for k in linhas if k[0] == n and abs(k[1] - y) < 1.5), (n, y))
        linhas.setdefault(chave, []).append((x, t))
    valores = {c: [] for c in medidas}
    n_linhas = 0
    for chave in sorted(linhas, key=lambda k: (k[0], -k[1])):
        trechos = sorted(linhas[chave])
        if not trechos:
            continue
        x0, t0 = trechos[0]
        m = re.match(r"(\d{1,4})(\s+.*)?$", t0)
        if not m or x0 > pos[0][1] - 10:
            continue  # não é linha de peça (o número da peça fica à esquerda da primeira cota)
        if m.group(2):  # número da peça e valores no mesmo trecho
            trechos[0] = (x0 + 12, m.group(2).strip())
        else:
            trechos = trechos[1:]
        lidos = {}
        for x, t in trechos:
            nums = [_num_br(v) for v in _NUM_PECA.findall(t)]
            if not nums:
                continue
            i = min(range(len(pos)), key=lambda k: abs(pos[k][1] - x))
            if x < pos[i][1] - 40 and i > 0 and abs(pos[i - 1][1] - x) < 60:
                i -= 1
            for v in nums:
                if i >= len(pos):
                    break
                lidos[pos[i][0]] = v
                i += 1
        if lidos:
            n_linhas += 1
        for c, v in lidos.items():
            valores[c].append(v)
    if not n_linhas:
        return None, "linhas das peças não encontradas"
    return valores, None


def _pecas_texto(layout, medidas):
    """Estratégia 2: texto do PDF linha a linha, entre a primeira tolerância e o último "Máximo" (resumo do encontrado;
    vale também com várias páginas). Só linhas de peça com um valor para cada cota medida, na ordem (ou sem a dureza)."""
    linhas = [x.strip() for x in layout.splitlines()]
    ini = next((k for k, x in enumerate(linhas) if re.match(r"M[íi]nimo\b", x)), None)
    fim = max((k for k, x in enumerate(linhas) if re.match(r"M[áa]ximo\b", x)), default=None)
    if ini is None or fim is None or fim <= ini:
        return None, "linhas das peças não encontradas"
    valores = {c: [] for c in medidas}
    for s_ in linhas[ini + 1:fim]:
        m = re.match(r"(\d{1,4})\s+(.*)$", s_)
        if not m:
            continue
        nums = [_num_br(v) for v in _NUM_PECA.findall(m.group(2))]
        if len(nums) == len(medidas):
            for c, v in zip(medidas, nums):
                valores[c].append(v)
        elif len(nums) == len(medidas) - 1 and medidas[-1] == "Hardness":
            for c, v in zip(medidas[:-1], nums):  # dureza medida só em algumas peças (amostra)
                valores[c].append(v)
    return (valores, None) if any(valores.values()) else (None, "linhas das peças não encontradas")


def _ler_pecas(leitor, layout, cotas):
    """Valores de cada peça por cota, conferidos cota a cota com o resumo do PDF (menor e maior têm que bater).
    Devolve ({cota: [valores]} só das cotas conferidas, motivo das que ficaram de fora ou None)."""
    medidas = list(cotas)

    def confere(vals, c):
        v = cotas[c]
        return bool(vals and vals.get(c)) and abs(min(vals[c]) - (v["enc_min"] or 0)) < 0.006 \
            and abs(max(vals[c]) - (v["enc_max"] or 0)) < 0.006
    try:
        pos, motivo1 = _pecas_posicao(_fragmentos(leitor), medidas)
    except Exception as e:  # noqa: BLE001 — qualquer formato inesperado só deixa a leitura por peça de fora
        pos, motivo1 = None, f"erro na leitura por posição ({type(e).__name__})"
    try:
        txt, motivo2 = _pecas_texto(layout, medidas)
    except Exception as e:  # noqa: BLE001
        txt, motivo2 = None, f"erro na leitura do texto ({type(e).__name__})"
    saida, faltam = {}, []
    for c in medidas:
        if confere(pos, c):
            saida[c] = pos[c]
        elif confere(txt, c):
            saida[c] = txt[c]
        else:
            faltam.append(c)
    motivo = None
    if faltam:
        detalhe = motivo1 or motivo2 or "o menor e o maior valor das peças não batem com o resumo do PDF"
        motivo = f"valores peça a peça não lidos para {', '.join('Dureza' if c == 'Hardness' else c for c in faltam)}: {detalhe}"
    return saida, motivo


def ler_rcq(conteudo):
    """Lê o PDF RCQ 43. Devolve {codigo, descricao, fatura, lote, sequencia, qtd, amostra, data,
    cotas{cota: {esp_min, esp_max, enc_min, enc_max}}}. ValueError com o motivo se não for o formato esperado.
    Usa as linhas de resumo do PDF: Máximo/Mínimo da tolerância (primeiras) e Máximo/Mínimo encontrados (últimas);
    0,00 = cota sem especificação ou não medida. A 12ª coluna numérica é a dureza."""
    import logging
    import pypdf
    logging.getLogger("pypdf").setLevel(logging.ERROR)  # avisos de texto girado (títulos das colunas) não interessam
    try:
        leitor = pypdf.PdfReader(io.BytesIO(conteudo))
        simples = "\n".join(p.extract_text() or "" for p in leitor.pages)
        layout = "\n".join(p.extract_text(extraction_mode="layout") or "" for p in leitor.pages)
    except Exception:
        raise ValueError("não consegui ler o PDF")
    if "Registro de Inspe" not in simples:
        raise ValueError("não é um RCQ 43 - Registro de Inspeção")

    def campo(rotulo):
        m = re.search(rotulo + r"\s*:\s*(.+)", simples)
        return m.group(1).strip() if m else ""
    cod = campo(r"C[óo]digo")
    codigo, _, descricao = cod.partition(" ")
    qtd = re.search(r"Qtd\.?\s*Inspecionada\s*:\s*([\d.,]+)", simples)
    seq = re.search(r"Sequ[êe]ncia\s*:\s*(\d+)", simples) or re.search(r"Sequ[êe]ncia\s*:\s*(\d+)", layout)
    data = re.search(r"Data\s*:\s*(\d{2})/(\d{2})/(\d{4})", simples)
    maximos, minimos = [], []
    for linha in layout.splitlines():
        s = linha.strip()
        m = re.match(r"M[áa]ximo\b(.*)", s)
        if m:
            maximos.append([_num_br(x) for x in _NUM.findall(m.group(1))])
        m = re.match(r"M[íi]nimo\b(.*)", s)
        if m:
            minimos.append([_num_br(x) for x in _NUM.findall(m.group(1))])
    if not codigo or len(maximos) < 2 or len(minimos) < 2:
        raise ValueError("não encontrei o código do item e as linhas de máximo e mínimo (tolerância e encontrados)")
    esp_max, esp_min, enc_max, enc_min = maximos[0], minimos[0], maximos[-1], minimos[-1]
    cotas = {}
    for i, rot in enumerate(COTAS_PDF + ["dureza"]):
        def v(lst):
            return lst[i] if i < len(lst) else None
        emin, emax, fmin, fmax = v(esp_min), v(esp_max), v(enc_min), v(enc_max)
        if not emin and not emax:
            emin = emax = None
        if not fmin and not fmax:
            fmin = fmax = None
        if fmin is None and fmax is None:
            continue
        cotas["Hardness" if rot == "dureza" else rot.upper()] = {"esp_min": emin, "esp_max": emax, "enc_min": fmin, "enc_max": fmax}
    # v5.46/5.50: valores peça a peça, conferidos cota a cota com o resumo (menor e maior têm que bater)
    pecas, motivo_pecas = _ler_pecas(leitor, layout, cotas)
    for c, v in cotas.items():
        if c in pecas:
            v["valores"] = pecas[c]
    return {"leitura": LEITURA_RCQ, "motivo_pecas": motivo_pecas, "codigo": codigo.strip(), "descricao": descricao.strip(), "fatura": campo("Fatura"), "lote": campo("Lote").split()[0] if campo("Lote") else "",
            "sequencia": seq.group(1) if seq else "", "qtd": _num_br(qtd.group(1)) if qtd else None,
            "amostra": campo("Amostra"), "data": f"{data.group(3)}-{data.group(2)}-{data.group(1)}" if data else None, "cotas": cotas}


def fora_da_faixa(v, emin, emax):
    return (emin is not None and v < emin - 1e-9) or (emax is not None and v > emax + 1e-9)


CAMPOS_AJUSTE = ("esp_min", "esp_max")  # v5.50: só a faixa especificada é editável; o resto vem das peças medidas


def agregar_medicoes(relatorios, ajustes=None):
    """relatorios: [dict de ler_rcq]. Linhas na ordem A..K, Hardness com a especificação e o menor/maior valor encontrado
    em todos os relatórios; quantidade medida = soma das quantidades inspecionadas. Devolve (linhas, qtd, avisos).
    v5.46: por cota, peças medidas e peças fora da especificação (valores peça a peça de todos os relatórios; "—" se algum
    relatório não tem os valores) e os ajustes manuais {cota: {campo: valor}} por cima do que veio dos PDFs."""
    linhas, avisos = [], []
    ajustes = ajustes or {}
    for cota in COTAS:
        vals = [r["cotas"][cota] for r in relatorios if cota in r["cotas"]]
        if not vals:
            continue
        specs = {(v["esp_min"], v["esp_max"]) for v in vals if v["esp_min"] is not None or v["esp_max"] is not None}
        if len(specs) > 1:
            avisos.append(f"Cota {cota}: especificação diferente entre os relatórios ({', '.join(f'{a:g}–{b:g}' for a, b in sorted(specs, key=str) if a is not None and b is not None)}); usada a do primeiro")
        esp = next(((v["esp_min"], v["esp_max"]) for v in vals if v["esp_min"] is not None or v["esp_max"] is not None),
                   (None, None))
        mins = [v["enc_min"] for v in vals if v["enc_min"] is not None]
        maxs = [v["enc_max"] for v in vals if v["enc_max"] is not None]
        lin = {"cota": cota, "esp_min": esp[0], "esp_max": esp[1], "enc_min": min(mins) if mins else None,
               "enc_max": max(maxs) if maxs else None, "fora": None, "medidas": None}
        auto = dict(lin)
        aj = {k: v for k, v in (ajustes.get(cota) or {}).items() if k in CAMPOS_AJUSTE and v is not None}
        lin.update(aj)
        if all(v.get("valores") for v in vals):  # peça a peça, comparado com a especificação em uso (ajustada ou não)
            todos = [x for v in vals for x in v["valores"]]
            lin["medidas"] = auto["medidas"] = len(todos)
            lin["fora"] = sum(1 for x in todos if fora_da_faixa(x, lin["esp_min"], lin["esp_max"]))
            auto["fora"] = sum(1 for x in todos if fora_da_faixa(x, auto["esp_min"], auto["esp_max"]))
        lin["ajustados"] = sorted(aj)
        lin["auto"] = auto
        linhas.append(lin)
    linhas.sort(key=lambda x: COTAS.index(x["cota"]))
    qtds = [r["qtd"] for r in relatorios if r.get("qtd")]
    return linhas, (sum(qtds) if qtds else None), avisos


# ---------------------------------------------------------------------------
# Fotos
# ---------------------------------------------------------------------------
EXTENSOES_FOTO = {"jpg", "jpeg", "png", "webp"}


def reduzir_foto(conteudo, lado=1600, qualidade=82):
    """JPEG com no máximo `lado` px no maior lado, girado conforme o EXIF. Sem Pillow, devolve o original."""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return conteudo, None
    im = Image.open(io.BytesIO(conteudo))
    im = ImageOps.exif_transpose(im)
    if im.mode not in ("RGB", "L"):
        fundo = Image.new("RGB", im.size, "white")
        fundo.paste(im, mask=im.convert("RGBA").split()[-1])
        im = fundo
    im.thumbnail((lado, lado))
    saida = io.BytesIO()
    im.convert("RGB").save(saida, "JPEG", quality=qualidade, optimize=True)
    return saida.getvalue(), "jpg"


# ---------------------------------------------------------------------------
# PDF (inteiro em inglês)
# ---------------------------------------------------------------------------
def _en(v, casas=1):
    return f"{v:,.{casas}f}"


def _q(v):
    return f"{v:,.0f}" if float(v).is_integer() else f"{v:,.2f}"


def _med(v):
    return "—" if v is None else f"{v:g}"


HISTORICO_LOTES = 6  # lote atual + os 5 anteriores (o resto não entra no relatório)
AZUL_TENDENCIA = "#1F5FD6"


def tendencia(valores):
    """Reta dos mínimos quadrados (a, b) de y = a + b·i (i = 0, 1, …) e o desvio padrão dos valores."""
    n = len(valores)
    mx = (n - 1) / 2
    my = sum(valores) / n
    sxx = sum((i - mx) ** 2 for i in range(n))
    b = sum((i - mx) * (v - my) for i, v in enumerate(valores)) / sxx if sxx else 0.0
    dp = (sum((v - my) ** 2 for v in valores) / (n - 1)) ** 0.5 if n > 1 else 0.0
    return my - b * mx, b, dp


def _esc(t):
    return str(t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _tabela_recorrencia(hist, defs, W, cor, muted, grid, navy, st, Paragraph, Table, TableStyle, Spacer, mm, colors):
    """v5.48: recorrência dos defeitos do lote atual nos lotes anteriores (até 5), em % das peças inspecionadas de cada lote.
    Colunas do mais antigo para o atual; "–" = defeito não encontrado no lote. Células coloridas pela intensidade."""
    defs = [x for x in defs if x.get("id")]
    lotes = [h for h in hist if len(h) > 3 and h[3]]
    if not defs or not lotes:
        return None
    cab = ["Defect"]
    for nome, _qq, atual, _r in lotes:
        inv, _, mes = nome.partition(" · ")
        cab.append(Paragraph(f"{'<b>' if atual else ''}{_esc(inv)}<br/>{_esc(mes)}{' (current)' if atual else ''}"
                             f"{'</b>' if atual else ''}", st["rec_cab"]))
    linhas = [cab]
    vals = []
    for x in defs:
        lin = [Paragraph(f"<b>{_esc(x['nome'])}</b>", st["c"])]
        vrow = []
        for _n, _qq, _a, r in lotes:
            insp_ = r.get("inspecionado") or 0
            pecas = (r.get("defeitos") or {}).get(x["id"], 0)
            pct = 100 * pecas / insp_ if insp_ else None
            vrow.append(pct)
            lin.append("—" if pct is None else ("–" if not pecas else f"{_en(pct)}%"))
        linhas.append(lin)
        vals.append(vrow)
    larg_col = min(25 * mm, (W - 38 * mm) / len(lotes))
    t = Table(linhas, colWidths=[W - larg_col * len(lotes)] + [larg_col] * len(lotes), repeatRows=1)
    est = [("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7.5), ("TEXTCOLOR", (0, 0), (-1, 0), muted),
           ("FONT", (1, 1), (-1, -1), "Helvetica", 8.5), ("LINEBELOW", (0, 0), (-1, 0), 0.6, navy),
           ("LINEBELOW", (0, 1), (-1, -1), 0.3, grid), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
           ("ALIGN", (1, 0), (-1, -1), "CENTER"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
           ("LINEBEFORE", (len(lotes), 0), (len(lotes), -1), 0.8, navy),
           ("LEFTPADDING", (1, 0), (-1, -1), 1), ("RIGHTPADDING", (1, 0), (-1, -1), 1)]
    maior = max([v for row in vals for v in row if v] or [1])
    base, forte = colors.HexColor("#FFFFFF"), colors.HexColor("#F2A0A0")
    for i, row in enumerate(vals, start=1):
        for j, v in enumerate(row, start=1):
            if v:
                f = 0.15 + 0.85 * min(1, v / maior)
                mix = colors.Color(base.red + (forte.red - base.red) * f, base.green + (forte.green - base.green) * f,
                                   base.blue + (forte.blue - base.blue) * f)
                est.append(("BACKGROUND", (j, i), (j, i), mix))
        est.append(("FONT", (len(lotes), i), (len(lotes), i), "Helvetica-Bold", 8.5))
    t.setStyle(TableStyle(est))
    nota = ("Recurrence of the defects found in this lot: percentage of the inspected parts of each lot with the defect "
            "(oldest lot on the left, current lot on the right; – = defect not found in the lot).")
    return [Spacer(1, 3 * mm), Paragraph("<b>Defect recurrence</b>", st["c"]), Spacer(1, 1.5 * mm), t, Spacer(1, 1.5 * mm),
            Paragraph(nota, st["nota"])]


def _grafico_colunas(hist, W, cor, muted, grid, st, Spacer, Paragraph, mm, colors, Drawing, Rect, String, Line, PolyLine, Circle):
    """v5.47: colunas verticais empilhadas (% A/B/C/D por lote) com a linha de tendência de A em azul."""
    azul = colors.HexColor(AZUL_TENDENCIA)
    h_area, base, esq = 52 * mm, 14.5 * mm, 10 * mm
    H = h_area + base + 9 * mm
    dr = Drawing(W, H)
    dr.hAlign = "CENTER"
    larg = W - esq
    for p in (0, 25, 50, 75, 100):  # grade e eixo em %
        y = base + h_area * p / 100
        dr.add(Line(esq, y, W, y, strokeColor=grid if p else muted, strokeWidth=0.4 if p else 0.7))
        dr.add(String(esq - 1.5 * mm, y - 1 * mm, f"{p}%", fontName="Helvetica", fontSize=6.5, fillColor=muted, textAnchor="end"))
    passo = larg / len(hist)
    cw = min(passo * 0.55, 22 * mm)
    pct_a, centros = [], []
    for i, (nome, qq, atual, *_r) in enumerate(hist):
        tot = sum(qq.values()) or 1
        cx = esq + passo * (i + 0.5)
        centros.append(cx)
        y = base
        for c in CATEGORIAS:
            hh = h_area * qq[c] / tot
            if hh > 0:
                dr.add(Rect(cx - cw / 2, y, cw, hh, fillColor=cor[c], strokeColor=colors.white, strokeWidth=0.5))
                if hh > 4 * mm:
                    dr.add(String(cx, y + hh / 2 - 1 * mm, _en(100 * qq[c] / tot), fontName="Helvetica", fontSize=6.5,
                                  fillColor=colors.white, textAnchor="middle"))
            y += hh
        pct_a.append(100 * qq["A"] / tot)
        inv, _, mes = nome.partition(" · ")
        fonte = "Helvetica-Bold" if atual else "Helvetica"
        dr.add(String(cx, base - 4 * mm, inv, fontName=fonte, fontSize=6.5, fillColor=colors.black if atual else muted, textAnchor="middle"))
        if mes:
            dr.add(String(cx, base - 7.5 * mm, mes, fontName=fonte, fontSize=6.5, fillColor=colors.black if atual else muted, textAnchor="middle"))
        # v5.52: quantidade total de peças do item no invoice (sem invoice no sistema: peças inspecionadas)
        extra = _r[0] if _r else {}
        qtd = extra.get("qtd_invoice") or extra.get("inspecionado") or sum(qq.values())
        dr.add(String(cx, base - (11 if mes else 7.5) * mm, f"{_q(qtd)} pcs", fontName=fonte, fontSize=6.5,
                      fillColor=colors.black if atual else muted, textAnchor="middle"))
    a, b, dp = tendencia(pct_a)
    y0, y1 = a, a + b * (len(hist) - 1)
    ya = lambda v: base + h_area * max(0, min(100, v)) / 100
    dr.add(Line(centros[0], ya(y0), centros[-1], ya(y1), strokeColor=azul, strokeWidth=1.6, strokeDashArray=[4, 2]))
    # legenda
    x = esq
    yl = H - 4 * mm
    for c, txt in zip(CATEGORIAS, ("A", "B", "C", "D")):
        dr.add(Rect(x, yl, 3 * mm, 3 * mm, fillColor=cor[c], strokeColor=None))
        dr.add(String(x + 4 * mm, yl + 0.6 * mm, txt, fontName="Helvetica", fontSize=7, fillColor=muted))
        x += 10 * mm
    dr.add(Line(x, yl + 1.5 * mm, x + 8 * mm, yl + 1.5 * mm, strokeColor=azul, strokeWidth=1.6, strokeDashArray=[4, 2]))
    dr.add(String(x + 10 * mm, yl + 0.6 * mm, "Trend of A", fontName="Helvetica", fontSize=7, fillColor=muted))
    sinal = "+" if b > 0.05 else ("" if b < -0.05 else "±")
    nota = (f"Trend of category A: <b>{sinal}{_en(b)} percentage points per lot</b> "
            f"({'improving' if b > 0.05 else 'worsening' if b < -0.05 else 'stable'}; trend line from {_en(y0)}% to {_en(y1)}%). "
            f"Variability of A (standard deviation between lots): <b>{_en(dp)} percentage points</b>.")
    return [Spacer(1, 3 * mm), dr, Spacer(1, 1.5 * mm), Paragraph(nota, st["nota"])]


def gerar_pdf(d, logo):
    """d: {codigo, descricao, fornecedor, invoice, inspecionado, qtd, defeitos[{nome, B, C, D, fotos[caminho]}],
    medicoes[{cota, esp_min, esp_max, enc_min, enc_max}], obs, historico[(rótulo, {A..D}, atual)], solucao}."""
    from reportlab.graphics.shapes import Circle, Drawing, Line, PolyLine, Rect, String
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    navy, blue, grid, light, muted = (colors.HexColor(x) for x in ("#0B2A5B", "#1F6FD6", "#D5DBE5", "#F3F6FA", "#5B6676"))
    cor = {"A": colors.HexColor("#2E9E5B"), "B": colors.HexColor("#E8B923"), "C": colors.HexColor("#EE7D22"),
           "D": colors.HexColor("#D23F3F")}
    st = {
        "t": ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=17, textColor=navy, alignment=2, leading=20),
        "st": ParagraphStyle("st", fontName="Helvetica", fontSize=9, textColor=muted, alignment=2),
        "h": ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=10.5, textColor=colors.white),
        "lbl": ParagraphStyle("lbl", fontName="Helvetica", fontSize=7.5, textColor=muted, leading=9),
        "val": ParagraphStyle("val", fontName="Helvetica-Bold", fontSize=9.5, leading=12),
        "c": ParagraphStyle("c", fontName="Helvetica", fontSize=8.5, leading=11),
        "prob": ParagraphStyle("prob", fontName="Helvetica", fontSize=7.8, leading=10.2),
        "nota": ParagraphStyle("nota", fontName="Helvetica-Oblique", fontSize=7.5, textColor=muted, leading=9.5),
        "rec_cab": ParagraphStyle("rec_cab", fontName="Helvetica", fontSize=6.3, textColor=muted, leading=8.2, alignment=1),
        "cap": ParagraphStyle("cap", fontName="Helvetica", fontSize=8, leading=10),
        "box": ParagraphStyle("box", fontName="Helvetica", fontSize=9, leading=12.5),
    }
    W = A4[0] - 30 * mm
    esc = lambda s: str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def titulo(txt):
        t = Table([[Paragraph(txt, st["h"])]], colWidths=[W])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), navy), ("LEFTPADDING", (0, 0), (-1, -1), 6),
                               ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5)]))
        return [Spacer(1, 7 * mm), t, Spacer(1, 3 * mm)]

    def barra(q, total, h=9 * mm):
        dr = Drawing(W, h)
        dr.hAlign = "CENTER"
        x = 0
        for c in CATEGORIAS:
            w = W * q[c] / total if total else 0
            if w <= 0:
                continue
            dr.add(Rect(x, 0, w, h, fillColor=cor[c], strokeColor=colors.white, strokeWidth=0.8))
            if w > 14 * mm:
                dr.add(String(x + w / 2, h / 2 - 3, f"{c} {_en(100 * q[c] / total)}%", fontName="Helvetica-Bold",
                              fontSize=8.5, fillColor=colors.white, textAnchor="middle"))
            x += w
        return dr

    E = []
    sec = 0

    def proxima():
        nonlocal sec
        sec += 1
        return sec

    lw = 48 * mm
    try:
        from PIL import Image as PI
        iw, ih = PI.open(logo).size
    except Exception:
        iw, ih = 550, 125
    # v5.89: item 100% A (sem medição fora) também tem relatório
    q_ = d.get("qtd") or {}
    com_nc = (q_.get("B") or 0) + (q_.get("C") or 0) + (q_.get("D") or 0) > 0 or any(medicao_fora(m) for m in d.get("medicoes") or [])
    subtitulo = "Incoming inspection – nonconformities found" if com_nc else "Incoming inspection – no nonconformities found"
    if d.get("subtitulo_neutro"):  # v6.08: medições ocultas com cota fora: não afirma que está tudo conforme
        subtitulo = "Incoming inspection"
    cab = Table([[Image(logo, width=lw, height=lw * ih / iw),
                  [Paragraph("QUALITY REPORT", st["t"]), Paragraph(subtitulo, st["st"])]]],
                colWidths=[60 * mm, W - 60 * mm])
    cab.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                             ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    E += [cab, Spacer(1, 3 * mm), Table([[""]], colWidths=[W], rowHeights=[1.2], style=[("BACKGROUND", (0, 0), (-1, -1), blue)]),
          Spacer(1, 3 * mm)]

    def cel(rot, v):
        return [Paragraph(rot, st["lbl"]), Paragraph(esc(v), st["val"])]
    total = d["inspecionado"]
    info = Table([[cel("Item code", d["codigo"]), cel("Description", d["descricao"]), cel("Supplier", d["fornecedor"])],
                  [cel("Invoice", d["invoice"]), cel("Inspected quantity", f"{_q(total)} pcs"), ""]],
                 colWidths=[W * 0.27, W * 0.43, W * 0.30])
    info.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BACKGROUND", (0, 0), (-1, -1), light),
                              ("LEFTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 4),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.white)]))
    E.append(info)

    # resultado
    q = d["qtd"]
    E += titulo(f"{proxima()}. Inspection result")
    E += [barra(q, total), Spacer(1, 4 * mm)]
    # v5.71: em cada categoria, as peças por conjunto de defeitos encontrados juntos ("[180] Finish / Tip rounding")
    conj = d.get("conjuntos") or []

    def problemas(c):
        if c == "A":
            return ""
        partes = [f"<font color='#0B2A5B'><b>{_q(x[c])} pcs</b></font>&nbsp;&nbsp;"
                  + (" / ".join(_esc(n) for n in x["nomes"]) if x["nomes"] else "<i>Defect not specified</i>")
                  for x in sorted((x for x in conj if x[c]), key=lambda x: -x[c])]
        return Paragraph("<br/>".join(partes), st["prob"]) if partes else ""
    linhas = [["", "Category", "Meaning", "Quantity", "%", "Problems found (parts with this set of defects)"]]
    for c in CATEGORIAS:
        linhas.append(["", c, SIGNIFICADO[c], _q(q[c]), f"{_en(100 * q[c] / total) if total else '—'}%", problemas(c)])
    linhas.append(["", "", "Total inspected", _q(total), "100.0%", ""])
    t = Table(linhas, colWidths=[4 * mm, 16 * mm, 27 * mm, 17 * mm, 15 * mm, W - 79 * mm])
    est = [("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8), ("FONT", (0, 1), (-1, -1), "Helvetica", 8.5),
           ("FONT", (1, 1), (1, -1), "Helvetica-Bold", 8.5), ("FONT", (0, -1), (-1, -1), "Helvetica-Bold", 8.5),
           ("TEXTCOLOR", (0, 0), (-1, 0), muted), ("LINEBELOW", (0, 0), (-1, 0), 0.6, navy),
           ("LINEABOVE", (0, -1), (-1, -1), 0.6, navy), ("ALIGN", (3, 0), (-1, -1), "RIGHT"), ("ALIGN", (1, 0), (1, -1), "CENTER"),
           ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2),
           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 1), (-1, -2), 0.3, grid), ("LEFTPADDING", (5, 0), (5, -1), 8),
           ("ALIGN", (5, 0), (5, -1), "LEFT")]
    for i, c in enumerate(CATEGORIAS, start=1):
        est.append(("BACKGROUND", (0, i), (0, i), cor[c]))
    t.setStyle(TableStyle(est))
    t.hAlign = "LEFT"
    E.append(t)

    # dimensional
    med = [m for m in d.get("medicoes") or [] if any(m[k] is not None for k in ("esp_min", "esp_max", "enc_min", "enc_max"))]
    if med:
        E += titulo(f"{proxima()}. Dimensional inspection")
        linhas = [["Dimension", "Specified min.", "Specified max.", "Found min.", "Found max.", "Parts out of spec", "Result"]]
        est = [("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8), ("TEXTCOLOR", (0, 0), (-1, 0), muted),
               ("FONT", (0, 1), (-1, -1), "Helvetica", 8.5), ("FONT", (0, 1), (0, -1), "Helvetica-Bold", 8.5),
               ("LINEBELOW", (0, 0), (-1, 0), 0.6, navy), ("ALIGN", (1, 0), (-1, -1), "CENTER"),
               ("LINEBELOW", (0, 1), (-1, -1), 0.3, grid), ("TOPPADDING", (0, 0), (-1, -1), 2.2),
               ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2)]
        fora = 0
        for i, m in enumerate(med, start=1):
            ruim = medicao_fora(m)
            pf = pct_fora(m)
            linhas.append([m["cota"], _med(m["esp_min"]), _med(m["esp_max"]), _med(m["enc_min"]), _med(m["enc_max"]),
                           f"{_en(pf * 100)}%" if pf is not None else "—",
                           "OUT OF SPEC" if ruim else "OK"])
            est += [("FONT", (6, i), (6, i), "Helvetica-Bold", 8), ("TEXTCOLOR", (6, i), (6, i), colors.white if ruim else cor["A"])]
            if pf:
                est += [("TEXTCOLOR", (5, i), (5, i), cor["D"]), ("FONT", (5, i), (5, i), "Helvetica-Bold", 8.5)]
            if ruim:
                fora += 1
                est.append(("BACKGROUND", (6, i), (6, i), cor["D"]))
                for col, v, lim, menor in ((3, m["enc_min"], m["esp_min"], True), (4, m["enc_max"], m["esp_max"], False),
                                           (3, m["enc_min"], m["esp_max"], False), (4, m["enc_max"], m["esp_min"], True)):
                    if v is not None and lim is not None and (v < lim if menor else v > lim):
                        est += [("TEXTCOLOR", (col, i), (col, i), cor["D"]), ("FONT", (col, i), (col, i), "Helvetica-Bold", 8.5)]
        t = Table(linhas, colWidths=[W * 0.14] + [W * 0.13] * 4 + [W * 0.18, W * 0.16])
        t.setStyle(TableStyle(est))
        nota = "All dimensions within the specification." if not fora else f"{fora} dimension(s) out of specification – highlighted in red."
        if any(pct_fora(m) is not None for m in med):
            nota += " Parts out of spec = percentage of the measured parts outside the specified range."
        E += [t, Spacer(1, 1.5 * mm), Paragraph(nota, st["nota"])]

    # não conformidades
    defs = d.get("defeitos") or []
    if defs:
        E += titulo(f"{proxima()}. Nonconformities found")
        linhas = [["#", "Defect", "B", "C", "D", "Parts", "% of insp."]]
        for i, x in enumerate(defs, start=1):
            n = x["B"] + x["C"] + x["D"]
            linhas.append([str(i), Paragraph(f"<b>{esc(x['nome'])}</b>", st["c"])]
                          + [_q(x[c]) if x[c] else "–" for c in "BCD"] + [_q(n), f"{_en(100 * n / total)}%"])
        t = Table(linhas, colWidths=[8 * mm, W - 8 * mm - 4 * 18 * mm - 22 * mm, 18 * mm, 18 * mm, 18 * mm, 18 * mm, 22 * mm],
                  repeatRows=1)
        est = [("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8), ("TEXTCOLOR", (0, 0), (-1, 0), muted),
               ("FONT", (0, 1), (-1, -1), "Helvetica", 8.5), ("LINEBELOW", (0, 0), (-1, 0), 0.6, navy),
               ("LINEBELOW", (0, 1), (-1, -1), 0.3, grid), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
               ("ALIGN", (2, 0), (-1, -1), "CENTER"), ("FONT", (6, 1), (-1, -1), "Helvetica-Bold", 8.5),
               ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5)]
        for j, c in zip((2, 3, 4), "BCD"):
            est += [("BACKGROUND", (j, 0), (j, 0), cor[c]), ("TEXTCOLOR", (j, 0), (j, 0), colors.white)]
        t.setStyle(TableStyle(est))
        E += [t, Spacer(1, 1.5 * mm),
              Paragraph("B = minor rework · C = major rework · D = scrap. One part may present more than one defect, "
                        "so the sum of the defects may be higher than the number of nonconforming parts.", st["nota"])]
    if d.get("obs"):
        o = Table([[Paragraph("<b>Quality note:</b> " + esc(d["obs"]).replace("\n", "<br/>"), st["box"])]], colWidths=[W])
        o.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), light), ("LINEBEFORE", (0, 0), (0, -1), 2.5, blue),
                               ("LEFTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 5),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        E += [Spacer(1, 2.5 * mm), o]

    # evidências
    fotos = [(i, x, f) for i, x in enumerate(defs, start=1) for f in x.get("fotos") or [] if os.path.exists(f)]
    if fotos:
        from PIL import Image as PI
        lw3 = (W - 8 * mm) / 3
        celulas = []
        for i, x, f in fotos:
            pw, ph = PI.open(f).size
            hh = 52 * mm
            ww = min(lw3 - 4 * mm, hh * pw / ph)
            celulas.append([Image(f, width=ww, height=ww * ph / pw), Spacer(1, 1.5 * mm),
                            Paragraph(f"<b>#{i} {esc(x['nome'])}</b>", st["cap"])])
        while len(celulas) % 3:
            celulas.append("")
        grade = Table([celulas[k:k + 3] for k in range(0, len(celulas), 3)], colWidths=[lw3 + 8 * mm / 3] * 3)
        grade.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                   ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
        E.append(KeepTogether(titulo(f"{proxima()}. Evidence") + [grade]))

    # histórico: só o lote atual e os 5 anteriores (nunca lotes mais antigos)
    hist = (d.get("historico") or [])[-HISTORICO_LOTES:]
    if hist:
        lin, rot = 6.2 * mm, 38 * mm
        h = lin * len(hist) + 2 * mm
        dr = Drawing(W, h)
        dr.hAlign = "CENTER"
        bw = W - rot
        for i, (nome, qq, atual, *_r) in enumerate(hist):
            y = h - (i + 1) * lin
            tot = sum(qq.values()) or 1
            dr.add(String(0, y + 1.6 * mm, nome, fontName="Helvetica-Bold" if atual else "Helvetica", fontSize=7.5,
                          fillColor=colors.black if atual else muted))
            x = rot
            for c in CATEGORIAS:
                w = bw * qq[c] / tot
                if w > 0:
                    dr.add(Rect(x, y + 0.6 * mm, w, lin - 1.6 * mm, fillColor=cor[c], strokeColor=colors.white, strokeWidth=0.5))
                    if w > 9 * mm:
                        dr.add(String(x + w / 2, y + 1.8 * mm, _en(100 * qq[c] / tot), fontName="Helvetica", fontSize=6.5,
                                      fillColor=colors.white, textAnchor="middle"))
                x += w
        E.append(KeepTogether(titulo(f"{proxima()}. History of this item with {esc(d['fornecedor'])}") + [
            dr, Spacer(1, 1.5 * mm),
            Paragraph("Percentage of parts per category in the last lots received (current lot in bold).", st["nota"])]))
        if len(hist) >= 2:
            E.append(KeepTogether(_grafico_colunas(hist, W, cor, muted, grid, st, Spacer, Paragraph, mm, colors,
                                                   Drawing, Rect, String, Line, PolyLine, Circle)))
        rec = _tabela_recorrencia(hist, d.get("defeitos") or [], W, cor, muted, grid, navy, st, Paragraph, Table, TableStyle,
                                  Spacer, mm, colors)
        if rec:
            E.append(KeepTogether(rec))

    if d.get("solucao"):
        txt = ("Due to the quantity of parts with <b>major rework and scrap</b> found in this lot, we kindly ask for a "
               "solution from your side. Please send us, by reply to the e-mail that brought this report:"
               "<br/><br/>1. The <b>root cause analysis</b> of the defects listed in this report;"
               "<br/>2. The <b>actions</b> you will take to solve the problem and when they will be effective;"
               "<br/>3. How the parts already produced or in transit will be checked.")
        b = Table([[Paragraph(txt, st["box"])]], colWidths=[W])
        b.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1.2, cor["D"]), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FDECEC")),
                               ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 7),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
        E.append(KeepTogether(titulo(f"{proxima()}. Solution request") + [b]))

    def rodape(canvas, doc_):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(muted)
        canvas.drawString(15 * mm, 9 * mm, f"Quinelato – Quality Management · {d['codigo']} · {d['invoice']}")
        canvas.drawRightString(A4[0] - 15 * mm, 9 * mm, f"Page {doc_.page}")
        if d.get("marca"):
            canvas.setFillColor(colors.HexColor("#B04A00"))
            canvas.drawCentredString(A4[0] / 2, 5 * mm, d["marca"])
        canvas.restoreState()

    saida = io.BytesIO()
    doc = SimpleDocTemplate(saida, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=12 * mm,
                            bottomMargin=16 * mm, title=f"Quality Report {d['codigo']} - {d['invoice']}", author="Quinelato")
    doc.build(E, onFirstPage=rodape, onLaterPages=rodape)
    return saida.getvalue()


def _limpo(t):
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9.\- ]+", "-", t).strip(" -")


def nome_pdf(fornecedor, invoice, codigo):
    return f"Quality Report {_limpo(codigo)} - {_limpo(fornecedor)} - {_limpo(invoice)}.pdf"


def nome_zip(fornecedor, invoice):
    return f"Quality Reports - {_limpo(fornecedor)} - {_limpo(invoice)}.zip"
