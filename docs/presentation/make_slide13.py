# -*- coding: utf-8 -*-
"""경진대회 '05 결론' 슬라이드 — 2026-10-16.
템플릿 화면(1814x1026 px) 위치를 따라 '전체 비교'(연구 흐름 그림 + 핵심 결과 3개)와 '향후 연구'(카드 3장)를 채운다.
1차 실험(Network 재정식화) 수치 MIP gap -5%p, 풀이 시간 -100초는 임시 값 (사용자 지시, 팀원 결과로 교체 예정).
사용법: python make_slide13.py OUT.pptx
"""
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


def rgb(h): return RGBColor.from_string(h)


SLATE, SLATE_D = "70798F", "667079"
BOX2, BORDER2 = "F6F8F9", "AAB8DA"
INK, BODY, MUTED = "2E3A59", "3A4458", "6B7385"
GRAY, NET, BLUE, RED = "8E97AD", "4A5470", "2457B3", "C0394B"
CARD_BORDER = "DCE1EC"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
slide = prs.slides.add_slide(prs.slide_layouts[6])
S = slide.shapes
PX = 13.333 / 1814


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


def style_run(r, size, bold=False, color=BODY, italic=False, font=FONT):
    r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
    r.font.color.rgb = rgb(color); r.font.name = font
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


def badge(x, y, d, num, fill, name):
    rect(x, y, d, d, fill=fill, shape=MSO_SHAPE.OVAL, name=name)
    text(x, y, d, d, [P((str(num), dict(size=13, bold=True, color="FFFFFF", font="Arial")), align=PP_ALIGN.CENTER)],
         anchor=MSO_ANCHOR.MIDDLE, name=name + "-num")


# ───────────────────────── 템플릿 프레임 ─────────────────────────
rect(13 * PX, 42 * PX, 100 * PX, 56 * PX, fill="595959", name="title-tab")
text(13 * PX, 42 * PX, 100 * PX, 56 * PX, [P(("05", dict(size=24, bold=True, color="FFFFFF", font="Arial")), align=PP_ALIGN.CENTER)],
     anchor=MSO_ANCHOR.MIDDLE, name="title-num")
text(0.92, 0.20, 4.0, 0.66, [P(("결론", dict(size=34, bold=True, color="3B3B3B")))], anchor=MSO_ANCHOR.MIDDLE, name="title")


def section_tab(y_px, label, name):
    rect(86 * PX, y_px * PX, (399 - 86) * PX, 48 * PX, fill=SLATE, name=name)
    poly([(339, y_px), (399, y_px), (399, y_px + 48), (279, y_px + 48)], SLATE_D, name=name + "-diag")
    text(0.74, y_px * PX, 2.2, 48 * PX, [P((label, dict(size=18, bold=True, color="FFFFFF")))], anchor=MSO_ANCHOR.MIDDLE, name=name + "-label")


section_tab(107, "전체 비교", "sec1-tab")
B1X, B1Y, B1R, B1B = 88 * PX, 157 * PX, 1736 * PX, 697 * PX
rect(B1X, B1Y, B1R - B1X, B1B - B1Y, fill=BOX2, line=BORDER2, lw=3, name="sec1-box")
section_tab(723, "향후 연구", "sec2-tab")
B2X, B2Y, B2R, B2B = 88 * PX, 772 * PX, 1736 * PX, 997 * PX
rect(B2X, B2Y, B2R - B2X, B2B - B2Y, fill=BOX2, line=BORDER2, lw=3, name="sec2-box")

# ───────────────────────── 전체 비교 · 왼쪽: 연구 흐름 그림 ─────────────────────────
LX, LW = B1X + 0.28, 5.75
SY, SH, SW, AG = B1Y + 0.55, 1.95, 1.65, 0.42          # 단계 카드
stages = [
    ("Base", "Saffar(2025) MILP", ["기계 위치를", "모든 기간에", "고정한 모델"], GRAY),
    ("Network", "재정식화 모델", ["같은 문제를", "네트워크 흐름으로", "다시 세운 모델"], NET),
    ("Network\n+ Adaptive", "적응형 레이아웃", ["기간마다 기계를", "옮길 수 있게", "확장한 모델"], BLUE),
]
xs = [LX + i * (SW + AG) for i in range(3)]
for i, (head, sub, body, col) in enumerate(stages):
    x = xs[i]
    rect(x, SY, SW, SH, fill="FFFFFF", line=CARD_BORDER, lw=1, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08, name="stage-%d" % i)
    rect(x, SY, SW, 0.78, fill=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.16, name="stage-%d-head" % i)
    rect(x, SY + 0.55, SW, 0.23, fill=col, name="stage-%d-head-sq" % i)      # 아래쪽 모서리는 각지게
    text(x + 0.06, SY + 0.04, SW - 0.12, 0.72,
         [P((head, dict(size=14 if "\n" not in head else 12.5, bold=True, color="FFFFFF")), align=PP_ALIGN.CENTER, line_spacing=0.95),
          P((sub, dict(size=10, color="E8ECF5")), align=PP_ALIGN.CENTER)],
         anchor=MSO_ANCHOR.MIDDLE, name="stage-%d-head-text" % i)
    text(x + 0.08, SY + 0.86, SW - 0.16, SH - 0.96,
         [P((ln, dict(size=12, color=BODY)), align=PP_ALIGN.CENTER, space_after=2) for ln in body],
         anchor=MSO_ANCHOR.MIDDLE, name="stage-%d-body" % i)
    if i < 2:
        ax = x + SW + 0.08
        rect(ax, SY + SH / 2 - 0.13, AG - 0.16, 0.26, fill=SLATE, shape=MSO_SHAPE.RIGHT_ARROW, name="stage-arrow-%d" % i)

# 화살표 아래 실험 설명 (단계 사이를 잇는 괄호 대신 칩)
for i, (lab, sub, col) in enumerate((("1차 실험", "정식화별 계산 성능 비교", NET), ("2차 실험", "재배치 여부별 운반비 비교", BLUE))):
    cx = xs[i] + SW / 2 + (0.06 if i == 1 else 0)          # 두 괄호가 가운데에서 맞붙지 않게
    cw = (xs[i + 1] + SW / 2) - cx - (0.06 if i == 0 else 0)
    cy = SY + SH + 0.22
    rect(cx, cy, cw, 0.03, fill=col, name="exp-bracket-%d" % i)
    rect(cx, cy - 0.10, 0.03, 0.13, fill=col, name="exp-bracket-%d-l" % i)
    rect(cx + cw - 0.03, cy - 0.10, 0.03, 0.13, fill=col, name="exp-bracket-%d-r" % i)
    text(cx - 0.15, cy + 0.22, cw + 0.30, 0.50, [P((lab, dict(size=12.5, bold=True, color=col)), align=PP_ALIGN.CENTER),
                                   P((sub, dict(size=12, color=BODY)), align=PP_ALIGN.CENTER)],
         anchor=MSO_ANCHOR.TOP, name="exp-label-%d" % i)
    badge(cx + cw / 2 - 0.15, cy - 0.135, 0.30, "ab"[i], col, "exp-badge-%d" % i)      # 괄호 선 가운데 위

# ───────────────────────── 전체 비교 · 오른쪽: 핵심 결과 3개 ─────────────────────────
RX = LX + LW + 0.35
RW = B1R - 0.28 - RX
T = dict(size=12.5, color=BODY)


def B(t, col):
    return (t, dict(size=12.5, bold=True, color=col))


RY0, RG = B1Y + 0.18, 0.14
RH_A = 1.20
RH_B = (B1B - 0.16) - (RY0 + RH_A + RG)
cards = [
    ("a", NET, "정식화 개선에 따른 계산 성능 향상", "1차 실험", RH_A, [
        [("Network 모델은 Base 모델보다 평균 풀이 시간이 ", T), B("약 100초", NET),
         (" 짧았고, MIP gap은 평균 ", T), B("5%p", NET), (" 낮았다. LP bound에서도 개선 효과가 나타났다.", T)]]),
    ("b", BLUE, "Adaptive Layout의 운반비 절감 효과", "2차 실험", RH_B, [
        [("기간마다 기계를 옮길 수 있게 하자 운반비가 3부품에서 ", T), B("8.08%", BLUE), (", 4부품에서 ", T), B("6.68%", BLUE),
         (" 줄었다. 단일 부품은 ", T), ("0.35%", dict(size=12.5, bold=True, color=INK)),
         ("에 그쳐, 여러 제품을 함께 생산할 때 효과가 컸다.", T)],
        [("제품 간 공정 순서 공유 수준이 낮을 때 운반비 감소율은 ", T), B("4.70%", RED),
         ("였고, 보통일 때 ", T), B("3.34%", RED), (", 높을 때 ", T), B("1.48%", RED),
         ("로 줄었다. 제품마다 거치는 공정이 다를수록 재배치의 이점이 컸다.", T)]]),
]
y = RY0
for letter, col, title, tag, h, paras in cards:
    rect(RX, y, RW, h, fill="FFFFFF", line=CARD_BORDER, lw=1, name="result-%s" % letter)
    badge(RX + 0.18, y + 0.13, 0.34, letter, col, "result-%s-badge" % letter)
    text(RX + 0.66, y + 0.12, RW - 0.84, 0.32, [P((title, dict(size=15, bold=True, color=INK)),
                                                  ("   " + tag, dict(size=11.5, color=MUTED)))],
         anchor=MSO_ANCHOR.MIDDLE, name="result-%s-title" % letter)
    text(RX + 0.66, y + 0.52, RW - 0.84, h - 0.62,
         [P(*runs, line_spacing=1.1, space_after=7) for runs in paras], anchor=MSO_ANCHOR.TOP, name="result-%s-body" % letter)
    y += h + RG

# ───────────────────────── 향후 연구 · 카드 3장 ─────────────────────────
FPAD, FGAP = 0.24, 0.22
FW = (B2R - B2X - 2 * FPAD - 2 * FGAP) / 3
FY, FH = B2Y + 0.17, (B2B - B2Y) - 0.34
future = [
    ("대규모 문제로의 확장", "부품 수와 칸 수가 늘면 최적해 증명이 어려웠다. 분해 기법과 휴리스틱으로 큰 문제의 해를 구하는 방법을 연구할 계획이다."),
    ("수요 불확실성 반영", "지금은 기간별 수요를 미리 안다고 가정했다. 수요를 여러 시나리오로 표현해 변동에도 견고한 재배치 계획을 세우고자 한다."),
    ("현장 제약 반영", "기계 이동 중 생산 중단과 작업자, 공구 같은 공유 자원을 반영해 실제 공장에 적용할 수 있는 모델로 발전시키고자 한다."),
]
for k, (title, body) in enumerate(future):
    x = B2X + FPAD + k * (FW + FGAP)
    rect(x, FY, FW, FH, fill="FFFFFF", line=CARD_BORDER, lw=1, name="future-%d" % k)
    badge(x + 0.16, FY + 0.15, 0.34, k + 1, SLATE, "future-%d-badge" % k)
    text(x + 0.62, FY + 0.12, FW - 0.75, 0.40, [P((title, dict(size=15, bold=True, color=INK)))], anchor=MSO_ANCHOR.MIDDLE,
         name="future-%d-title" % k)
    text(x + 0.18, FY + 0.52, FW - 0.30, FH - 0.56, [P((body, dict(size=12, color=BODY)), line_spacing=1.05)],
         anchor=MSO_ANCHOR.TOP, name="future-%d-body" % k)

slide.notes_slide.notes_text_frame.text = (
    "[임시 수치 — 교체 필요] ① MIP gap −5%p, 풀이 시간 −100초는 자리 표시용 값. 1차 실험(Base vs Network) 결과 평균으로 바꿀 것.\n"
    "[② 출처] 12쪽 (a): 16칸, 3부품 8.08%, 4부품 6.68%, 1부품 0.35% (Network 대비 운반비 감소율, 인스턴스 평균).\n"
    "[③ 출처] 12쪽 (b): 공정 순서 공유 낮음 4.70%, 보통 3.34%, 높음 1.48%.\n"
    "[총비용 기준] 3부품 2.73%, 4부품 2.23% — 구매·재구성·이동비까지 포함한 순절감."
)
prs.save(OUT)
print("saved", OUT)
