# -*- coding: utf-8 -*-
"""경진대회용 '01 연구 배경' 3번째 슬라이드: RMS 동적 설비배치 문제 + 우리의 연구.
02 연구 목적 슬라이드(make_slide.py)와 같은 템플릿 프레임·색·글꼴을 사용한다."""
import sys
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

OUT = sys.argv[1]
FONT = "맑은 고딕"
MATH = "Cambria"


def rgb(h): return RGBColor.from_string(h)


SLATE, SLATE_D, LAV = "70798F", "667079", "D5DBEC"
BOX2, BORDER2 = "F6F8F9", "AAB8DA"
INK, BODY, MUTED = "2E3A59", "3A4458", "6B7385"
ACCENT, ACCENT_L = "C44536", "F2C9C3"
NEUTRAL, NEUTRAL_L = "8E97AD", "D5DBEC"
CARD_BORDER, FORMULA_BG, CONCL = "DCE1EC", "EEF1F8", "4A5470"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
slide = prs.slides.add_slide(prs.slide_layouts[6])
S = slide.shapes
PX = 13.333 / 1782  # 템플릿 스크린샷 px -> inch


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


def style_run(r, size, bold=False, color=BODY, italic=False, font=FONT, sub=False):
    r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
    r.font.color.rgb = rgb(color); r.font.name = font
    rPr = r._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None: el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", font)
    rPr.set("lang", "ko-KR"); rPr.set("altLang", "en-US")
    if sub: rPr.set("baseline", "-25000")


def bulletize(p, indent=0.15):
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
        if para.get("bullet"): bulletize(p, para.get("indent", 0.15))
    if name: tb.name = name
    return tb


def P(*runs, **kw):
    return dict(runs=list(runs), **kw)


# ───────────────────────── 템플릿 프레임 ─────────────────────────
rect(0, 37 * PX, 97 * PX, 56 * PX, fill="595959", name="title-tab")
text(0, 37 * PX, 97 * PX, 56 * PX, [P(("01", dict(size=24, bold=True, color="FFFFFF", font="Arial")))],
     anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER, name="title-num")
text(0.80, 0.16, 5.0, 0.66, [P(("연구 배경", dict(size=34, bold=True, color="3B3B3B")))],
     anchor=MSO_ANCHOR.MIDDLE, name="title")


def section_tab(y_px, right_px, label, name):
    rect(86 * PX, y_px * PX, (right_px - 86) * PX, 49 * PX, fill=SLATE, name=name)
    poly([(right_px - 60, y_px), (right_px, y_px), (right_px, y_px + 49), (right_px - 120, y_px + 49)], SLATE_D,
         name=name + "-diag")
    text(0.76, y_px * PX, 4.2, 49 * PX, [P((label, dict(size=18, bold=True, color="FFFFFF")))],
         anchor=MSO_ANCHOR.MIDDLE, name=name + "-label")


# 박스 범위 (px, 1782 기준)
S1_TAB_Y, B1_TOP, B1_BOT = 126, 175, 548
S2_TAB_Y = 573
B2_TOP, B2_BOT = S2_TAB_Y + 49, 978
LEFT_PX, RIGHT_PX = 86, 1720

section_tab(S1_TAB_Y, 650, "3. RMS 동적 설비배치 문제", "sec1-tab")
B1X, B1Y, B1W, B1H = LEFT_PX * PX, B1_TOP * PX, (RIGHT_PX - LEFT_PX) * PX, (B1_BOT - B1_TOP) * PX
rect(B1X, B1Y, B1W, B1H, fill=LAV, name="sec1-box")
section_tab(S2_TAB_Y, 470, "4. 우리의 연구", "sec2-tab")
B2X, B2Y, B2W, B2H = LEFT_PX * PX, B2_TOP * PX, (RIGHT_PX - LEFT_PX) * PX, (B2_BOT - B2_TOP) * PX
rect(B2X, B2Y, B2W, B2H, fill=BOX2, line=BORDER2, lw=3, name="sec2-box")

# ───────────────────────── 3. RMS 동적 설비배치 문제 ─────────────────────────
PAD = 0.22
LX, LW = B1X + PAD, 6.40           # 왼쪽: 정의 + 4가지 결정
RX = LX + LW + 0.30                # 오른쪽: 목적함수 카드
RW = B1X + B1W - PAD - RX

text(LX, B1Y + 0.14, LW, 0.34, [P(
    ("RMS DFLP", dict(size=17, bold=True, color=INK)),
    ("  Dynamic Facility Layout Problem · 동적 설비배치 문제", dict(size=11, color=MUTED)))],
    anchor=MSO_ANCHOR.MIDDLE, name="dflp-head")
text(LX, B1Y + 0.50, LW, 0.50, [P(
    ("기간마다 제품 구성과 생산량이 달라지는 환경에서, ", dict(size=13)),
    ("RMT에 대한 네 가지 결정을 동시에 내리는 문제", dict(size=13, bold=True, color=INK)))],
    anchor=MSO_ANCHOR.TOP, name="dflp-def")

rows = [
    ("① 구매", "어떤 구성의 RMT를 몇 대 도입할지", "구매비", False),
    ("② 배치", "각 RMT를 어느 후보 위치에 설치할지", "운반비 (거리)", True),
    ("③ 재구성", "기간 경계에서 어느 RMT의 보조 모듈을 바꿀지", "재구성비", False),
    ("④ 자재 흐름", "기간별로 어느 기계 사이에 얼마나 운반할지", "운반비 (흐름량)", True),
]
RH, RG = 0.33, 0.045
TY = B1Y + 1.03
C1W, C3W = 1.10, 1.30
C2W = LW - C1W - C3W
text(LX + C1W + C2W, TY - 0.24, C3W, 0.22, [P(("영향을 주는 비용", dict(size=10, bold=True, color=MUTED)), align=PP_ALIGN.CENTER)],
     anchor=MSO_ANCHOR.MIDDLE, name="table-costhead")
for i, (lab, desc, cost, is_mhc) in enumerate(rows):
    y = TY + i * (RH + RG)
    rect(LX, y, C1W, RH, fill=SLATE, name=f"row{i+1}-label-bg")
    text(LX, y, C1W, RH, [P((lab, dict(size=12, bold=True, color="FFFFFF")), align=PP_ALIGN.CENTER)],
         anchor=MSO_ANCHOR.MIDDLE, name=f"row{i+1}-label")
    rect(LX + C1W, y, C2W + C3W, RH, fill="FFFFFF", name=f"row{i+1}-bg")
    text(LX + C1W + 0.14, y, C2W - 0.16, RH, [P((desc, dict(size=11.5, color=BODY)))],
         anchor=MSO_ANCHOR.MIDDLE, name=f"row{i+1}-desc")
    pill = rect(LX + C1W + C2W + 0.08, y + 0.055, C3W - 0.16, RH - 0.11,
                fill=ACCENT_L if is_mhc else FORMULA_BG, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5,
                name=f"row{i+1}-cost-bg")
    text(LX + C1W + C2W + 0.08, y + 0.055, C3W - 0.16, RH - 0.11,
         [P((cost, dict(size=10, bold=True, color=ACCENT if is_mhc else INK)), align=PP_ALIGN.CENTER)],
         anchor=MSO_ANCHOR.MIDDLE, name=f"row{i+1}-cost")
note_y = TY + 4 * RH + 3 * RG + 0.06
text(LX, note_y, LW, 0.22, [P(
    ("※ 기준 모델(Saffar et al., 2025)은 ② 배치를 1기에 정하면 ", dict(size=10, color=MUTED)),
    ("전 기간 그대로 유지", dict(size=10, bold=True, color=INK)))],
    anchor=MSO_ANCHOR.MIDDLE, name="table-note")

# 오른쪽: 목적함수 카드
CY, CH = B1Y + 0.14, B1H - 0.28
rect(RX, CY, RW, CH, fill="FFFFFF", line=CARD_BORDER, lw=1, name="obj-card")
IX = 0.20
text(RX + IX, CY + 0.08, RW - 2 * IX, 0.28, [P(("목적함수  ·  총비용 최소화", dict(size=13, bold=True, color=SLATE)))],
     anchor=MSO_ANCHOR.MIDDLE, name="obj-head")
rect(RX + IX, CY + 0.40, RW - 2 * IX, 0.48, fill=FORMULA_BG, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.18,
     name="obj-formula-bg")
text(RX + IX, CY + 0.40, RW - 2 * IX, 0.48, [P(
    ("min  ", dict(size=14, bold=True, color=INK, font=MATH)),
    ("구매비 + 재구성비 + ", dict(size=14, bold=True, color=INK)),
    ("자재운반비(MHC)", dict(size=14, bold=True, color=ACCENT)), align=PP_ALIGN.CENTER)],
    anchor=MSO_ANCHOR.MIDDLE, name="obj-formula")
text(RX + IX, CY + 0.94, RW - 2 * IX, 0.40, [
    P(("MHC", dict(size=12, bold=True, color=ACCENT)),
      ("  =  단위 운반비  ×  기계 간 거리  ×  자재 흐름량", dict(size=12, color=BODY)), align=PP_ALIGN.CENTER),
    P(("모든 기간·공정 간 이동을 합산", dict(size=10, color=MUTED)), align=PP_ALIGN.CENTER)],
    anchor=MSO_ANCHOR.MIDDLE, name="obj-mhc")

# 비용 구성 막대 (Saffar 예제 2 증명된 최적해 35,775 = 구매 19,390 + 재구성 1,625 + 운반 14,760)
parts = [("구매", 19390, NEUTRAL), ("재구성", 1625, "BFC6D8"), ("운반", 14760, ACCENT)]
tot = sum(v for _, v, _ in parts)
bx, bw = RX + IX, RW - 2 * IX
text(bx, CY + 1.40, bw, 0.20, [P(("예제 2 최적해(35,775)의 비용 구성", dict(size=10, bold=True, color=MUTED)))],
     anchor=MSO_ANCHOR.MIDDLE, name="bar-title")
cx = bx
for lab, v, col in parts:
    w = bw * v / tot
    rect(cx, CY + 1.62, w, 0.24, fill=col, name=f"bar-{lab}")
    cx += w
lx = bx
for lab, v, col in parts:
    rect(lx, CY + 1.96, 0.12, 0.12, fill=col, name=f"legend-{lab}")
    t = f"{lab} {round(100 * v / tot)}%"
    wbox = 1.05 if lab != "재구성" else 1.15
    text(lx + 0.17, CY + 1.91, wbox, 0.22,
         [P((t, dict(size=10, bold=(lab == "운반"), color=ACCENT if lab == "운반" else MUTED)))],
         anchor=MSO_ANCHOR.MIDDLE, name=f"legend-{lab}-t")
    lx += wbox + 0.25
text(bx, CY + 2.17, bw, 0.26, [P(
    ("→ 운반비 41%: ", dict(size=11.5, bold=True, color=ACCENT)),
    ("기계를 어디에 두느냐가 비용을 좌우", dict(size=11.5, bold=True, color=INK)))],
    anchor=MSO_ANCHOR.MIDDLE, name="obj-takeaway")

# ───────────────────────── 4. 우리의 연구 ─────────────────────────
PAD2 = 0.24
text(B2X + PAD2, B2Y + 0.14, B2W - 2 * PAD2, 0.40, [P(
    ("Saffar(2025)의 RMS 모델(", dict(size=14, color=BODY)),
    ("모듈 재구성", dict(size=14, bold=True, color=INK)),
    (")에 고전 DFLP의 ", dict(size=14, color=BODY)),
    ("기간 간 재배치", dict(size=14, bold=True, color=ACCENT)),
    ("를 결합해, 기계 위치까지 기간별로 바꾸는 모델을 만든다", dict(size=14, color=BODY)))],
    anchor=MSO_ANCHOR.MIDDLE, name="research-lead")

steps = [
    ("기준 모델 재현", "기준", ["Saffar 식 (1)–(16) 구현", "논문 예제 1·2 최적해 증명"]),
    ("Network Flow 재정식화", "본 연구", ["기계 수명주기를 경로로 표현", "같은 해, 더 강한 LP 하한"]),
    ("Adaptive Layout 확장", "본 연구", ["기간마다 기계 위치 이동 허용", "거리 비례 이동비 반영"]),
    ("요인 실험 (108쌍)", "본 연구", ["부품·공정 겹침·기간·레이아웃", "위치 고정 대비 비용 절감 비교"]),
]
AG = 0.34
CW = (B2W - 2 * PAD2 - 3 * AG) / 4
SY = B2Y + 0.66
SH = B2Y + B2H - 0.20 - SY
for i, (title, tag, lines) in enumerate(steps):
    sx = B2X + PAD2 + i * (CW + AG)
    base = (i == 0)
    rect(sx, SY, CW, SH, fill="FFFFFF", line=CARD_BORDER, lw=1, name=f"step{i+1}-card")
    rect(sx + 0.16, SY + 0.16, 0.36, 0.36, fill=NEUTRAL if base else SLATE, shape=MSO_SHAPE.OVAL, name=f"step{i+1}-badge")
    text(sx + 0.16, SY + 0.16, 0.36, 0.36, [P((str(i + 1), dict(size=14, bold=True, color="FFFFFF", font="Arial")),
                                              align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE, name=f"step{i+1}-num")
    tw = 0.78 if base else 0.86
    rect(sx + CW - 0.16 - tw, SY + 0.21, tw, 0.26, fill=FORMULA_BG if base else ACCENT_L,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, name=f"step{i+1}-tag-bg")
    text(sx + CW - 0.16 - tw, SY + 0.21, tw, 0.26,
         [P((tag, dict(size=10, bold=True, color=MUTED if base else ACCENT)), align=PP_ALIGN.CENTER)],
         anchor=MSO_ANCHOR.MIDDLE, name=f"step{i+1}-tag")
    text(sx + 0.16, SY + 0.58, CW - 0.32, 0.34, [P((title, dict(size=14.5, bold=True, color=INK)))],
         anchor=MSO_ANCHOR.MIDDLE, name=f"step{i+1}-title")
    text(sx + 0.16, SY + 0.98, CW - 0.32, SH - 1.04,
         [P((ln, dict(size=11.5, color=BODY)), bullet=True, space_after=3) for ln in lines],
         anchor=MSO_ANCHOR.TOP, name=f"step{i+1}-body")
    if i < 3:
        rect(sx + CW + 0.07, SY + SH / 2 - 0.11, AG - 0.14, 0.22, fill=SLATE, shape=MSO_SHAPE.RIGHT_ARROW,
             name=f"step-arrow-{i+1}")

slide.notes_slide.notes_text_frame.text = (
    "[출처·근거]\n"
    "기준 모델: Saffar, Moghaddam & Huang (2025), Dynamic layout design for scalable reconfigurable manufacturing systems, "
    "IJPR 63(17), 6530–6552. 구매 변수 x에 기간 인덱스가 없어 1기 설치 위치가 전 기간 유지됨(식 2).\n"
    "비용 구성: 논문 예제 2(multi_part)를 기준 모델로 시간 제한 없이 풀어 증명한 최적해 35,775 = 구매 19,390(54.2%) + "
    "재구성 1,625(4.5%) + 자재운반 14,760(41.3%). 예제 1 최적해 22,910도 운반비 9,960(43.5%).\n"
    "고전 DFLP: Rosenblatt (1986), The dynamics of plant layout, Management Science 32(1), 76–86 — 기간 간 재배치(rearrangement)와 "
    "재배치 비용을 다루는 동적 설비배치 문제.\n"
    "요인 실험: exp_3 — 부품 1·3·5 × 공정 겹침 high·low × 기간 2·4·6 × seed 3 = 54 인스턴스 × 레이아웃 2(4×5, 5×5) = 108쌍."
)
prs.save(OUT)
print("saved", OUT)
