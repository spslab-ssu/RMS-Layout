# -*- coding: utf-8 -*-
"""경진대회 '04 실험 설계 및 결과' 슬라이드 — 2026-11-05.
사용자 초안(실험조건 상자 + (a)·(b) 그래프 카드 + 결론 띠)을 따라, 실험조건은 이미지(실험조건.png),
그래프는 슬라이드용 PNG, 설명은 줄글로 넣는다.
사용법: python make_slide_exp04.py OUT.pptx
"""
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree
from PIL import Image

OUT = sys.argv[1]
G = Path(r"C:\Users\dongg\Desktop\RMS\그래프")
FONT = "맑은 고딕"


def rgb(h): return RGBColor.from_string(h)


SLATE, TAG, BORDER, FRAME = "70798F", "50616C", "AAB8DA", "F6F8F9"
INK, BODY, MUTED = "2E3A59", "3A4458", "6B7385"
BLUE, RED, NOTE_BG, BANNER, HL = "2457B3", "C0394B", "EDF3FB", "D9DEF2", "1F5FD0"
CARD_BORDER = "DCE1EC"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
slide = prs.slides.add_slide(prs.slide_layouts[6])
S = slide.shapes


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


def poly(pts, fill, name=None):
    pts = [(Emu(int(Inches(x))), Emu(int(Inches(y)))) for x, y in pts]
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


def picture(path, x, y, w=None, h=None, name=None):
    pic = S.add_picture(str(path), Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)
    if name: pic.name = name
    return pic


# ───────────────────────── 제목 ─────────────────────────
rect(0, 0.17, 0.76, 0.42, fill="595959", name="title-tab")
text(0, 0.17, 0.76, 0.42, [P(("04", dict(size=20, bold=True, color="FFFFFF", font="Arial")), align=PP_ALIGN.CENTER)],
     anchor=MSO_ANCHOR.MIDDLE, name="title-num")
text(0.86, 0.12, 6.0, 0.52, [P(("실험 설계 및 결과", dict(size=24, bold=True, color="3B3B3B")))], anchor=MSO_ANCHOR.MIDDLE, name="title")

# ───────────────────────── 실험조건 ─────────────────────────
CX, CY, CW, CH = 0.55, 0.78, 12.23, 1.78
rect(CX, CY, CW, CH, fill="FFFFFF", line=BORDER, lw=1.5, name="cond-box")
poly([(CX, CY), (CX + 1.30, CY), (CX + 1.12, CY + 0.28), (CX, CY + 0.28)], TAG, name="cond-tag")
text(CX + 0.12, CY, 1.1, 0.28, [P(("실험조건", dict(size=11, bold=True, color="FFFFFF")))], anchor=MSO_ANCHOR.MIDDLE, name="cond-tag-text")
cond = G / "실험조건.png"
iw, ih = Image.open(cond).size
ch_img = CH - 0.40
picture(cond, CX + 0.25, CY + 0.33, h=ch_img, name="cond-image")

# ───────────────────────── 결과 카드 2장 ─────────────────────────
FX, FY, FW, FH = 0.55, 2.68, 12.23, 3.90
rect(FX, FY, FW, FH, fill=FRAME, line=BORDER, lw=2.5, name="frame")
PAD, GAP = 0.22, 0.24
KW = (FW - 2 * PAD - GAP) / 2
KY, KH = FY + 0.16, FH - 0.32
cards = [
    ("(a) 부품 수에 따른 운반비 감소율", G / "부품수별_운반비감소율_슬라이드용.png", BLUE, [
        [("1부품은 ", dict(bold=True, color=INK)), ("0.35%", dict(bold=True, color=BLUE)), ("로 효과가 거의 없었다.", dict(bold=True, color=INK))],
        [("3·4부품은 기간마다 수요가 큰 제품이 바뀌어, 그 제품의 공정 기계를 가깝게 옮기면서 운반비가 ", {}),
         ("6.7~8.1%", dict(bold=True, color=BLUE)), (" 줄었다.", {})],
    ]),
    ("(b) 제품 간 공정 순서 공유 수준에 따른 운반비 감소율", G / "공정공유수준별_운반비감소율_슬라이드용.png", RED, [
        [("공유 수준이 낮을수록 효과가 컸다.", dict(bold=True, color=INK))],
        [("감소율은 낮음 ", {}), ("4.70%", dict(bold=True, color=RED)), (", 보통 ", {}), ("3.34%", dict(bold=True, color=RED)), (", 높음 ", {}), ("1.48%", dict(bold=True, color=RED)), ("였다. 제품마다 공정이 다르면 기간마다 주력 기계가 바뀌기 때문이다.", {})],
    ]),
]
for k, (title, png, col, paras) in enumerate(cards):
    x = FX + PAD + k * (KW + GAP)
    rect(x, KY, KW, KH, fill="FFFFFF", line=CARD_BORDER, lw=1, name="card-%d" % k)
    text(x, KY + 0.08, KW, 0.32, [P((title, dict(size=13.5, bold=True, color=INK)), align=PP_ALIGN.CENTER)],
         anchor=MSO_ANCHOR.MIDDLE, name="card-%d-title" % k)
    cw = 3.60
    picture(png, x + (KW - cw) / 2, KY + 0.44, w=cw, name="card-%d-chart" % k)
    ny, nh = KY + 0.44 + cw * 2.25 / 4.0 + 0.06, KH - (0.44 + cw * 2.25 / 4.0 + 0.06) - 0.12
    rect(x + 0.16, ny, KW - 0.32, nh, fill=NOTE_BG, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08, name="card-%d-note" % k)
    body = [P(*[(t, dict(dict(size=12, color=BODY), **o)) for t, o in paras[0]], space_after=4, line_spacing=1.1),
            P(*[(t, dict(dict(size=11.5, color=BODY), **o)) for t, o in paras[1]], line_spacing=1.12)]
    text(x + 0.34, ny + 0.10, KW - 0.68, nh - 0.16, body, anchor=MSO_ANCHOR.MIDDLE, name="card-%d-note-text" % k)

# ───────────────────────── 각주 · 결론 ─────────────────────────
text(FX, FY + FH + 0.05, FW, 0.22, [P(("*(a) 1부품은 수요 3세트, 3·4부품은 2세트의 평균 / (b) 수요 패턴 3가지(Saffar 예제, 세대교체, 완만한 변화)의 평균.  "
                                      "감소율 = (Network − Network + Adaptive) / Network × 100", dict(size=9, color=MUTED)))],
     anchor=MSO_ANCHOR.MIDDLE, name="footnote")
BY = 6.93
rect(FX, BY, FW, 0.46, fill=BANNER, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, name="conclusion")
text(FX, BY, FW, 0.46, [P(("제품 구성이 다양하고 제품 간 ", dict(size=16, bold=True, color="1F1F1F")),
                          ("공정 공유가 적을수록", dict(size=16, bold=True, color=HL)),
                          (", Adaptive Layout의 ", dict(size=16, bold=True, color="1F1F1F")),
                          ("운반비 절감 효과", dict(size=16, bold=True, color=HL)),
                          ("가 커진다", dict(size=16, bold=True, color="1F1F1F")), align=PP_ALIGN.CENTER)],
     anchor=MSO_ANCHOR.MIDDLE, name="conclusion-text")

slide.notes_slide.notes_text_frame.text = (
    "(a) 16칸(4x4), 제품 간 공유 공정 없음, 4기간, 이동비 1칸당 1. 1부품 3세트·3·4부품 2세트 평균 (seed 2·3은 기간별 수요 ±20% 변동). "
    "3부품 seed 2는 Network 최적, Network + Adaptive는 9.2시간 탐색 최선해(gap 0.69%).\n"
    "(b) 12칸(3x4), 3부품, 4기간, 이동비 1칸당 10. 수요 패턴 3가지 평균.\n"
    "총비용 기준 이득: 3부품 2.73%, 4부품 2.23%, 1부품 0.12% / 공유 낮음 1.41%, 보통 0.95%, 높음 0.23%."
)
prs.save(OUT)
print("saved", OUT)
