# -*- coding: utf-8 -*-
"""E-team の契約書を .docx で組み立てる道具一式。

使い方は SKILL.md を読むこと。このファイルは import して使う。

    import sys
    sys.path.insert(0, "/Users/nakamorishuuakira/.claude/skills/contract-doc")
    from build_contract import *

    doc = new_doc()
    title(doc, "業務委託契約書")
    blank(doc, 2)
    body(doc, "株式会社○○（以下「甲」という）と株式会社E‑team（以下「乙」という）は、…")
    ...
    doc.save("/path/to/契約書_○○_20261211.docx")
"""

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ───────────────────────────────────────────────
# E-team の固定情報（2026-12-12 時点で確認済み）
# ───────────────────────────────────────────────
ETEAM = {
    # 「E‑team」のハイフンは U+2011（NON-BREAKING HYPHEN）。普通の - ではない
    "name": "株式会社E‑team",
    "zip": "〒150-0012",
    "address": "東京都渋谷区広尾1丁目3-18 広尾オフィスビル 11F",
    "title": "代表取締役",
    "rep": "江口 弘起",
}

BODY_PT = 11.0          # 本文の文字サイズ
TITLE_PT = 23.0         # 表題の文字サイズ
LINE = 1.15             # 行間 115%
MARGIN_PT = 72.0        # 余白（上下左右）
TEXT_WIDTH_PT = 451.0   # A4・余白72pt のときの本文の幅
KOU_INDENT = 22.0       # 項「１．」のぶら下げ幅（全角2文字）
GOU_INDENT = 38.5       # 号「(1) 」のぶら下げ幅
RULE = "━" * 29         # 別紙の前に置く区切り線

JP_FONT = "游ゴシック"   # 日本語のフォント
EN_FONT = "Arial"       # 英数字のフォント

_ZEN = "０１２３４５６７８９"


def zen_num(n):
    """1 → '１'、12 → '１２'"""
    return "".join(_ZEN[int(c)] for c in str(n))


# ───────────────────────────────────────────────
# 文書そのもの
# ───────────────────────────────────────────────
def new_doc():
    """A4・余白72pt・本文11pt・行間115% の空の文書を作る。"""
    doc = Document()

    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Pt(MARGIN_PT)
    sec.bottom_margin = Pt(MARGIN_PT)
    sec.left_margin = Pt(MARGIN_PT)
    sec.right_margin = Pt(MARGIN_PT)

    st = doc.styles["Normal"]
    st.font.name = EN_FONT
    st.font.size = Pt(BODY_PT)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), JP_FONT)

    pf = st.paragraph_format
    pf.line_spacing = LINE
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    return doc


def _fix_font(run):
    """run に和文フォントを効かせる（python-docx は w:eastAsia を自動で入れない）"""
    run.font.name = EN_FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), JP_FONT)


# ───────────────────────────────────────────────
# 段落
# ───────────────────────────────────────────────
def title(doc, text):
    """表題。中央・23pt・太字。"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(24)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(TITLE_PT)
    _fix_font(r)
    return p


def blank(doc, n=1):
    """空行。条と条の間は 2、条見出しと本文の間は 1。"""
    for _ in range(n):
        doc.add_paragraph()


def body(doc, text):
    """ふつうの本文。字下げなし。"""
    p = doc.add_paragraph()
    _fix_font(p.add_run(text))
    return p


def article(doc, n, name):
    """条見出し。『第1条（目的）』。太字にしない・大きくしない（型のとおり）。"""
    p = doc.add_paragraph()
    _fix_font(p.add_run("第%d条（%s）" % (n, name)))
    return p


def kou(doc, n, text):
    """項。『１．…』。折り返した2行目は本文の頭に揃う。"""
    p = doc.add_paragraph()
    _fix_font(p.add_run("%s．%s" % (zen_num(n), text)))
    pf = p.paragraph_format
    pf.left_indent = Pt(KOU_INDENT)
    pf.first_line_indent = Pt(-KOU_INDENT)
    return p


def gou(doc, n, text):
    """号。『(1) …』。折り返した2行目は本文の頭に揃う。"""
    p = doc.add_paragraph()
    _fix_font(p.add_run("(%d) %s" % (n, text)))
    pf = p.paragraph_format
    pf.left_indent = Pt(GOU_INDENT)
    pf.first_line_indent = Pt(-(GOU_INDENT - KOU_INDENT))
    return p


def bold_line(doc, text):
    """別紙の見出しなど。太字の1行。"""
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = True
    _fix_font(r)
    return p


def rule(doc):
    """別紙の前の区切り線。"""
    return body(doc, RULE)


def page_break(doc):
    """改ページ。別紙は改ページで始めると表がページ途中で割れにくい。"""
    doc.add_page_break()


# ───────────────────────────────────────────────
# 表（一覧・対比は必ず表にする。全角スペースで桁を揃えない）
# ───────────────────────────────────────────────
def _char_width(s):
    """文字列の幅を全角文字の個数に換算して返す（半角は 0.55 で数える）"""
    w = 0.0
    for c in s:
        w += 1.0 if ord(c) > 0x2E80 else 0.55
    return w


def auto_widths(head, rows, max_col=None):
    """中身の長さから列幅（pt）を決める。合計は必ず 451pt。

    短い列（日付・金額・区分）は折り返させず、長い列だけ折り返させる。
    max_col … 1列あたりの上限（全角文字数）。省くと 20
    """
    cols = len(head)
    if max_col is None:
        max_col = 20
    need = []
    for i in range(cols):
        w = _char_width(head[i])
        for r in rows:
            if i < len(r):
                w = max(w, _char_width(r[i]))
        need.append(min(w, max_col) + 1.0)        # 1.0 はセルの内側の余白ぶん

    total = sum(need)
    limit = TEXT_WIDTH_PT / BODY_PT               # 1行に入る全角文字数（約41）
    if total <= limit:
        # 余りは一番長い列に足す
        need[need.index(max(need))] += limit - total
    else:
        # 入りきらないso、はみ出すぶんを長い列から順に削る
        over = total - limit
        order = sorted(range(cols), key=lambda i: need[i], reverse=True)
        while over > 0.01:
            for i in order:
                if need[i] <= 6:                  # これ以上は狭くしない
                    continue
                cut = min(over, need[i] * 0.25)
                need[i] -= cut
                over -= cut
                if over <= 0.01:
                    break
            else:
                break
    return [round(w * BODY_PT, 1) for w in need]


def _fix_table_layout(t, widths):
    """表のレイアウトを固定にして、各列の幅を実際に効かせる。

    python-docx は cell.width を入れただけでは幅を無視する。
    w:tblLayout を fixed にし、w:tblGrid の w:gridCol にも幅を書く必要がある。
    （2026-12-12 これを抜かして列幅が反映されず、日付が2行に割れた）
    """
    tbl = t._tbl
    tblPr = tbl.tblPr

    for el in tblPr.findall(qn("w:tblLayout")):
        tblPr.remove(el)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)

    for el in tblPr.findall(qn("w:tblW")):
        tblPr.remove(el)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(int(sum(widths) * 20)))   # pt → twips
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)

    for el in tblPr.findall(qn("w:tblCellMar")):
        tblPr.remove(el)
    mar = OxmlElement("w:tblCellMar")
    for side, v in (("left", 3), ("right", 3), ("top", 1), ("bottom", 1)):
        e = OxmlElement("w:" + side)
        e.set(qn("w:w"), str(int(v * 20)))
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    tblPr.append(mar)

    grid = tbl.find(qn("w:tblGrid"))
    if grid is not None:
        for i, gc in enumerate(grid.findall(qn("w:gridCol"))):
            if i < len(widths):
                gc.set(qn("w:w"), str(int(widths[i] * 20)))


def table(doc, head, rows, widths=None):
    """罫線つきの表を置く。

    head   … 見出しの行（文字列のリスト）
    rows   … 中身（文字列のリストのリスト）
    widths … 各列の幅（pt）。合計を 451 にする。省くと中身の長さから自動で決める
    """
    cols = len(head)
    if widths is None:
        widths = auto_widths(head, rows)

    t = doc.add_table(rows=1 + len(rows), cols=cols)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    t.autofit = False
    _fix_table_layout(t, widths)

    # 行がページ途中で割れないようにする（ここを抜かすと文字が上下に分断される）
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr()
        el = OxmlElement("w:cantSplit")
        trPr.append(el)

    def put(cell, text, bold=False, w=None):
        cell.width = Pt(w)
        p = cell.paragraphs[0]
        p.paragraph_format.line_spacing = LINE
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(text)
        r.bold = bold
        r.font.size = Pt(BODY_PT)
        _fix_font(r)

    for i, h in enumerate(head):
        put(t.rows[0].cells[i], h, bold=True, w=widths[i])
    for ri, row in enumerate(rows, start=1):
        for i, v in enumerate(row):
            put(t.rows[ri].cells[i], v, w=widths[i])
    return t


# ───────────────────────────────────────────────
# 署名欄
# ───────────────────────────────────────────────
def signature(doc, mark, company, zip_code, address, rep_title, rep_name):
    """署名欄をひと組ぶん置く。mark は『甲』か『乙』。"""
    body(doc, mark)
    addr = ("%s　%s" % (zip_code, address)) if zip_code else address
    body(doc, "住所：%s" % addr)
    body(doc, "会社名：%s" % company)
    body(doc, "%s：%s　　　　　　　　印" % (rep_title, rep_name))


def signature_eteam(doc, mark="乙"):
    """E-team の署名欄。固定情報は上の ETEAM を使う。"""
    signature(doc, mark, ETEAM["name"], ETEAM["zip"], ETEAM["address"],
              ETEAM["title"], ETEAM["rep"])
