#!/usr/bin/env python3
"""
OpenCode Desktop Pet - Placeholder pixel-art asset generator.

CHARACTER-CONCEPT.md / VISUAL-CONCEPT.md 를 기준으로 POC용 스프라이트를 생성한다.
프로덕션에서는 itch.io CC0 팩 / PixelLab 생성물로 교체 예정이며,
아래 산출물과 동일한 시트 포맷(가로 프레임, 32x32)을 유지하면 코드 변경 없이 스왑 가능하다.

산출물:
  assets/sprites/characters/<name>_idle.png     64x32   (2 frames)
  assets/sprites/characters/<name>_working.png  128x32  (4 frames)
  assets/sprites/characters/<name>_error.png     96x32  (3 frames)
  assets/sprites/env/floor.png    16x16
  assets/sprites/env/wall.png     16x16
  assets/sprites/env/desk.png     32x24
  assets/sprites/env/sofa.png     32x20
  assets/sprites/env/bookshelf.png 24x28
"""
import os
from PIL import Image, ImageDraw

TILE = 32
ROOT = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites")

# ---- helpers ---------------------------------------------------------------

def H(hexstr, a=255):
    hexstr = hexstr.lstrip("#")
    return (int(hexstr[0:2], 16), int(hexstr[2:4], 16), int(hexstr[4:6], 16), a)

def new_frame():
    return Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))

def px(d, x, y, c):
    if 0 <= x < TILE and 0 <= y < TILE:
        d.point((x, y), fill=c)

def rect(d, x0, y0, x1, y1, c):
    d.rectangle([x0, y0, x1, y1], fill=c)

# ---- character concepts (palettes from CHARACTER-CONCEPT.md) ---------------

CHARACTERS = {
    # name: (body, belly/muzzle, dark/shadow, accent, ear_style, accessory)
    "sisyphus": dict(body="#C0C0C0", belly="#DEB887", dark="#8f8f8f",
                     accent="#FFB6C1", ears="pointy", acc="sweater"),   # yorkie + pink sweater
    "junior":   dict(body="#DAA520", belly="#F4D03F", dark="#B8860B",
                     accent="#FF6B6B", ears="floppy", acc="tongue"),    # golden retriever
    "librarian":dict(body="#E74C3C", belly="#F1C40F", dark="#c0392b",
                     accent="#3498DB", ears="wing",   acc="glasses"),   # parrot
    "build":    dict(body="#E67E22", belly="#FFFFFF", dark="#D35400",
                     accent="#E67E22", ears="pointy", acc=None),        # corgi
    "oracle":   dict(body="#8B4513", belly="#FFF8DC", dark="#5D4037",
                     accent="#F1C40F", ears="tufts",  acc="robe"),      # owl
    "explore":  dict(body="#E67E22", belly="#FFF8DC", dark="#D35400",
                     accent="#2ECC71", ears="pointy", acc="stripes"),   # tabby cat
    # --- OMO 역할 로스터 추가 ---
    "atlas":    dict(body="#33363b", belly="#FFFFFF", dark="#1f2124",
                     accent="#00d4ff", ears="floppy", acc="headset"),   # 보더콜리, 지휘자
    "prometheus":dict(body="#7b5ea7", belly="#efe6f7", dark="#5d4483",
                     accent="#ffcf40", ears="pointy", acc="none"),      # 기획자(전략)
    "metis":    dict(body="#4a9d8e", belly="#e6f2ef", dark="#357a6d",
                     accent="#ffffff", ears="long", acc="glasses"),     # 상담(토끼), 갭분석
    "momus":    dict(body="#2c2c44", belly="#c9c9d6", dark="#1a1a2e",
                     accent="#ff5555", ears="pointy", acc="none"),      # 리뷰어(비평)
    "designer": dict(body="#e0699b", belly="#ffe3ef", dark="#b84c78",
                     accent="#7b5ea7", ears="floppy", acc="beret"),     # visual-engineering
}

EYE = H("#1a1a1a")
NOSE = H("#2C1810")


def draw_ears(d, cfg, dy):
    body, dark, accent = H(cfg["body"]), H(cfg["dark"]), H(cfg["accent"])
    style = cfg["ears"]
    if style == "pointy":
        for ex in (9, 21):
            d.polygon([(ex, 5 + dy), (ex + 2, 1 + dy), (ex + 4, 5 + dy)], fill=body)
            px(d, ex + 2, 3 + dy, dark)
    elif style == "floppy":
        rect(d, 7, 6 + dy, 9, 13 + dy, dark)
        rect(d, 22, 6 + dy, 24, 13 + dy, dark)
    elif style == "tufts":
        d.polygon([(9, 6 + dy), (11, 1 + dy), (13, 6 + dy)], fill=cfg_dark(cfg))
        d.polygon([(18, 6 + dy), (20, 1 + dy), (22, 6 + dy)], fill=cfg_dark(cfg))
    elif style == "wing":  # parrot: little head crest
        for ex in (14, 16, 18):
            px(d, ex, 2 + dy, accent)
            px(d, ex, 3 + dy, accent)
    elif style == "long":  # rabbit: 긴 귀 두 개
        rect(d, 11, 0 + dy, 13, 8 + dy, body)
        rect(d, 18, 0 + dy, 20, 8 + dy, body)
        px(d, 12, 2 + dy, accent); px(d, 19, 2 + dy, accent)


def cfg_dark(cfg):
    return H(cfg["dark"])


def draw_creature(cfg, dy=0, arm=0, surprised=False):
    """Return a 32x32 RGBA frame of the critter.
    dy: vertical body offset (bob), arm: paw typing offset, surprised: error pose."""
    img = new_frame()
    d = ImageDraw.Draw(img)
    body, belly, dark, accent = (H(cfg["body"]), H(cfg["belly"]),
                                 H(cfg["dark"]), H(cfg["accent"]))

    # ears (behind head)
    draw_ears(d, cfg, dy)

    # head + body blob (rounded)
    rect(d, 8, 6 + dy, 23, 26 + dy, body)        # torso/head column
    rect(d, 7, 9 + dy, 24, 23 + dy, body)        # widen middle
    # round the corners
    for cx, cy in [(8, 6), (23, 6), (7, 23), (24, 23)]:
        px(d, cx, cy + dy, (0, 0, 0, 0))
    # shading (right side)
    rect(d, 21, 9 + dy, 23, 23 + dy, dark)

    # belly / muzzle patch
    rect(d, 12, 15 + dy, 19, 25 + dy, belly)
    # muzzle
    rect(d, 13, 12 + dy, 18, 16 + dy, belly)

    # eyes
    ey = 11 + dy
    if surprised:
        rect(d, 11, ey - 1, 13, ey + 2, EYE)
        rect(d, 18, ey - 1, 20, ey + 2, EYE)
    else:
        rect(d, 12, ey, 13, ey + 1, EYE)
        rect(d, 18, ey, 19, ey + 1, EYE)
    # nose
    rect(d, 15, 14 + dy, 16, 15 + dy, NOSE)

    # accessory
    acc = cfg["acc"]
    if acc == "sweater":
        rect(d, 8, 20 + dy, 23, 25 + dy, accent)
    elif acc == "robe":
        rect(d, 8, 21 + dy, 23, 26 + dy, accent)
    elif acc == "glasses":
        rect(d, 11, ey - 1, 14, ey + 2, accent)
        rect(d, 17, ey - 1, 20, ey + 2, accent)
        rect(d, 12, ey, 13, ey + 1, EYE)
        rect(d, 18, ey, 19, ey + 1, EYE)
    elif acc == "stripes":  # tabby
        for sx in (10, 14, 18):
            rect(d, sx, 7 + dy, sx, 10 + dy, dark)
    elif acc == "tongue":
        rect(d, 15, 16 + dy, 16, 18 + dy, accent)
    elif acc == "headset":                       # 지휘자 헤드셋
        rect(d, 8, 8 + dy, 23, 9 + dy, dark)      # 밴드
        rect(d, 7, 9 + dy, 9, 13 + dy, dark)      # 좌 이어컵
        rect(d, 22, 9 + dy, 24, 13 + dy, dark)    # 우 이어컵
        rect(d, 6, 14 + dy, 12, 15 + dy, accent)  # 마이크 붐
    elif acc == "beret":                          # 디자이너 베레모
        rect(d, 9, 4 + dy, 22, 7 + dy, accent)
        rect(d, 8, 6 + dy, 23, 7 + dy, dark)
        px(d, 21, 3 + dy, accent)

    # paws / arms (typing)
    paw_y = 24 + dy - arm
    rect(d, 9, paw_y, 11, paw_y + 2, dark)
    rect(d, 20, 24 + dy + arm, 22, 26 + dy + arm, dark)

    # error mark
    if surprised:
        rect(d, 25, 2, 26, 6, accent)
        rect(d, 25, 8, 26, 9, accent)

    return img


def sheet(frames):
    w = TILE * len(frames)
    sh = Image.new("RGBA", (w, TILE), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sh.paste(f, (i * TILE, 0), f)
    return sh


def build_character(name, cfg, outdir):
    # idle: gentle 2-frame bob
    idle = [draw_creature(cfg, dy=0), draw_creature(cfg, dy=1)]
    # working: 4-frame typing (bob + alternating paws)
    working = [
        draw_creature(cfg, dy=0, arm=0),
        draw_creature(cfg, dy=0, arm=2),
        draw_creature(cfg, dy=1, arm=0),
        draw_creature(cfg, dy=1, arm=2),
    ]
    # error: 3-frame surprise (jump up)
    error = [
        draw_creature(cfg, dy=0, surprised=True),
        draw_creature(cfg, dy=-2, surprised=True),
        draw_creature(cfg, dy=-1, surprised=True),
    ]
    sheet(idle).save(os.path.join(outdir, f"{name}_idle.png"))
    sheet(working).save(os.path.join(outdir, f"{name}_working.png"))
    sheet(error).save(os.path.join(outdir, f"{name}_error.png"))


# ---- environment tiles/props ----------------------------------------------

def build_env(outdir):
    # floor tile 16x16 (#1a1a2e w/ subtle grid)
    fl = Image.new("RGBA", (16, 16), H("#1a1a2e"))
    d = ImageDraw.Draw(fl)
    d.line([(0, 0), (15, 0)], fill=H("#22224a"))
    d.line([(0, 0), (0, 15)], fill=H("#22224a"))
    fl.save(os.path.join(outdir, "floor.png"))

    # wall tile 16x16 (#16213e)
    wl = Image.new("RGBA", (16, 16), H("#16213e"))
    d = ImageDraw.Draw(wl)
    d.line([(0, 15), (15, 15)], fill=H("#0f1830"))
    wl.save(os.path.join(outdir, "wall.png"))

    # desk 32x24 (wood + monitor)
    dk = Image.new("RGBA", (32, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(dk)
    d.rectangle([2, 14, 29, 23], fill=H("#deb887"))
    d.rectangle([2, 14, 29, 15], fill=H("#c19a6b"))
    d.rectangle([10, 4, 22, 13], fill=H("#333355"))     # monitor
    d.rectangle([11, 5, 21, 11], fill=H("#00d4ff"))     # screen glow
    d.rectangle([15, 13, 17, 14], fill=H("#333355"))    # stand
    dk.save(os.path.join(outdir, "desk.png"))

    # sofa 32x20 (blue)
    sf = Image.new("RGBA", (32, 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(sf)
    d.rectangle([2, 6, 29, 18], fill=H("#4a90d9"))
    d.rectangle([2, 4, 6, 16], fill=H("#3a72ad"))
    d.rectangle([25, 4, 29, 16], fill=H("#3a72ad"))
    d.rectangle([4, 8, 27, 12], fill=H("#5aa0e9"))
    sf.save(os.path.join(outdir, "sofa.png"))

    # bookshelf 24x28
    bs = Image.new("RGBA", (24, 28), (0, 0, 0, 0))
    d = ImageDraw.Draw(bs)
    d.rectangle([1, 0, 22, 27], fill=H("#8b4513"))
    for row in range(0, 27, 7):
        d.rectangle([2, row + 1, 21, row + 5], fill=H("#5d2f0a"))
        for i, col in enumerate(("#e74c3c", "#3498db", "#f1c40f", "#2ecc71")):
            d.rectangle([3 + i * 5, row + 1, 5 + i * 5, row + 5], fill=H(col))
    bs.save(os.path.join(outdir, "bookshelf.png"))


# ---- cozy room background (Mini-Cozy-Room 감성) ----------------------------

ROOM_W, ROOM_H = 320, 240
WALL_H = 140  # 벽 높이 (그 아래는 바닥)

def build_cozy_room(outdir):
    img = Image.new("RGBA", (ROOM_W, ROOM_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    WALL   = H("#e7d3b1")   # 따뜻한 크림 벽
    WALL_D = H("#dcc49c")   # 벽 음영
    WOOD   = H("#c99a63")   # 원목 바닥
    WOOD_D = H("#b1834f")   # 바닥 널 라인
    TRIM   = H("#a9825230".replace("30", "")) if False else H("#a98252")  # 걸레받이

    # 벽 + 바닥
    d.rectangle([0, 0, ROOM_W, WALL_H], fill=WALL)
    d.rectangle([0, WALL_H, ROOM_W, ROOM_H], fill=WOOD)
    # 걸레받이
    d.rectangle([0, WALL_H - 4, ROOM_W, WALL_H + 2], fill=TRIM)
    # 바닥 널
    for y in range(WALL_H + 8, ROOM_H, 12):
        d.line([(0, y), (ROOM_W, y)], fill=WOOD_D)
    # 벽 미세 그라데이션(상단 밝게)
    for y in range(0, 40):
        d.line([(0, y), (ROOM_W, y)], fill=(255, 248, 235, max(0, 40 - y) * 2))

    # 창문 (달밤)
    wx0, wy0, wx1, wy1 = 26, 24, 118, 100
    d.rectangle([wx0 - 4, wy0 - 4, wx1 + 4, wy1 + 4], fill=H("#8a6a45"))   # 프레임
    # 밤하늘 그라데이션
    for i, y in enumerate(range(wy0, wy1)):
        t = i / (wy1 - wy0)
        c = (int(20 + 20 * t), int(26 + 24 * t), int(58 + 20 * t), 255)
        d.line([(wx0, y), (wx1, y)], fill=c)
    # 달
    d.ellipse([wx1 - 30, wy0 + 8, wx1 - 12, wy0 + 26], fill=H("#f5e6b0"))
    d.ellipse([wx1 - 27, wy0 + 7, wx1 - 15, wy0 + 19], fill=(20, 30, 58, 255))  # 초승달 음영
    # 별
    for sx, sy in [(38, 34), (52, 46), (70, 32), (90, 52), (46, 66), (100, 40), (60, 74)]:
        d.point((sx, sy), fill=H("#ffffff"))
        d.point((sx + 1, sy), fill=H("#fff6c0"))
    # 창틀 십자
    d.line([((wx0 + wx1) // 2, wy0), ((wx0 + wx1) // 2, wy1)], fill=H("#8a6a45"))
    d.line([(wx0, (wy0 + wy1) // 2), (wx1, (wy0 + wy1) // 2)], fill=H("#8a6a45"))
    # 창턱
    d.rectangle([wx0 - 6, wy1 + 4, wx1 + 6, wy1 + 8], fill=H("#a98252"))

    # 벽시계
    cx, cy, r = 250, 40, 12
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=H("#fff8ec"), outline=H("#8a6a45"))
    d.line([(cx, cy), (cx, cy - 7)], fill=H("#5d4037"))
    d.line([(cx, cy), (cx + 5, cy + 2)], fill=H("#5d4037"))

    # 액자 두 개
    for fx in (150, 186):
        d.rectangle([fx, 30, fx + 26, 58], fill=H("#8a6a45"))
        d.rectangle([fx + 2, 32, fx + 24, 56], fill=H("#f3e2c7"))
    d.ellipse([154, 40, 168, 52], fill=H("#c96b6b"))       # 그림1: 해/꽃
    d.rectangle([190, 44, 206, 54], fill=H("#7fae7f"))     # 그림2: 언덕

    # 벽 선반 + 책
    d.rectangle([206, 66, 288, 70], fill=H("#8a6a45"))
    bx = 210
    for col in ("#c0522d", "#3a6ea5", "#e0a93b", "#5a8f5a", "#9b59b6", "#c96b6b"):
        d.rectangle([bx, 56, bx + 4, 66], fill=H(col)); bx += 6

    # 러그 (앞바닥 중앙, 더스티 로즈)
    d.ellipse([96, 196, 240, 232], fill=H("#c96b6b"))
    d.ellipse([104, 200, 232, 228], fill=H("#dd9090"))
    d.ellipse([116, 205, 220, 223], fill=H("#e8b3b3"))

    # 책상 2개 (뒷줄, 원목 + 모니터 은은한 글로우)
    for dx in (56, 146):
        d.rectangle([dx, 150, dx + 52, 168], fill=H("#deb887"))
        d.rectangle([dx, 150, dx + 52, 152], fill=H("#c9a06a"))
        d.rectangle([dx + 4, 168, dx + 8, 180], fill=H("#b1834f"))
        d.rectangle([dx + 44, 168, dx + 48, 180], fill=H("#b1834f"))
        d.rectangle([dx + 34, 138, dx + 48, 150], fill=H("#3a3a52"))   # 모니터
        d.rectangle([dx + 36, 140, dx + 46, 148], fill=H("#ffcf87"))   # 웜 스크린

    # 화분 (좌하단)
    d.rectangle([16, 172, 34, 188], fill=H("#c0663a"))     # 테라코타 화분
    d.polygon([(25, 150), (16, 174), (34, 174)], fill=H("#5a8f5a"))
    d.polygon([(25, 158), (14, 176), (26, 176)], fill=H("#6fa06f"))
    d.polygon([(25, 158), (36, 176), (24, 176)], fill=H("#6fa06f"))

    # 플로어 램프 (우측, 웜 글로우)
    lx = 296
    d.rectangle([lx - 1, 120, lx + 1, 196], fill=H("#8a6a45"))         # 기둥
    d.polygon([(lx - 12, 120), (lx + 12, 120), (lx + 7, 104), (lx - 7, 104)], fill=H("#f0c674"))  # 갓
    for rr, a in [(20, 40), (14, 70), (8, 110)]:                        # 글로우
        d.ellipse([lx - rr, 112 - rr, lx + rr, 112 + rr], fill=(255, 214, 130, a))
    d.rectangle([lx - 6, 196, lx + 6, 199], fill=H("#8a6a45"))         # 받침

    # 낮은 협탁 + 머그
    d.rectangle([250, 176, 278, 196], fill=H("#b1834f"))
    d.rectangle([258, 168, 266, 176], fill=H("#fff8ec"))              # 머그
    d.point((262, 166), fill=H("#cccccc"))                           # 김

    # 따뜻한 비네트 오버레이
    vig = Image.new("RGBA", (ROOM_W, ROOM_H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.rectangle([0, 0, ROOM_W, ROOM_H], fill=(255, 196, 128, 10))
    img = Image.alpha_composite(img, vig)

    img.save(os.path.join(outdir, "cozy_room.png"))


def main():
    cdir = os.path.join(ROOT, "characters")
    edir = os.path.join(ROOT, "env")
    os.makedirs(cdir, exist_ok=True)
    os.makedirs(edir, exist_ok=True)
    for name, cfg in CHARACTERS.items():
        build_character(name, cfg, cdir)
        print(f"  character: {name}")
    build_env(edir)
    build_cozy_room(edir)
    print("  env: floor, wall, desk, sofa, bookshelf, cozy_room")
    print("done ->", os.path.abspath(ROOT))


if __name__ == "__main__":
    main()
