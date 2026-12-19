# 四維高中招生「旅程篇」— 30 秒、9:16、純音樂＋斜貼字卡
# 手法參考：立體書開場、Q 版學生帶路逛校園、數字字卡、前半探索後半發光、白底校徽收尾
# 用法：python3 journey.py v1               → 輸出 成果/旅程篇/旅程篇_v1.mp4
#       python3 journey.py preview DIR T1 T2 … → 輸出指定秒數的靜態畫面
import math, os, random, subprocess, sys, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make import (C, F, A, clamp, ease, eob, star, LOGO, GIRL, BOY, QR,
                  RED, GREEN, GOLD, INK, SOFT, WHITE, FB, W, H, S, FPS)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(ROOT, "成果", "旅程篇")
DUR = 30.0
N = int(DUR * FPS)
BEAT = 0.5          # 120 BPM
SR = 48000
BLUE = (40, 110, 200); CREAM = (255, 248, 236); NAVY = (25, 30, 85)

# 段落：開始秒數
T_BOOK, T_DAY, T_PROG, T_NIGHT, T_STAR, T_FIRE, T_END = 0, 3.5, 8.0, 12.5, 17.0, 22.0, 26.0


# ---------------- 斜貼字卡 ----------------
_stk = {}
def sticker_img(lines, border):
    key = (tuple(lines), border)
    if key in _stk: return _stk[key]
    pad, gap = 34, 12
    ws = [F(sz).getlength(t) / S for t, sz, _ in lines]
    w = max(ws) + pad * 2
    h = sum(sz * 1.15 for _, sz, _ in lines) + gap * (len(lines) - 1) + pad * 1.4
    im = Image.new("RGBA", (int((w + 16) * S), int((h + 16) * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10 * S, 12 * S, (w + 10) * S, (h + 12) * S], radius=18 * S, fill=(0, 0, 0, 70))
    d.rounded_rectangle([0, 0, w * S, h * S], radius=18 * S, fill=WHITE + (255,), outline=border + (255,), width=6 * S)
    y = pad * 0.7
    for t, sz, col in lines:
        d.text((w / 2 * S, (y + sz * 0.575) * S), t, font=F(sz), fill=col + (255,), anchor="mm")
        y += sz * 1.15 + gap
    _stk[key] = im
    return im


def sticker(c, x, y, lines, q, rot=-4, border=RED):
    if q <= 0.01: return
    im = sticker_img(lines, border)
    im = im.resize((max(1, int(im.width * q)), max(1, int(im.height * q))), Image.BICUBIC)
    im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    c.im.alpha_composite(im, (int(x * S - im.width / 2), int(y * S - im.height / 2)))


def pop(t, t0, d=0.35): return eob((t - t0) / d)


# ---------------- 背景（白天↔夜晚） ----------------
def grad(top, bot):
    y = np.linspace(0, 1, H)[:, None, None]
    g = np.broadcast_to(np.array(top) + (np.array(bot) - np.array(top)) * y, (H, W, 3))
    return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), "RGB")

BGS = None
def bgs():
    global BGS
    if BGS is None:
        BGS = {"day": grad((110, 195, 255), (215, 242, 255)), "night": grad((18, 22, 70), (80, 55, 140)),
               "book": grad((255, 236, 214), (255, 214, 196)), "white": Image.new("RGB", (W, H), WHITE)}
    return BGS


STARS = [(random.Random(i).uniform(0, W), random.Random(i + 77).uniform(260, 1000), random.Random(i + 5).uniform(2, 5))
         for i in range(70)]


# ---------------- 校園場景（平面插畫風） ----------------
def campus(c, off, night, t, students=None):
    """off：鏡頭水平位移（世界座標），night：0=白天 1=夜晚"""
    def X(x, par=1.0): return x - off * par
    def mix(a, b): return tuple(int(a[k] + (b[k] - a[k]) * night) for k in range(3))
    if night > 0:
        for sx, sy, r in STARS:
            tw = 0.5 + 0.5 * math.sin(t * 3 + sx)
            c.circle(sx, sy, r, fill=A(WHITE, night * (0.4 + 0.6 * tw)))
        c.circle(870, 420, 60, fill=A((255, 240, 180), night))
        c.circle(895, 405, 52, fill=A(mix((150, 200, 255), (30, 35, 90)), night))
    else:
        c.circle(880, 430, 70, fill=A((255, 220, 90)))
    # 雲（白天）
    for cx, cy in ((200, 470), (640, 380), (1150, 520)):
        x = X(cx, 0.15) + (t * 12) % 60
        for dx, r in ((-50, 40), (0, 58), (55, 42)):
            c.circle(x + dx, cy, r, fill=A(WHITE, 0.9 * (1 - night)))
    # 中央山脈
    c.poly([(X(-200, .3), 1060), (X(80, .3), 820), (X(330, .3), 950), (X(600, .3), 760), (X(900, .3), 930),
            (X(1150, .3), 800), (X(1500, .3), 1060)], A(mix((90, 160, 150), (35, 50, 95))))
    c.poly([(X(-200, .5), 1080), (X(200, .5), 930), (X(520, .5), 1010), (X(850, .5), 900), (X(1250, .5), 1000),
            (X(1700, .5), 1080)], A(mix((70, 140, 110), (30, 45, 80))))
    # 地面
    c.rect(-10, 1060, W + 10, H + 10, fill=A(mix((130, 205, 120), (30, 70, 60))))
    c.rect(-10, 1300, W + 10, 1420, fill=A(mix((215, 210, 200), (60, 60, 85))))
    # 校舍主體
    bx0, bx1 = X(120), X(1560)
    c.rect(bx0, 820, bx1, 1110, fill=A(mix((252, 242, 225), (70, 70, 110))))
    c.rect(bx0 - 15, 800, bx1 + 15, 840, fill=A(mix(RED, (120, 30, 40))), r=8)
    for row in range(3):
        for k in range(20):
            wx = 170 + k * 70
            if 760 < wx < 920: continue
            lit = night > 0.3 and (k * 7 + row * 3) % 5 != 0
            col = mix((150, 205, 240), (255, 220, 120)) if lit else mix((150, 205, 240), (45, 50, 85))
            c.rect(X(wx), 870 + row * 78, X(wx) + 42, 870 + row * 78 + 46, fill=A(col), r=6)
    # 中央塔樓＋校徽
    tx = X(840)
    c.rect(tx - 95, 640, tx + 95, 1110, fill=A(mix(CREAM, (80, 80, 125))))
    c.poly([(tx - 115, 650), (tx + 115, 650), (tx, 560)], A(mix(RED, (120, 30, 40))))
    c.circle(tx, 735, 62, fill=A(WHITE, 0.95))
    c.paste(LOGO, tx, 735, 82)
    c.rect(tx - 40, 1010, tx + 40, 1110, fill=A(mix((120, 80, 60), (50, 40, 50))), r=10)
    # 旗桿
    fx = X(560)
    c.rect(fx - 4, 600, fx + 4, 1110, fill=A(mix((200, 200, 205), (110, 110, 130))))
    wav = math.sin(t * 4) * 8
    c.poly([(fx + 4, 610), (fx + 110, 625 + wav), (fx + 4, 680)], A(mix(RED, (150, 40, 50))))
    # 樹
    for wx, sz in ((60, 1.0), (330, 0.8), (1290, 1.1), (1500, 0.9), (1720, 1.0)):
        x = X(wx, 1.15)
        c.rect(x - 9 * sz, 1110, x + 9 * sz, 1230, fill=A(mix((140, 95, 60), (60, 45, 40))))
        for dx, dy, r in ((0, -10, 70), (-50, 30, 55), (50, 30, 55)):
            c.circle(x + dx * sz, 1110 + dy * sz, r * sz, fill=A(mix((60, 170, 90), (25, 80, 60))))
    # 校門
    for gx in (650, 1030):
        c.rect(X(gx, 1.15) - 28, 1110, X(gx, 1.15) + 28, 1320, fill=A(mix((235, 225, 210), (90, 90, 120))), r=6)
    gx0, gx1 = X(650, 1.15), X(1030, 1.15)
    c.rect(gx0 - 40, 1090, gx1 + 40, 1160, fill=A(mix(RED, (150, 35, 45))), r=14)
    c.text((gx0 + gx1) / 2, 1125, "花蓮縣四維高級中學", 38, A(WHITE))
    if students: students(c)


# ---------------- 轉場 ----------------
def page_wipe(c, t, tc):
    """課本翻頁：以 tc 為中點，0.5 秒內從右掃到左"""
    u = (t - (tc - 0.25)) / 0.5
    if not 0 <= u <= 1: return
    X0 = 1080 - (1080 + 1300) * ease(u)
    sk = 120
    c.poly([(X0 + 30, 0), (X0 + 1330, 0), (X0 + 1330 - sk, H), (X0 + 30 - sk, H)], (0, 0, 0, 60))
    c.poly([(X0, 0), (X0 + 1300, 0), (X0 + 1300 - sk, H), (X0 - sk, H)], A(CREAM))
    for k in range(30):
        y = 120 + k * 62
        xa = X0 + 80 - sk * y / H; xb = X0 + 1220 - sk * y / H
        c.line([(xa, y), (xb, y)], A((200, 220, 240), 0.8), 3)
    xm = X0 + 60 - sk * 0.5
    c.line([(X0 + 60, 0), (X0 + 60 - sk, H)], A((235, 120, 120), 0.8), 4)


def flash(t, tc, up=0.12, down=0.35):
    if tc - up <= t < tc: return (t - (tc - up)) / up
    if tc <= t < tc + down: return 1 - (t - tc) / down
    return 0.0


# ---------------- 各段 ----------------
def seg_book(c, lt):
    # 書本闔起 → 翻開 → 校舍立體彈出
    o = ease((lt - 0.3) / 0.8)            # 翻開進度
    cx, cy = 540, 1000
    bw, bh = 400, 520
    c.poly([(cx - bw - 10, cy + bh / 2 + 30), (cx + bw + 10, cy + bh / 2 + 30), (cx + bw, cy + bh / 2 + 60), (cx - bw, cy + bh / 2 + 60)], (0, 0, 0, 40))
    if o < 0.5:
        # 封面（由右往左翻起）
        k = 1 - o * 2
        c.rect(cx, cy - bh / 2, cx + bw, cy + bh / 2, fill=A(CREAM), r=10)
        x1 = cx + bw * k
        c.poly([(cx, cy - bh / 2), (x1, cy - bh / 2 - 20 * (1 - k)), (x1, cy + bh / 2 + 20 * (1 - k)), (cx, cy + bh / 2)], A(RED))
        if k > 0.6:
            a = (k - 0.6) / 0.4
            c.paste(LOGO, cx + bw * k / 2, cy - 60, 170 * k, alpha=a)
            c.text(cx + bw * k / 2, cy + 110, "四維招生手冊", 40 * k + 1, A(WHITE, a))
    else:
        k = (o - 0.5) * 2
        c.rect(cx - bw * k, cy - bh / 2, cx, cy + bh / 2, fill=A(CREAM), r=10)
        c.rect(cx, cy - bh / 2, cx + bw, cy + bh / 2, fill=A(CREAM), r=10)
        c.line([(cx, cy - bh / 2), (cx, cy + bh / 2)], A((220, 200, 180)), 6)
        for j in range(7):
            y = cy - bh / 2 + 60 + j * 65
            c.line([(cx - bw * k + 40, y), (cx - 30, y)], A((210, 225, 240)), 3)
            c.line([(cx + 30, y), (cx + bw - 40, y)], A((210, 225, 240)), 3)
    # 立體彈出：校舍、塔樓、樹、星星
    p = pop(lt, 1.2, 0.5)
    if p > 0:
        base = cy - 40
        c.rect(cx - 330, base - 200 * p, cx + 330, base, fill=A((252, 242, 225)), outline=A(INK), w=4)
        c.rect(cx - 345, base - 215 * p, cx + 345, base - 185 * p, fill=A(RED), r=6)
        for k in range(8):
            for row in range(2):
                if p > 0.7: c.rect(cx - 300 + k * 78, base - 165 * p + row * 75, cx - 260 + k * 78, base - 125 * p + row * 75, fill=A((150, 205, 240)), r=5)
        c.rect(cx - 85, base - 380 * p, cx + 85, base, fill=A(CREAM), outline=A(INK), w=4)
        c.poly([(cx - 105, base - 370 * p), (cx + 105, base - 370 * p), (cx, base - 460 * p)], A(RED))
        c.circle(cx, base - 300 * p, 52 * p, fill=A(WHITE))
        c.paste(LOGO, cx, base - 300 * p, 70 * p + 1)
        for k, (dx, r) in enumerate(((-390, 60), (390, 70))):
            q = pop(lt, 1.4 + k * 0.15, 0.4)
            c.rect(cx + dx - 8, base - 120 * q, cx + dx + 8, base, fill=A((140, 95, 60)))
            c.circle(cx + dx, base - 140 * q, r * q, fill=A((60, 170, 90)))
        for k in range(8):
            ang = math.radians(-160 + k * 20)
            d = 420 + 40 * math.sin(lt * 4 + k)
            q = pop(lt, 1.6 + k * 0.05, 0.4)
            star(c, cx + math.cos(ang) * d, base - 260 + math.sin(ang) * d * 0.7, 18 * q, [GOLD, RED, GREEN][k % 3], q, rot=lt * 90)
    sticker(c, 540, 420, [("跟著我們", 52, GREEN), ("逛四維！", 76, RED)], pop(lt, 2.0), rot=-5)
    return (540, 900)


def seg_day(c, lt, t):
    off = 380 * ease(lt / 4.5)
    def studs(c):
        wx = 120 + 260 * ease(lt / 3.0)
        stp = abs(math.sin(lt * 2 * math.pi)) * 14
        c.paste(GIRL, wx, 1345 - stp, 300)
        c.paste(BOY, wx + 160, 1345 - abs(math.sin(lt * 2 * math.pi + 1.2)) * 14, 305)
    campus(c, off, 0, t, studs)
    sticker(c, 360, 470, [("普通科 × 綜合高中", 50, RED)], pop(lt, 1.0), rot=-4)
    sticker(c, 690, 590, [("兩條路，都精彩！", 42, GREEN)], pop(lt, 2.0), rot=3, border=GREEN)
    return (540, 900)


PANELS = [("商業類", "資料處理・電子商務・應用日語", RED, "biz"),
          ("工業類", "電機技術・電子技術・資訊技術", BLUE, "ind"),
          ("觀光餐飲", "觀光餐飲學程", GREEN, "food")]

def icon(c, kind, x, y, s, t):
    if kind == "biz":
        c.rect(x - 70 * s, y - 55 * s, x + 70 * s, y + 35 * s, fill=A(WHITE), r=10 * s)
        c.rect(x - 58 * s, y - 43 * s, x + 58 * s, y + 23 * s, fill=A((60, 70, 110)), r=6 * s)
        for k in range(4):
            hgt = (20 + 12 * k + 6 * math.sin(t * 6 + k)) * s
            c.rect(x - 45 * s + k * 26 * s, y + 15 * s - hgt, x - 28 * s + k * 26 * s, y + 15 * s, fill=A(GOLD))
        c.rect(x - 20 * s, y + 35 * s, x + 20 * s, y + 55 * s, fill=A(WHITE))
        c.rect(x - 55 * s, y + 55 * s, x + 55 * s, y + 65 * s, fill=A(WHITE), r=4 * s)
    elif kind == "ind":
        r = 55 * s; rot = t * 90
        for k in range(8):
            a = math.radians(rot + k * 45)
            c.circle(x + math.cos(a) * r, y + math.sin(a) * r, 18 * s, fill=A(WHITE))
        c.circle(x, y, r, fill=A(WHITE)); c.circle(x, y, 22 * s, fill=A(BLUE))
        c.poly([(x + 60 * s, y - 90 * s), (x + 30 * s, y - 20 * s), (x + 55 * s, y - 20 * s), (x + 35 * s, y + 40 * s),
                (x + 90 * s, y - 40 * s), (x + 65 * s, y - 40 * s), (x + 85 * s, y - 90 * s)], A(GOLD))
    else:
        c.circle(x - 30 * s, y - 60 * s, 30 * s, fill=A(WHITE)); c.circle(x + 30 * s, y - 60 * s, 30 * s, fill=A(WHITE))
        c.circle(x, y - 75 * s, 34 * s, fill=A(WHITE))
        c.rect(x - 45 * s, y - 55 * s, x + 45 * s, y - 15 * s, fill=A(WHITE))
        c.rect(x - 75 * s, y + 5 * s, x + 75 * s, y + 60 * s, fill=A(WHITE), r=14 * s)
        c.rect(x - 95 * s, y + 15 * s, x - 75 * s, y + 30 * s, fill=A(WHITE), r=6 * s)
        c.rect(x + 75 * s, y + 15 * s, x + 95 * s, y + 30 * s, fill=A(WHITE), r=6 * s)
        for k in range(3):
            yy = y - 5 * s - ((t * 60 + k * 20) % 50) * s
            c.circle(x - 30 * s + k * 30 * s, yy, 7 * s, fill=A(WHITE, 0.7))


def seg_prog(c, lt, t):
    c.rect(-10, -10, W + 10, H + 10, fill=A((255, 246, 232)))
    for i, (name, items, col, kind) in enumerate(PANELS):
        t0 = 0.1 + i * BEAT
        k = ease((lt - t0) / 0.35)
        if k <= 0: continue
        y0 = 470 + i * 275; y1 = y0 + 255; sk = 40
        dx = (1 - k) * (W if i % 2 == 0 else -W)
        c.poly([(40 + dx, y0 + sk), (1040 + dx, y0), (1040 + dx, y1 - sk), (40 + dx, y1)], A(col))
        icon(c, kind, 210 + dx, (y0 + y1) / 2, 1.0, t)
        c.text(380 + dx, (y0 + y1) / 2 - 30, name, 56, A(WHITE), anchor="lm")
        c.text(380 + dx, (y0 + y1) / 2 + 42, items, 30, A(WHITE), anchor="lm")
    sticker(c, 540, 390, [("3 大類・7 學程", 64, RED)], pop(lt, 1.6), rot=-4)
    sticker(c, 690, 1370, [("動手學・考證照", 46, GREEN)], pop(lt, 2.6), rot=4, border=GREEN)
    c.paste(GIRL, 150, 1390 + math.sin(lt * 4) * 6, 220 * pop(lt, 2.2) + 1)
    return (540, 900)


def seg_night(c, lt, t):
    night = ease((lt - 0.3) / 1.4)
    def studs(c):
        c.paste(GIRL, 300, 1345 + math.sin(lt * 4) * 6, 300)
        c.paste(BOY, 470, 1345 + math.sin(lt * 4 + 1) * 6, 305)
    campus(c, 380 + 40 * ease(lt / 4.5), night, t, studs)
    # 從塔樓升起的一顆星（衝刺繁星）
    if lt > 2.0:
        u = ease((lt - 2.0) / 1.2)
        sx, sy = 460 + 200 * u, 560 - 260 * u
        for k in range(6):
            c.circle(sx - k * 18 * u, sy + k * 24 * u, (14 - k * 2), fill=A(GOLD, 0.6 - k * 0.1))
        star(c, sx, sy, 40 + 20 * math.sin(t * 6), GOLD, rot=t * 80)
    sticker(c, 540, 470, [("普通科", 46, GREEN), ("一路衝刺繁星！", 58, RED)], pop(lt, 1.5), rot=-4)
    return (540, 900)


def seg_star(c, lt, t):
    c.rect(-10, -10, W + 10, H + 10, fill=A(NAVY))
    # 放射光芒
    cx, cy = 540, 860
    for k in range(18):
        a0 = math.radians(k * 20 + t * 25); a1 = a0 + math.radians(9)
        c.poly([(cx, cy), (cx + math.cos(a0) * 1500, cy + math.sin(a0) * 1500), (cx + math.cos(a1) * 1500, cy + math.sin(a1) * 1500)],
               A([GOLD, (255, 120, 120), (120, 220, 170)][k % 3], 0.22))
    for k in range(40):
        rnd = random.Random(k); ang = rnd.uniform(0, 2 * math.pi); sp = rnd.uniform(200, 700)
        d = (sp * ((lt * 0.5 + rnd.random()) % 1.0))
        star(c, cx + math.cos(ang) * d, cy + math.sin(ang) * d, rnd.uniform(6, 14), GOLD, 0.8, rot=t * 100)
    sticker(c, 540, 500, [("115 年繁星推薦", 60, RED)], pop(lt, 0.2), rot=-3)
    for i, (x, n, lab, col) in enumerate(((310, 19, "大學繁星", RED), (770, 13, "科大繁星", GREEN))):
        q = pop(lt, 0.7 + i * BEAT, 0.4)
        if q <= 0: continue
        c.circle(x, 860, 190 * q, fill=A(WHITE))
        c.circle(x, 860, 175 * q, fill=A(col))
        v = int(round(n * ease((lt - 0.8 - i * BEAT) / 1.2)))
        c.text(x - 15, 835, str(v), 150 * q + 1, A(WHITE))
        c.text(x + 95, 875, "人", 46 * q + 1, A(WHITE))
        c.text(x, 950, lab, 38 * q + 1, A(WHITE))
    for j, nm in enumerate(["國立臺灣大學", "國立政治大學", "國立臺灣科技大學"]):
        sticker(c, [300, 760, 540][j], [1120, 1120, 1235][j], [(nm, 38, INK)], pop(lt, 2.5 + j * BEAT), rot=[-3, 3, -2][j], border=GOLD)
    c.text(540, 1335, "資料來源：花蓮縣四維高級中學官網「歷年榜單」", 22, A((200, 200, 230), clamp(lt * 2)))
    return (540, 860)


FIRE = [(0.0, 300, 560, GOLD), (0.5, 780, 480, RED), (1.0, 540, 380, (120, 220, 170)), (1.5, 220, 430, (255, 160, 200)),
        (2.0, 850, 600, GOLD), (2.5, 480, 520, (130, 190, 255)), (3.0, 700, 360, RED), (3.5, 330, 650, GOLD)]

def seg_fire(c, lt, t):
    def studs(c):
        jump = lambda ph: abs(math.sin((lt + ph) * math.pi * 2)) * 40
        c.paste(GIRL, 330, 1350 - jump(0), 300)
        c.paste(BOY, 750, 1350 - jump(0.25), 305)
    campus(c, 420, 1.0, t, studs)
    for t0, x, y, col in FIRE:
        u = lt - t0
        if not 0 <= u < 1.6: continue
        if u < 0.25:
            c.circle(x, y + 500 * (1 - u / 0.25), 6, fill=A(WHITE))
            continue
        v = u - 0.25; r = 200 * (1 - math.exp(-v * 4)); a = clamp(1.2 - v / 1.3)
        for k in range(24):
            ang = math.radians(k * 15)
            px, py = x + math.cos(ang) * r, y + math.sin(ang) * r + 40 * v * v
            c.line([(x + math.cos(ang) * r * 0.75, y + math.sin(ang) * r * 0.75 + 40 * v * v), (px, py)], A(col, a), 6)
            c.circle(px, py, 6, fill=A(WHITE, a))
    sticker(c, 540, 770, [("三年後", 50, GREEN), ("換你發光！", 84, RED)], pop(lt, 0.4, 0.4), rot=-4)
    sticker(c, 540, 1000, [("免試早鳥　115/12/1－116/3/31", 36, INK)], pop(lt, 1.5), rot=2, border=GOLD)
    return (540, 900)


def seg_end(c, lt, t):
    q = pop(lt, 0.15, 0.45)
    c.paste(LOGO, 540, 560, 300 * q + 1)
    c.text(540, 780, "花蓮縣四維高級中學", 64, A(RED, clamp((lt - 0.4) * 3)))
    sticker(c, 540, 880, [("選擇四維，大有可為", 48, GREEN)], pop(lt, 0.7), rot=-2, border=GREEN)
    k = clamp((lt - 1.1) * 3)
    if k > 0:
        c.rect(150, 990, 930, 1260, fill=A((255, 246, 236), k), outline=A(RED, k), w=4, r=30)
        c.paste(QR, 280, 1125, 220, alpha=k)
        c.text(420, 1060, "掃描看招生資訊", 38, A(RED, k), anchor="lm")
        c.text(420, 1115, "預約參訪・早鳥登記", 30, A(INK, k), anchor="lm")
        c.circle(440, 1180, 20, fill=A(FB, k)); c.text(441, 1183, "f", 28, A(WHITE, k))
        c.text(472, 1180, "四維大小事", 30, A(INK, k), anchor="lm")
        c.text(420, 1228, "(03)856-1455 #114、118", 26, A(SOFT, k), anchor="lm")
    for ph, img, x in ((0, GIRL, 150), (0.5, BOY, 930)):
        qq = pop(lt, 0.9 + ph * 0.3, 0.4)
        if qq > 0: c.paste(img, x, 700 + math.sin(lt * 4 + ph * 3) * 6, 250 * qq + 1)
    return (540, 900)


SEGS = [(T_BOOK, "book"), (T_DAY, "day"), (T_PROG, "prog"), (T_NIGHT, "night"), (T_STAR, "star"), (T_FIRE, "fire"), (T_END, "end")]

def render(fi):
    t = fi / FPS
    idx = max(i for i, (t0, _) in enumerate(SEGS) if t >= t0); t0, name = SEGS[idx]; lt = t - t0
    seg_end_t = SEGS[idx + 1][0] if idx + 1 < len(SEGS) else DUR
    B = bgs()
    if name == "book": frame = B["book"].copy()
    elif name == "day": frame = B["day"].copy()
    elif name == "night": frame = Image.blend(B["day"], B["night"], ease((lt - 0.3) / 1.4))
    elif name == "end": frame = B["white"].copy()
    elif name in ("star", "fire"): frame = B["night"].copy()
    else: frame = B["white"].copy()
    frame = frame.convert("RGBA")
    c = C()
    fn = {"book": lambda: seg_book(c, lt), "day": lambda: seg_day(c, lt, t), "prog": lambda: seg_prog(c, lt, t),
          "night": lambda: seg_night(c, lt, t), "star": lambda: seg_star(c, lt, t), "fire": lambda: seg_fire(c, lt, t),
          "end": lambda: seg_end(c, lt, t)}[name]
    fx, fy = fn()
    # 輕微推近；拍點上輕微放大（打拍感）
    pulse = 0.012 * max(0, 1 - ((t % BEAT) / 0.15)) if T_NIGHT + 0.5 <= t < T_END else 0
    z = 1 + 0.04 * ease(lt / (seg_end_t - t0)) + pulse
    cw, ch = W * S / z, H * S / z
    x0 = clamp(fx * S - cw / 2, 0, W * S - cw); y0 = clamp(fy * S - ch / 2, 0, H * S - ch)
    layer = c.im.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))
    frame.alpha_composite(layer)
    # 翻頁轉場（不推近）
    if abs(t - T_PROG) < 0.3 or abs(t - T_NIGHT) < 0.3:
        cw2 = C(); page_wipe(cw2, t, T_PROG if abs(t - T_PROG) < 0.3 else T_NIGHT)
        frame.alpha_composite(cw2.im.resize((W, H), Image.LANCZOS))
    fl = max(flash(t, T_DAY), flash(t, T_STAR), flash(t, T_FIRE), flash(t, T_END, 0.15, 0.4))
    if fl > 0: frame = Image.blend(frame, Image.new("RGBA", (W, H), (255, 255, 255, 255)), clamp(fl) * 0.9)
    g = clamp(t / 0.3)
    if g < 1: frame = Image.blend(Image.new("RGBA", (W, H), (255, 255, 255, 255)), frame, g)
    return frame.convert("RGB").tobytes()


# ---------------- 配樂（程式合成，120 BPM；13 秒起能量拉升，22 秒高潮） ----------------
def synth_music(path):
    n = int(DUR * SR); out = np.zeros(n); rs = np.random.RandomState(11)
    def add(t0, sig, g):
        i = int(t0 * SR)
        if i >= n or i < 0: return
        j = min(n, i + len(sig)); out[i:j] += sig[: j - i] * g
    def env(d, a, dec):
        tt = np.arange(int(d * SR)) / SR; return np.minimum(1, tt / a) * np.exp(-tt * dec), tt
    def sweep(t0, f0, f1, d, g):
        tt = np.arange(int(d * SR)) / SR; f = f0 + (f1 - f0) * (tt / d) ** 2
        add(t0, (np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5 + rs.randn(len(tt)) * 0.15) * (tt / d), g)
    def chime(t0, f, g):
        e, tt = env(1.2, 0.002, 4); add(t0, (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2.76 * f * tt)) * e, g)
    prog = [[261.63, 329.63, 392.0], [196.0, 246.94, 293.66], [220.0, 261.63, 329.63], [174.61, 220.0, 261.63]]
    # 開場：音樂盒
    for k, f in enumerate([523.25, 659.25, 783.99, 1046.5, 783.99, 1046.5, 1318.5]):
        chime(0.2 + k * 0.42, f, 0.18)
    sweep(2.9, 300, 1600, 0.6, 0.12)
    nb = int(DUR / BEAT)
    for b in range(nb):
        tb = b * BEAT
        if tb < T_DAY or tb >= T_END + 0.5: continue
        hi = tb >= T_NIGHT + 0.5
        ch = prog[(b // 4) % 4]
        e, tt = env(0.3, 0.002, 10)
        add(tb, np.sin(2 * np.pi * np.cumsum(48 + 80 * np.exp(-tt * 30)) / SR) * e, 0.55 if hi else 0.32)
        if hi and b % 2 == 1:
            e, tt = env(0.18, 0.002, 18); add(tb, rs.randn(len(tt)) * e, 0.16)
        e, tt = env(0.05, 0.001, 60); add(tb + BEAT / 2, rs.randn(len(tt)) * e, 0.06 if hi else 0.03)
        e, tt = env(BEAT, 0.01, 4)
        add(tb, (np.sin(2 * np.pi * ch[0] / 2 * tt) + (0.4 * np.sign(np.sin(2 * np.pi * ch[0] / 2 * tt)) if hi else 0)) * e, 0.16)
        for k in range(4 if hi else 2):
            f = ch[k % 3] * (2 if hi and k == 3 else 1)
            e, tt = env(0.25, 0.003, 10)
            add(tb + k * BEAT / (4 if hi else 2), (np.sin(2 * np.pi * f * 2 * tt) + 0.3 * np.sin(2 * np.pi * f * 4 * tt)) * e, 0.05)
        if b % 4 == 0:
            e, tt = env(BEAT * 4, 0.3, 0.6); add(tb, sum(np.sin(2 * np.pi * f * tt) for f in ch) * e, 0.035 if hi else 0.025)
    for tc in (T_PROG, T_NIGHT):
        sweep(tc - 0.5, 800, 3000, 0.5, 0.08)
    sweep(T_NIGHT, 200, 1800, 1.0, 0.1)
    sweep(T_FIRE - 1.5, 200, 2400, 1.5, 0.16)
    for k in range(8): e, tt = env(0.1, 0.001, 30); add(T_FIRE - 1.0 + k * 0.125, rs.randn(len(tt)) * e, 0.08 + k * 0.01)
    e, tt = env(2.5, 0.002, 1.8); add(T_FIRE, rs.randn(len(tt)) * e * 0.6 + np.sin(2 * np.pi * 60 * tt) * e, 0.35)
    for t0, *_ in FIRE:
        e, tt = env(0.6, 0.002, 6); add(T_FIRE + t0 + 0.25, rs.randn(len(tt)) * e, 0.12)
    for k in range(4): chime(T_STAR + 0.7 + k * BEAT, [783.99, 987.77, 1174.7, 1567.98][k], 0.14)
    e, tt = env(4.0, 0.02, 0.9)
    add(T_END, sum(np.sin(2 * np.pi * f * tt) for f in [261.63, 329.63, 392.0, 523.25, 659.25]) * e, 0.09)
    chime(T_END + 0.1, 1046.5, 0.15)
    tt = np.arange(n) / SR
    out *= np.clip((DUR - tt) / 1.5, 0, 1)
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.stack([out, out], 1) * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)
    if sys.argv[1] == "preview":
        for ts in sys.argv[3:]:
            Image.frombytes("RGB", (W, H), render(int(float(ts) * FPS))).save(os.path.join(sys.argv[2], f"j{ts}.png"))
        sys.exit()
    ver = sys.argv[1]
    mp4 = os.path.join(OUTDIR, f"旅程篇_{ver}.mp4")
    if os.path.exists(mp4): sys.exit(f"{mp4} 已存在，請改用新版號，不覆蓋舊檔")
    wav = os.path.join(OUTDIR, f"_music_{ver}.wav"); synth_music(wav)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", str(DUR), mp4],
                          stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for k, b in enumerate(pool.imap(render, range(N), chunksize=6)):
            ff.stdin.write(b)
            if k % 300 == 0: print(f"frame {k}/{N}", flush=True)
    ff.stdin.close(); ff.wait(); os.remove(wav); print("done", mp4)
