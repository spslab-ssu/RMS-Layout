# -*- coding: utf-8 -*-
"""경진대회 '03 해결방법 - 실험 결과' 슬라이드 (p.12) — 2026-10-16.
템플릿 화면(1806x1024 px) 위치를 따라 그리고, 두 운반비 감소율 그래프(PNG)와 효과 설명·결론을 넣는다.
사용법: python make_slide12.py OUT.pptx LEFT_PNG RIGHT_PNG
"""
import sys
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

OUT, LEFT_PNG, RIGHT_PNG = sys.argv[1], sys.argv[2], sys.argv[3]
FONT = "맑은 고딕"


def rgb(h): return RGBColor.from_string(h)


SLATE, SLATE_D, TAG = "70798F", "667079", "50616C"
BOX2, BORDER2, LAV = "F6F8F9", "AAB8DA", "CCD2F0"
INK, BODY, MUTED = "2E3A59", "3A4458", "6B7385"
BLUE, RED = "2457B3", "C0394B"
CARD_BORDER, CONCL = "DCE1EC", "4A5470"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
slide = prs.slides.add_slide(prs.slide_layouts[6])
S = slide.shapes
PX = 13.333 / 1806  # 템플릿 화면 px -> inch


def rect(x, y, w, h, fill=None, line=None, lw=None, shape=MSO_SHAPE.RECTANGLE, name=None):
    s = S.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill: s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    else: s.fill.background()
    if line: s.line.color.rgb = rgb(line); s.line.width = Pt(lw or 1)
    else: s.line.fill.background()
    s.shadow.inherit = False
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


def style_run(r, size, bold=False, color=BODY, italic=False, font=FONT):
    r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
    r.font.color.rgb = rgb(color); r.font.name = font
    rPr = r._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None: el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", font)
    rPr.set("lang", "ko-KR"); rPr.set("altLang", "en-US")


def bulletize(p, indent=0.17):
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(Inches(indent)))); pPr.set("indent", str(-int(Inches(indent))))
    bf = etree.SubElement(pPr, qn("a:buFont")); bf.set("typeface", "Arial")
    bc = etree.SubElement(pPr, qn("a:buChar")); bc.set("char", "•")


def text(x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT, margin=0.0, name=None):
    tb = S.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = anchor
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = para.get("align", align)
        if para.get("space_after"): p.space_after = Pt(para["space_after"])
        p.line_spacing = para.get("line_spacing", 1.0)
        pPr = p._p.get_or_add_pPr(); pPr.set("eaLnBrk", "0"); pPr.set("latinLnBrk", "0")
        for t, o in para["runs"]:
            r = p.add_run(); r.text = t; style_run(r, **o)
        if para.get("bullet"): bulletize(p)
    if name: tb.name = name
    return tb


def P(*runs, **kw):
    return dict(runs=list(runs), **kw)


# ───────────────────────── 템플릿 프레임 ─────────────────────────
rect(7 * PX, 44 * PX, 100 * PX, 56 * PX, fill="595959", name="title-tab")
text(7 * PX, 44 * PX, 100 * PX, 56 * PX, [P(("03", dict(size=24, bold=True, color="FFFFFF", font="Arial")))],
     anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER, name="title-num")
text(0.86, 0.22, 5.0, 0.66, [P(("해결방법", dict(size=34, bold=True, color="3B3B3B")))], anchor=MSO_ANCHOR.MIDDLE, name="title")

rect(81 * PX, 108 * PX, (341 - 81) * PX, 48 * PX, fill=SLATE, name="sec-tab")
poly([(281, 108), (341, 108), (341, 156), (221, 156)], SLATE_D, name="sec-tab-diag")
text(0.72, 108 * PX, 2.2, 48 * PX, [P(("실험 결과", dict(size=18, bold=True, color="FFFFFF")))], anchor=MSO_ANCHOR.MIDDLE, name="sec-label")

FX, FY, FR, FB = 83 * PX, 160 * PX, 1735 * PX, 991 * PX
rect(FX, FY, FR - FX, FB - FY, fill=BOX2, line=BORDER2, lw=3, name="frame")
poly([(88, 166), (372, 166), (342, 201), (88, 201)], TAG, name="sub-tag")
text(0.72, 166 * PX, 2.0, 35 * PX, [P(("01 | 운반비 감소 효과", dict(size=13, bold=True, color="FFFFFF")))],
     anchor=MSO_ANCHOR.MIDDLE, name="sub-tag-label")

# ───────────────────────── 비교 모델 (한 줄) ─────────────────────────
MW, MH, MY = 2.75, 0.50, 1.24
mx1 = 13.333 / 2 - 0.30 - MW
mx2 = 13.333 / 2 + 0.30
for i, (bx, head, sub) in enumerate(((mx1, "Network", "Saffar(2025) · 기계 위치 고정"),
                                      (mx2, "Network + Adaptive", "기간별 기계 재배치 허용"))):
    rect(bx, MY, MW, MH, fill=LAV, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name="model-%d" % (i + 1)).adjustments[0] = 0.18
    text(bx, MY, MW, MH, [P((head, dict(size=14, bold=True, color="1F1F1F")), align=PP_ALIGN.CENTER),
                          P((sub, dict(size=10.5, color=BODY)), align=PP_ALIGN.CENTER)],
         anchor=MSO_ANCHOR.MIDDLE, name="model-%d-text" % (i + 1))
text(13.333 / 2 - 0.30, MY, 0.60, MH, [P(("vs", dict(size=14, bold=True, color=MUTED, font="Arial")), align=PP_ALIGN.CENTER)],
     anchor=MSO_ANCHOR.MIDDLE, name="model-vs")

# ───────────────────────── 그래프 2개 + 효과 설명 ─────────────────────────
PL, PR_, GAP = FX + 0.24, FR - 0.24, 0.32
PW = (PR_ - PL - GAP) / 2
TY, TH = 1.86, 0.30          # 그래프 제목
IY, IH = 2.18, 3.12          # 그래프 카드
DY, DH = 5.40, 1.00          # 설명 카드
IMG_AR = 8.08 / 5.23
panels = [
    (PL, "(a) 부품 수에 따른 운반비 감소율", LEFT_PNG, BLUE, [
        [("1부품은 ", {}), ("0.35%", dict(bold=True, color=INK)), ("로 효과가 거의 없음 — 흐름 경로가 기간마다 같아 옮길 이유가 적음", {})],
        [("3·4부품은 ", {}), ("6.7~8.1% 감소", dict(bold=True, color=BLUE)),
         (" — 기간마다 수요가 큰 제품이 바뀌어, 그 제품의 공정 기계를 가깝게 재배치", {})],
    ]),
    (PL + PW + GAP, "(b) 제품 간 공정 순서 공유 수준에 따른 운반비 감소율", RIGHT_PNG, RED, [
        [("공유 수준이 낮을수록 효과가 큼: ", {}), ("4.70% → 3.34% → 1.48%", dict(bold=True, color=RED))],
        [("제품별 공정이 다르면 기간마다 주력 기계가 바뀌어, 한 번 정한 배치로는 모든 기간의 흐름을 짧게 유지하기 어려움", {})],
    ]),
]
for k, (px, title, png, col, bullets) in enumerate(panels):
    text(px, TY, PW, TH, [P((title, dict(size=14.5, bold=True, color=INK)))], anchor=MSO_ANCHOR.MIDDLE, name="panel-%d-title" % k)
    rect(px, IY, PW, IH, fill="FFFFFF", line=CARD_BORDER, lw=1, name="panel-%d-card" % k)
    ih = IH - 0.12
    iw = ih * IMG_AR
    if iw > PW - 0.12:
        iw = PW - 0.12; ih = iw / IMG_AR
    pic = S.add_picture(png, Inches(px + (PW - iw) / 2), Inches(IY + (IH - ih) / 2), Inches(iw), Inches(ih))
    pic.name = "panel-%d-chart" % k
    rect(px, DY, PW, DH, fill="FFFFFF", line=CARD_BORDER, lw=1, name="panel-%d-desc" % k)
    paras = []
    for b in bullets:
        paras.append(P(*[(t, dict(dict(size=13, color=BODY), **o)) for t, o in b], bullet=True, space_after=4, line_spacing=1.05))
    text(px + 0.16, DY + 0.08, PW - 0.30, DH - 0.16, paras, anchor=MSO_ANCHOR.MIDDLE, name="panel-%d-desc-text" % k)

# ───────────────────────── 결론 ─────────────────────────
CY, CH = 6.50, 0.48
rect(PL, CY, PR_ - PL, CH, fill=CONCL, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name="conclusion").adjustments[0] = 0.18
text(PL + 0.25, CY, PR_ - PL - 0.5, CH, [P(("제품 구성이 다양하고 제품 간 공정 공유가 적을수록, ", dict(size=15, bold=True, color="FFFFFF")),
                                        ("Adaptive Layout의 운반비 절감 효과가 커진다", dict(size=15, bold=True, color="FFD7D2")),
                                        align=PP_ALIGN.CENTER)],
     anchor=MSO_ANCHOR.MIDDLE, name="conclusion-text")
text(PL, 7.03, PR_ - PL, 0.20, [P(("운반비 감소율 = (Network − Network + Adaptive) / Network × 100.  Network 해는 모두 최적 증명, "
                                  "일부 Network + Adaptive 해는 탐색 최선해 기준(감소율의 하한).", dict(size=9.5, color=MUTED)))],
     anchor=MSO_ANCHOR.MIDDLE, name="footnote")

slide.notes_slide.notes_text_frame.text = (
    "[실험 조건 — 질문 대비]\n"
    "(a) 부품 수: 16칸(4x4), 제품 간 공정 공유 없음, 4기간, 이동비 1칸당 1, 재구성비 50/25, 총수요 185(Saffar 0.5배). "
    "1부품 3개, 3·4부품 2개 수요 인스턴스 평균(seed 2·3은 기간별 수요 ±20% 변동). 5부품은 16칸에 배치 불가라 4부품 사용.\n"
    "(b) 공정 공유 수준: 12칸(3x4), 3부품, 4기간, 이동비 1칸당 10, 재구성비 50/25, 총수요 185. "
    "수요 패턴 3가지(Saffar 예제, 세대교체, 완만한 변화) 평균. 공유 수준: 낮음=공유 공정 없음, 보통=첫 공정 공유, 높음=Saffar 원래 순서(앞 두 공정 공유).\n"
    "[총비용 기준(구매·재구성·이동비 포함) 이득] 1부품 0.12%, 3부품 2.73%, 4부품 2.23% / 공유 낮음 1.41%, 보통 0.95%, 높음 0.23%.\n"
    "[증명 상태] Network 해는 모두 최적. 3부품 seed 2와 (b)의 일부 셀은 Network + Adaptive가 미증명이라 감소율은 확정된 하한."
)
prs.save(OUT)
print("saved", OUT)
