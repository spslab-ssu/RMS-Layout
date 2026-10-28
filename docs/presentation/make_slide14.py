# -*- coding: utf-8 -*-
"""경진대회 '04 기대효과' 슬라이드 — 2026-10-16.
제출자료 PDF 14쪽(2000x1125 px @100dpi) 양식 위치·색을 따라 그리고, 비어 있던 As-Is / To-Be 칸에
기간 1·2 배치 그림(위치 고정 대 재배치)과 설명을, 기대 효과 칸에 줄글 설명을 넣는다. 오른쪽 위 공장 그림은 원본 이미지가 없어 생략.
사용법: python make_slide14.py OUT.pptx
"""
import sys
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

OUT = sys.argv[1]
FONT = "맑은 고딕"


def rgb(h): return RGBColor.from_string(h)


BORDER, FILL, BANNER = "AAB8DA", "F6F8F9", "D5DBEC"
ASIS_H, TOBE_H, EFF_H, PILL = "9FA9D8", "CCD2F0", "DCF5FF", "D4EFFB"
HL, CHEV1, CHEV2 = "0C68D7", "A4C3F7", "5A93F4"
CIRC_F, CIRC_L, ICON = "E9F3FC", "CCDFFA", "33415E"
INK, BODY, MUTED = "1F1F1F", "3A4458", "6B7385"
PA, PC, MOVED, SLOT = "2457B3", "D9822B", "C0394B", "C9D0E3"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
slide = prs.slides.add_slide(prs.slide_layouts[6])
S = slide.shapes
PX = 13.333 / 2000


def rect(x, y, w, h, fill=None, line=None, lw=None, shape=MSO_SHAPE.RECTANGLE, name=None, radius=None):
    s = S.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill: s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    else: s.fill.background()
    if line: s.line.color.rgb = rgb(line); s.line.width = Pt(lw or 1)
    else: s.line.fill.background()
    s.shadow.inherit = False
    if radius is not None: s.adjustments[0] = radius
    if name: s.name = name
    return s


def poly(points_px, fill, name=None):
    pts = [(Emu(int(Inches(x * PX))), Emu(int(Inches(y * PX)))) for x, y in points_px]
    fb = S.build_freeform(pts[0][0], pts[0][1], scale=1.0)
    fb.add_line_segments(pts[1:], close=True)
    s = fb.convert_to_shape()
    s.fill.solid(); s.fill.fore_color.rgb = rgb(fill); s.line.fill.background(); s.shadow.inherit = False
    if name: s.name = name
    return s


def style_run(r, size, bold=False, color=BODY, font=FONT):
    r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = rgb(color); r.font.name = font
    rPr = r._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None: el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", font)
    rPr.set("lang", "ko-KR"); rPr.set("altLang", "en-US")


def text(x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT, name=None):
    tb = S.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = para.get("align", align)
        if para.get("space_after"): p.space_after = Pt(para["space_after"])
        p.line_spacing = para.get("line_spacing", 1.0)
        pPr = p._p.get_or_add_pPr(); pPr.set("eaLnBrk", "0"); pPr.set("latinLnBrk", "0")
        for t, o in para["runs"]:
            r = p.add_run(); r.text = t; style_run(r, **o)
    if name: tb.name = name
    return tb


def P(*runs, **kw):
    return dict(runs=list(runs), **kw)


def line(x1, y1, x2, y2, color, width=2.0, arrow=False, name=None):
    c = S.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color); c.line.width = Pt(width)
    if arrow:
        ln = c.line._get_or_add_ln()
        tail = etree.SubElement(ln, qn("a:tailEnd")); tail.set("type", "triangle"); tail.set("w", "med"); tail.set("len", "med")
    if name: c.name = name
    return c


# ───────────────────────── 제목 · 상단 띠 · 배너 ─────────────────────────
rect(0, 38 * PX, 112 * PX, 62 * PX, fill="595959", name="title-tab")
text(0, 38 * PX, 112 * PX, 62 * PX, [P(("04", dict(size=24, bold=True, color="FFFFFF", font="Arial")), align=PP_ALIGN.CENTER)],
     anchor=MSO_ANCHOR.MIDDLE, name="title-num")
text(0.82, 0.22, 4.0, 0.46, [P(("기대효과", dict(size=30, bold=True, color="3B3B3B")))], anchor=MSO_ANCHOR.MIDDLE, name="title")

rect(120 * PX, 139 * PX, 1760 * PX, 96 * PX, fill=FILL, line=BORDER, lw=3, name="top-strip")
for cx, head, sub in ((538, "고정된 설비 배치", "(변화하는 수요 대응에 한계)"),
                      (1437, "Adaptive Layout 기반 RMS", "(수요와 공정에 맞게 기계 위치까지 재구성)")):
    text((cx - 420) * PX, 145 * PX, 840 * PX, 86 * PX,
         [P((head, dict(size=17, bold=True, color=INK)), align=PP_ALIGN.CENTER),
          P((sub, dict(size=10.5, color=BODY)), align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE, name="strip-" + head[:3])
rect(905 * PX, 160 * PX, 36 * PX, 55 * PX, fill=CHEV1, shape=MSO_SHAPE.CHEVRON, name="strip-chev-1")
rect(930 * PX, 160 * PX, 36 * PX, 55 * PX, fill=CHEV2, shape=MSO_SHAPE.CHEVRON, name="strip-chev-2")
poly([(900, 238), (1100, 238), (1000, 278)], "DBE8EF", name="strip-down")

rect(120 * PX, 281 * PX, 1760 * PX, 123 * PX, fill=BANNER, name="banner")
text(120 * PX, 281 * PX, 1760 * PX, 123 * PX, [
    P(("기간별 수요에 맞춰 RMT의 모듈 구성과 기계 위치를 함께 조정하면", dict(size=17, bold=True, color=INK)), align=PP_ALIGN.CENTER),
    P(("변화하는 수요에 ", dict(size=17, bold=True, color=INK)), ("더 적은 비용으로 대응하는 생산 환경", dict(size=17, bold=True, color=HL)),
      ("을 만들 수 있다.", dict(size=17, bold=True, color=INK)), align=PP_ALIGN.CENTER)],
     anchor=MSO_ANCHOR.MIDDLE, name="banner-text")

# ───────────────────────── 열 머리 · 칸 ─────────────────────────
HY, HH = 404 * PX, 62 * PX
poly([(120, 404), (650, 404), (692, 435), (650, 466), (120, 466)], ASIS_H, name="head-asis")
poly([(650, 404), (1155, 404), (1155, 466), (650, 466), (692, 435)], TOBE_H, name="head-tobe")
rect(1155 * PX, HY, 725 * PX, HH, fill=EFF_H, name="head-eff")
for x0, x1, t in ((120, 650, "변경 전 (As-Is)"), (650, 1155, "변경 후 (To-Be)"), (1155, 1880, "기대 효과")):
    text(x0 * PX, HY, (x1 - x0) * PX, HH, [P((t, dict(size=17, bold=True, color=INK)), align=PP_ALIGN.CENTER)],
         anchor=MSO_ANCHOR.MIDDLE, name="head-" + t[:2])
COLS = [(120, 645), (650, 1152), (1155, 1880)]
for k, (x0, x1) in enumerate(COLS):
    rect(x0 * PX, 466 * PX, (x1 - x0) * PX, 584 * PX, fill=FILL, line=BORDER, lw=3, name="col-%d" % k)
for k, (x0, x1, t) in enumerate(((198, 562, "고정 배치, 모듈 구성"), (718, 1083, "수요에 맞춘 구성, 배치 변경"))):
    rect(x0 * PX, 476 * PX, (x1 - x0) * PX, 42 * PX, fill=PILL, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, name="pill-%d" % k)
    text(x0 * PX, 476 * PX, (x1 - x0) * PX, 42 * PX, [P((t, dict(size=13, bold=True, color=INK)), align=PP_ALIGN.CENTER)],
         anchor=MSO_ANCHOR.MIDDLE, name="pill-%d-text" % k)

# ───────────────────────── 배치 그림 ─────────────────────────
CELL, GAP, STUB = 0.28, 0.04, 0.17
GW = 3 * CELL + 2 * GAP
PATH = "2B2F38"


def cell_xy(x0, y0, r, c):
    return x0 + c * (CELL + GAP), y0 + r * (CELL + GAP)


def grid(x0, y0, period, focus, machines, path, name):
    """machines: {(r,c): (fill, moved)}, path: [(r,c) ...] (-1 열 = 들어옴, 3 열 = 나감)."""
    text(x0 - 0.2, y0 - 0.50, GW + 0.4, 0.44, [P((period, dict(size=10.5, bold=True, color=INK)), align=PP_ALIGN.CENTER),
                                               P((focus, dict(size=9, color=MUTED)), align=PP_ALIGN.CENTER)],
         anchor=MSO_ANCHOR.BOTTOM, name=name + "-title")
    for r in range(3):
        for c in range(3):
            x, y = cell_xy(x0, y0, r, c)
            m = machines.get((r, c))
            if m is None:
                rect(x, y, CELL, CELL, fill="FFFFFF", line=SLOT, lw=0.75, name="%s-slot-%d%d" % (name, r, c))
            else:
                fill, moved = m
                rect(x, y, CELL, CELL, fill=fill, line=MOVED if moved else None, lw=2.25 if moved else None,
                     name="%s-m-%d%d" % (name, r, c))
    my = y0 + (CELL + GAP) + CELL / 2

    def ctr(rc):
        r, c = rc
        if c == -1: return x0 - STUB, my
        if c == 3: return x0 + GW + STUB, my
        x, y = cell_xy(x0, y0, r, c)
        return x + CELL / 2, y + CELL / 2
    pts = [ctr(q) for q in path]
    for k in range(len(pts) - 1):
        line(pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1], PATH, 1.75, arrow=(k == len(pts) - 2), name="%s-path-%d" % (name, k))


A_MID = {(1, 0): (PA, False), (1, 1): (PA, False), (1, 2): (PA, False)}
C_EDGE = {(0, 0): (PC, False), (2, 1): (PC, False), (0, 2): (PC, False)}
P1_PATH = [(1, -1), (1, 0), (1, 1), (1, 2), (1, 3)]
ASIS_P2_PATH = [(1, -1), (0, 0), (2, 1), (0, 2), (1, 3)]
TOBE_P2 = {(1, 0): (PC, True), (1, 1): (PC, True), (1, 2): (PC, True),
           (0, 0): (PA, True), (2, 1): (PA, True), (0, 2): (PA, True)}

GY, SEP = 4.12, 0.70
for k, (cx0, cx1) in enumerate(COLS[:2]):
    colx, colw = cx0 * PX, (cx1 - cx0) * PX
    g1 = colx + (colw - (2 * GW + SEP)) / 2
    g2 = g1 + GW + SEP
    grid(g1, GY, "기간 1", "A 제품 위주", {**A_MID, **C_EDGE}, P1_PATH, "c%d-p1" % k)
    if k == 0:
        grid(g2, GY, "기간 2", "C 제품 위주", {**A_MID, **C_EDGE}, ASIS_P2_PATH, "c%d-p2" % k)
    else:
        grid(g2, GY, "기간 2", "C 제품 위주", TOBE_P2, P1_PATH, "c%d-p2" % k)
    rect(g1 + GW + SEP / 2 - 0.07, GY + GW / 2 - 0.10, 0.14, 0.20, fill="9AA3BA", shape=MSO_SHAPE.CHEVRON, name="c%d-next" % k)

# 범례
LY = GY + GW + 0.16
for k, items in enumerate(([(PA, None, "A 제품 공정 기계"), (PC, None, "C 제품 공정 기계")],
                           [("FFFFFF", MOVED, "위치를 옮긴 기계")])):
    colx, colw = COLS[k][0] * PX, (COLS[k][1] - COLS[k][0]) * PX
    widths = [0.16 + 0.06 + 0.11 * len(t) + 0.25 for _, _, t in items]
    x = colx + (colw - sum(widths)) / 2
    for (fill, ln, t), w in zip(items, widths):
        rect(x, LY + 0.04, 0.16, 0.16, fill=fill, line=ln, lw=2 if ln else None, name="legend-%d-%s" % (k, t[:2]))
        text(x + 0.22, LY, w - 0.22, 0.24, [P((t, dict(size=9.5, color=BODY)))], anchor=MSO_ANCHOR.MIDDLE, name="legend-%d-%s-t" % (k, t[:2]))
        x += w

# 설명 문장
DY = LY + 0.40
N = dict(size=12, color=BODY)
desc = [
    [P(("기계 위치를 한 번 정하면 모든 기간 동안 그대로 둔다.", dict(size=12.5, bold=True, color=INK)), space_after=6, line_spacing=1.15),
     P(("수요가 바뀌어도 모듈 재구성으로만 대응하므로, ", N), ("C 제품", dict(size=12, bold=True, color=PC)),
       (" 위주인 기간 2에는 운반 경로가 길어진다.", N), line_spacing=1.2)],
    [P(("기간마다 모듈 구성과 기계 위치를 함께 다시 정한다.", dict(size=12.5, bold=True, color=INK)), space_after=6, line_spacing=1.15),
     P(("기간 2에는 ", N), ("C 제품", dict(size=12, bold=True, color=PC)), (" 기계를 가운데로 ", N),
       ("옮겨", dict(size=12, bold=True, color=MOVED)), (" 경로를 줄인다. 옮기는 비용보다 절감액이 클 때만 옮긴다.", N), line_spacing=1.2)],
]
for k, paras in enumerate(desc):
    colx, colw = COLS[k][0] * PX, (COLS[k][1] - COLS[k][0]) * PX
    text(colx + 0.26, DY, colw - 0.52, 7.0 - DY - 0.10, paras, anchor=MSO_ANCHOR.TOP, name="desc-%d" % k)

# ───────────────────────── 기대 효과 (아이콘 + 줄글) ─────────────────────────
EX = COLS[2][0] * PX
R = 0.86


def icon_circle(cx, cy, name):
    rect(cx - R / 2, cy - R / 2, R, R, fill=CIRC_F, line=CIRC_L, lw=1.5, shape=MSO_SHAPE.OVAL, name=name)


def icon_gear(cx, cy):
    g = rect(cx - 0.21, cy - 0.21, 0.42, 0.42, line=ICON, lw=2.25, shape=MSO_SHAPE.GEAR_6, name="icon-gear")
    rect(cx - 0.07, cy - 0.07, 0.14, 0.14, line=ICON, lw=2.0, shape=MSO_SHAPE.OVAL, name="icon-gear-hole")


def icon_truck(cx, cy):
    rect(cx - 0.27, cy - 0.15, 0.32, 0.22, line=ICON, lw=2.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1, name="icon-truck-box")
    rect(cx + 0.06, cy - 0.06, 0.18, 0.13, line=ICON, lw=2.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2, name="icon-truck-cab")
    for dx in (-0.16, 0.13):
        rect(cx + dx - 0.05, cy + 0.06, 0.10, 0.10, fill=CIRC_F, line=ICON, lw=2.0, shape=MSO_SHAPE.OVAL, name="icon-truck-wheel")


def icon_bars(cx, cy):
    for i, h in enumerate((0.14, 0.24, 0.34)):
        rect(cx - 0.20 + i * 0.14, cy + 0.17 - h, 0.10, h, fill=ICON, name="icon-bar-%d" % i)
    rect(cx - 0.24, cy + 0.17, 0.48, 0.03, fill=ICON, name="icon-bar-base")


effects = [
    (icon_gear, "설비 투자 부담 완화", [
        ("기존 기계를 옮기고 모듈을 바꿔 다시 쓰면, 새 기계를 사기 전에 기존 설비로 대응할 수 있는지 먼저 판단할 수 있다.", dict(size=12, color=BODY))]),
    (icon_truck, "물류비 절감", [
        ("공정 흐름에 맞춰 기계 위치를 조정해 운반 거리를 줄인다. 여러 제품을 함께 생산한 실험에서 운반비가 ", dict(size=12, color=BODY)),
        ("6.7~8.1%", dict(size=12, bold=True, color=HL)), (" 감소했다.", dict(size=12, color=BODY))]),
    (icon_bars, "수요 변화 대응과 의사결정 지원", [
        ("제품별 주문 비중이 바뀔 때 현재 배치와 재배치 안을 이동 비용까지 포함해 비교하고, 생산계획 변경의 근거로 쓸 수 있다.",
         dict(size=12, color=BODY))]),
]
EY0, EH = 3.24, 1.22
for k, (icon, title, runs) in enumerate(effects):
    y = EY0 + k * EH
    cx, cy = EX + 0.70, y + 0.55
    icon_circle(cx, cy, "eff-%d-circle" % k)
    icon(cx, cy)
    text(EX + 1.32, y + 0.04, 3.30, 0.32, [P((title, dict(size=15, bold=True, color=INK)))], anchor=MSO_ANCHOR.MIDDLE, name="eff-%d-title" % k)
    text(EX + 1.32, y + 0.40, 3.30, EH - 0.46, [P(*runs, line_spacing=1.1)], anchor=MSO_ANCHOR.TOP, name="eff-%d-body" % k)

slide.notes_slide.notes_text_frame.text = (
    "[그림 설명] 기간 1은 A 제품 위주라 A 공정 기계가 있는 가운데 줄이 짧은 경로가 된다. 기간 2에 C 제품 위주로 바뀌면, "
    "위치 고정(As-Is)에서는 C 기계가 흩어져 있어 경로가 길어지고, 재배치(To-Be)에서는 C 기계를 가운데 줄로 옮겨 경로가 짧아진다.\n"
    "[물류비 수치 출처] 16칸 비공유 실험, 3부품 8.08%, 4부품 6.68% (Network 대비 운반비 감소율 평균)."
)
prs.save(OUT)
print("saved", OUT)
