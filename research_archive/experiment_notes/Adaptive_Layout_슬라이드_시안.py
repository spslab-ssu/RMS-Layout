from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).with_name("Adaptive_Layout_슬라이드_시안.png")
W, H = 1920, 1080
BG = "#F7F8FA"
NAVY = "#4E5E73"
BLUE = "#1674D1"
LIGHT_BLUE = "#59A8D8"
PALE_BLUE = "#DCEAF6"
TEXT = "#111111"
MUTED = "#55606C"
GRID = "#C6CCD3"
RED = "#D94732"
FONT_DIR = Path("/Users/miles/Library/Fonts")

def font(size, weight="regular"):
    names = {"regular": "NotoSansKR-Regular.ttf", "medium": "NotoSansKR-Medium.ttf", "black": "NotoSansKR-Black.ttf"}
    return ImageFont.truetype(FONT_DIR / names[weight], size)

def centered(draw, box, text, f, fill=TEXT):
    x1, y1, x2, y2 = box
    bb = draw.textbbox((0, 0), text, font=f)
    draw.text(((x1 + x2 - bb[2] + bb[0]) / 2, (y1 + y2 - bb[3] + bb[1]) / 2 - 2), text, font=f, fill=fill)

def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)

def draw_grid(draw, box, moved=False):
    x1, y1, x2, y2 = box
    cols, rows, gap = 3, 4, 18
    cw = (x2 - x1 - gap * (cols - 1)) / cols
    ch = (y2 - y1 - gap * (rows - 1)) / rows
    labels = {(0, 0): "RMT 1", (1, 0): "RMT 2", (2, 0): "RMT 3", (0, 1): "RMT 5", (0, 2): "RMT 9", (2, 3): "RMT 15"}
    if moved:
        labels = {(2, 0): "RMT 3", (0, 1): "RMT 5", (1, 1): "RMT 1", (0, 2): "RMT 9", (1, 2): "RMT 2", (2, 3): "RMT 15"}
    for row in range(rows):
        for col in range(cols):
            xa, ya = x1 + col * (cw + gap), y1 + row * (ch + gap)
            changed = moved and (col, row) in {(1, 1), (1, 2)}
            draw.rectangle((xa, ya, xa + cw, ya + ch), fill="#FFFFFF", outline=RED if changed else GRID, width=4 if changed else 3)
            label = labels.get((col, row), "")
            if label:
                centered(draw, (xa, ya, xa + cw, ya + ch), label, font(21, "medium"))

img = Image.new("RGB", (W, H), BG)
draw = ImageDraw.Draw(img)

# Header
draw.rectangle((22, 22, 133, 106), fill="#5A5A5A")
draw.text((52, 31), "03", font=font(54, "black"), fill="white")
draw.text((145, 30), "해결방법", font=font(56, "black"), fill="#4A4A4A")
draw.polygon([(38, 136), (495, 136), (445, 188), (38, 188)], fill=NAVY)
draw.text((58, 143), "2. Adaptive Layout", font=font(33, "medium"), fill="white")

# Main frame and claim
rounded(draw, (44, 205, 1876, 1015), 2, "#FFFFFF", "#AABFE3", 6)
draw.text((78, 235), "기존 RMS는 RMT 기능은 재구성할 수 있지만,", font=font(34, "black"), fill=TEXT)
draw.text((78, 280), "설치 위치는 기간 동안 고정된다.", font=font(34, "black"), fill=TEXT)
draw.text((676, 280), "본 연구는 생산조건 변화에 따라 RMT의 위치까지 조정한다.", font=font(34, "black"), fill=BLUE)
draw.text((78, 333), "Period별 생산 흐름에 맞춰 RMT 배치를 재구성하고, 이동에 따른 비용과 MHC를 함께 비교한다.", font=font(23, "medium"), fill=MUTED)

# Period comparison
rounded(draw, (90, 395, 1830, 750), 10, "#FFFFFF", "#B7C0C9", 3)
rounded(draw, (180, 420, 760, 470), 4, LIGHT_BLUE)
rounded(draw, (1160, 420, 1740, 470), 4, LIGHT_BLUE)
centered(draw, (180, 420, 760, 470), "Period t", font(27, "black"))
centered(draw, (1160, 420, 1740, 470), "Period t+1", font(27, "black"))
draw_grid(draw, (205, 510, 735, 700))
draw_grid(draw, (1185, 510, 1715, 700), True)
draw.polygon([(825, 575), (875, 575), (875, 550), (945, 610), (875, 670), (875, 645), (825, 645)], fill="#82B6E8")
centered(draw, (790, 675, 980, 725), "생산조건 변화", font(20, "medium"), BLUE)

# Adaptive core panel below the period comparison
rounded(draw, (90, 775, 1830, 900), 10, "#F8FAFC", "#B7C0C9", 3)
draw.text((120, 795), "Adaptive Layout의 핵심", font=font(24, "black"), fill=NAVY)
draw.line((120, 840, 430, 840), fill=PALE_BLUE, width=8)
items = [(530, "01  변화 감지", "Period별 수요·작업순서 변화", BLUE), (950, "02  위치 재조정", "공정 흐름에 맞춰 RMT 이동", RED), (1370, "03  비용 비교", "이동비용과 MHC를 함께 최소화", BLUE)]
for x, title, desc, color in items:
    draw.ellipse((x, 810, x + 25, 835), fill=color)
    draw.text((x + 45, 801), title, font=font(20, "black"), fill=TEXT)
    draw.text((x + 45, 838), desc, font=font(17), fill=MUTED)

# Formula bridge
rounded(draw, (90, 925, 1830, 995), 8, PALE_BLUE)
centered(draw, (120, 935, 510, 985), "기존 Network:  p_prev = p_next", font(20, "medium"), BLUE)
draw.line((600, 938, 600, 982), fill="#A8C5DD", width=3)
centered(draw, (650, 935, 1060, 985), "Adaptive:  p_prev, p_next ∈ P", font(20, "medium"), BLUE)
draw.line((1140, 938, 1140, 982), fill="#A8C5DD", width=3)
centered(draw, (1190, 935, 1800, 985), "z_{pqtjlkm}: p → q 위치 이동", font(20, "medium"), RED)

img.save(OUT, dpi=(180, 180))
print(OUT)
