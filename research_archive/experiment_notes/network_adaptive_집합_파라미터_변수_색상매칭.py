from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).with_name("network_adaptive_집합_파라미터_변수_색상매칭.png")
W, H = 1920, 1080
FONT_DIR = Path("/Users/miles/Library/Fonts")
COLORS = {
    "dark": "#566575",
    "blue": "#55A9DF",
    "indigo": "#5966C6",
    "purple": "#A23CC5",
    "teal": "#2BA99F",
    "text": "#111111",
    "muted": "#4D5A68",
    "border": "#AABFE3",
    "pale": "#F8FAFC",
}


def font(size, weight="regular"):
    names = {"regular": "NotoSansKR-Regular.ttf", "medium": "NotoSansKR-Medium.ttf", "black": "NotoSansKR-Black.ttf"}
    return ImageFont.truetype(FONT_DIR / names[weight], size)


def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def section(draw, box, title, color):
    x1, y1, x2, y2 = box
    rounded(draw, box, 4, "#FFFFFF", COLORS["border"], 3)
    draw.polygon([(x1, y1), (x1 + 430, y1), (x1 + 390, y1 + 47), (x1, y1 + 47)], fill=COLORS["dark"])
    draw.text((x1 + 17, y1 + 8), title, font=font(22, "black"), fill="white")
    draw.line((x1 + 34, y1 + 65, x1 + 34, y2 - 20), fill=color, width=7)


def row(draw, x, y, symbol, desc, color=COLORS["text"], size=18, symbol_width=90):
    draw.text((x, y), symbol, font=font(size, "medium"), fill=color)
    draw.text((x + symbol_width, y), desc, font=font(size), fill=COLORS["muted"])


img = Image.new("RGB", (W, H), "#FFFFFF")
draw = ImageDraw.Draw(img)

# Header
draw.rectangle((22, 22, 381, 93), fill="#575B60")
draw.text((50, 31), "03 해결방법", font=font(40, "black"), fill="white")
draw.polygon([(72, 101), (610, 101), (560, 148), (72, 148)], fill=COLORS["dark"])
draw.text((102, 108), "2. 집합·파라미터·결정변수", font=font(25, "medium"), fill="white")
draw.text((1640, 43), "02. Modeling", font=font(25, "medium"), fill="#515B65")
draw.line((1640, 83, 1818, 83), fill="#A7C9E9", width=5)

# Outer frame
rounded(draw, (70, 165, 1850, 1030), 2, "#FFFFFF", COLORS["border"], 6)

# Sets / Parameters
section(draw, (98, 190, 930, 500), "집합 (Sets)", COLORS["blue"])
sets = [
    ("P", "RMT를 설치할 수 있는 위치의 집합"),
    ("J", "가능한 RMT configuration의 집합"),
    ("L", "생산 operation의 집합"),
    ("T", "생산 period의 집합"),
    ("F", "가능한 configuration-operation pair의 집합"),
    ("A", "operation 간 순서를 나타내는 공정 Arc의 집합"),
    ("E", "마지막 상태와 연결되는 Sink Arc의 집합"),
]
for i, (sym, desc) in enumerate(sets):
    row(draw, 140, 270 + i * 29, sym, desc, COLORS["blue"], 18, 72)

section(draw, (990, 190, 1822, 500), "파라미터 (Parameters)", COLORS["purple"])
params = [
    ("C_j", "configuration j를 가진 RMT의 구매비용"),
    ("R_jk", "configuration j에서 k로 변경하는 재구성비용"),
    ("B_jl", "configuration j의 operation l 생산률"),
    ("D_pq", "위치 p와 q 사이의 거리"),
    ("gamma_pq", "위치 p에서 q로 이동하는 relocation 비용"),
    ("h", "단위거리·단위물량당 material handling cost"),
    ("Q_abt", "period t의 operation Arc (a,b) 수요"),
]
for i, (sym, desc) in enumerate(params):
    row(draw, 1030, 270 + i * 29, sym, desc, COLORS["purple"], 18, 125)

# Variables
section(draw, (98, 520, 1822, 865), "결정변수 (Decision Variables)", COLORS["teal"])
left = [
    ("x_pjl", "위치 p에서 configuration j를 구매하고 l로 시작하면 1"),
    ("s_pjlt", "period t에 p에서 (j,l) 상태를 선택하면 1"),
    ("z_pqtjlkm", "period t-1의 (p,j,l)에서 (q,k,m)으로 전이하면 1"),
]
right = [
    ("e_pjl", "마지막 period의 (p,j,l) 상태가 Sink로 종료되면 1"),
    ("v_plt", "period t에 p에서 operation l을 처리한 양"),
    ("f_paqbt", "period t에 a→b 공정물량이 p→q로 이동한 양"),
]
for i, (sym, desc) in enumerate(left):
    row(draw, 140, 605 + i * 58, sym, desc, COLORS["teal"], 18, 155)
for i, (sym, desc) in enumerate(right):
    row(draw, 990, 605 + i * 58, sym, desc, COLORS["teal"], 18, 155)
draw.text((140, 790), "x, s, z, e ∈ {0,1}", font=font(19, "medium"), fill=COLORS["indigo"])
draw.text((990, 790), "v, f ≥ 0", font=font(19, "medium"), fill=COLORS["indigo"])

# Transition index set
section(draw, (98, 885, 1822, 1007), "전이 Arc 인덱스 집합", COLORS["indigo"])
draw.text((140, 940), "Z = { (p,q,t,j,l,k,m) | p,q∈P, t∈T\\{1}, (j,l),(k,m)∈F, machine(j)=machine(k), R_jk 정의됨 }", font=font(17, "medium"), fill=COLORS["indigo"])

img.save(OUT, dpi=(180, 180))
print(OUT)
