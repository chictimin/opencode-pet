#!/usr/bin/env python3
"""
쿼터뷰(2:1 아이소메트릭) 코지룸 데모 — 코드로 그리는 16비트풍 픽셀 아트가
어느 수준인지 판단용. 전부 PIL 폴리곤/셰이딩으로 프로시저럴 생성.

타일: 32x16 다이아몬드(2:1 다이메트릭). 페인터 알고리즘으로 뒤→앞 순서 렌더.
"""
import os
from PIL import Image, ImageDraw

TW, TH = 32, 16          # 타일 폭/높이
N = 7                    # 바닥 그리드 N x N
WALL_H = 46              # 벽 높이(px)
OX, OY = 168, 40         # 원점(스크린)
CW, CH = 320, 250        # 캔버스

def Hx(s, a=255):
    s = s.lstrip('#'); return (int(s[0:2],16), int(s[2:4],16), int(s[4:6],16), a)

# 16비트풍 웜 팔레트
FLOOR      = Hx('#c08a52'); FLOOR_L = Hx('#d3a066'); FLOOR_D = Hx('#a06f3e'); FLOOR_LN = Hx('#8a5d33')
WALL_L     = Hx('#efd9b2'); WALL_L_T = Hx('#f7e6c6')          # 좌측 벽(밝음)
WALL_R     = Hx('#e2c79c'); WALL_R_T = Hx('#eed7ac')          # 우측 벽(약간 어두움)
WALL_BASE  = Hx('#b79straight'.replace('straight','a76') if False else '#b79a76')
OUTLINE    = Hx('#5d3f22')

def scr(gx, gy):
    """타일(gx,gy)의 윗꼭짓점 스크린 좌표."""
    return (OX + (gx - gy) * (TW // 2), OY + (gx + gy) * (TH // 2))

def diamond_pts(gx, gy):
    sx, sy = scr(gx, gy)
    return [(sx, sy), (sx + TW//2, sy + TH//2), (sx, sy + TH), (sx - TW//2, sy + TH//2)]

def cuboid(d, gx, gy, h, top, left, right, outline=OUTLINE, base=0):
    """(gx,gy) 타일 위에 높이 h 큐보이드. base만큼 띄워서 시작(책상 위 물건용)."""
    sx, sy = scr(gx, gy)
    th = h + base
    # 윗면 꼭짓점(위로 th)
    T = (sx, sy - th)
    R = (sx + TW//2, sy + TH//2 - th)
    B = (sx, sy + TH - th)
    L = (sx - TW//2, sy + TH//2 - th)
    # 아랫면 꼭짓점(base 높이)
    Bb = (sx, sy + TH - base); Rb = (sx + TW//2, sy + TH//2 - base); Lb = (sx - TW//2, sy + TH//2 - base)
    # 좌측면(L-B-Bb-Lb)
    d.polygon([L, B, Bb, Lb], fill=left, outline=outline)
    # 우측면(B-R-Rb-Bb)
    d.polygon([B, R, Rb, Bb], fill=right, outline=outline)
    # 윗면
    d.polygon([T, R, B, L], fill=top, outline=outline)

def draw():
    img = Image.new('RGBA', (CW, CH), (0,0,0,0))
    d = ImageDraw.Draw(img)

    # --- 뒤쪽 두 벽 (좌: gy=0 라인, 우: gx=0 라인) ---
    # 좌측 벽 (gx 0..N, gy=0), 위로 WALL_H
    for gx in range(N):
        sx, sy = scr(gx, 0)
        top = (sx - TW//2, sy + TH//2)      # 이 타일의 left 꼭짓점
        nxt = scr(gx+1, 0); nl = (nxt[0]-TW//2, nxt[1]+TH//2)
        d.polygon([top, nl, (nl[0], nl[1]-WALL_H), (top[0], top[1]-WALL_H)], fill=WALL_L, outline=OUTLINE)
    # 우측 벽 (gy 0..N, gx=0)
    for gy in range(N):
        sx, sy = scr(0, gy)
        top = (sx + TW//2, sy + TH//2)      # right 꼭짓점
        nxt = scr(0, gy+1); nr = (nxt[0]+TW//2, nxt[1]+TH//2)
        d.polygon([top, nr, (nr[0], nr[1]-WALL_H), (top[0], top[1]-WALL_H)], fill=WALL_R, outline=OUTLINE)

    # 좌측 벽 창문(달밤)
    wx, wy = scr(2, 0); wx -= TW//2; wy += TH//2
    win = [(wx+4, wy-38), (wx+40, wy-38+18), (wx+40, wy-10+18), (wx+4, wy-10)]
    d.polygon(win, fill=Hx('#20305a'), outline=Hx('#8a6a45'))
    d.ellipse([wx+22, wy-34, wx+32, wy-24], fill=Hx('#f5e6b0'))
    for px_,py_ in [(wx+10,wy-30),(wx+16,wy-22),(wx+12,wy-14)]:
        d.point((px_,py_), fill=Hx('#ffffff'))

    # 우측 벽 액자
    fx, fy = scr(0, 2); fx += TW//2; fy += TH//2
    d.polygon([(fx-2,fy-34),(fx-26,fy-34-12),(fx-26,fy-14-12),(fx-2,fy-14)], fill=Hx('#f3e2c7'), outline=Hx('#8a6a45'))

    # --- 바닥 타일 ---
    for gy in range(N):
        for gx in range(N):
            shade = FLOOR if (gx+gy)%2==0 else FLOOR_L
            d.polygon(diamond_pts(gx, gy), fill=shade)
    # 바닥 널 라인(가벼운 격자)
    for gy in range(N+1):
        d.line([scr(0,gy), scr(N,gy)], fill=FLOOR_LN)
    for gx in range(N+1):
        d.line([scr(gx,0), scr(gx,N)], fill=FLOOR_LN)

    # --- 러그 (중앙 3x3 로즈 다이아) ---
    for gy in range(2,5):
        for gx in range(2,5):
            c = Hx('#c96b6b') if (gx==2 or gx==4 or gy==2 or gy==4) else Hx('#e0a0a0')
            d.polygon(diamond_pts(gx, gy), fill=c)

    # --- 가구 (뒤→앞 순서) ---
    # 책장 (좌측 벽 붙임)
    cuboid(d, 1, 0, 34, Hx('#7a5230'), Hx('#6b4626'), Hx('#5d3d20'))
    # 책상 (좌측)
    cuboid(d, 4, 1, 12, Hx('#deb887'), Hx('#c49a68'), Hx('#b1834f'))
    # 모니터(책상 위, base=12로 띄움) — 작게
    cuboid(d, 4, 1, 9, Hx('#3a3a52'), Hx('#2c2c44'), Hx('#242438'), base=12)
    _mx, _my = scr(4, 1)
    d.polygon([(_mx-1,_my-13),(_mx+7,_my-9),(_mx+7,_my-4),(_mx-1,_my-8)], fill=Hx('#ffcf87'))  # 화면 글로우
    # 화분 (우측 뒤 코너)
    cuboid(d, 1, 4, 10, Hx('#c0663a'), Hx('#a8532d'), Hx('#8f4626'))
    sx,sy = scr(1,4); d.polygon([(sx,sy-22),(sx-9,sy-8),(sx+9,sy-8)], fill=Hx('#5a8f5a'))
    d.polygon([(sx,sy-16),(sx-11,sy-4),(sx+2,sy-4)], fill=Hx('#6fa06f'))
    # 협탁 + 램프(우측 앞)
    cuboid(d, 5, 4, 12, Hx('#b98a55'), Hx('#a2743f'), Hx('#8f6532'))
    sx,sy = scr(5,4)
    d.ellipse([sx-9, sy-40, sx+9, sy-22], fill=(255,214,130,60))   # 글로우
    d.polygon([(sx-6,sy-28),(sx+6,sy-28),(sx+3,sy-38),(sx-3,sy-38)], fill=Hx('#f0c674'))

    # --- 캐릭터 빌보드(기존 스프라이트 재사용) ---
    cdir = os.path.join(os.path.dirname(__file__), '..', 'assets', 'sprites', 'characters')
    placements = [(4,1,'sisyphus','working'), (3,3,'junior','idle'), (3,4,'oracle','idle')]
    for gx, gy, name, st in placements:
        p = os.path.join(cdir, f'{name}_{st}.png')
        if not os.path.exists(p): continue
        fr = Image.open(p).convert('RGBA').crop((0,0,32,32))
        fr = fr.resize((28,28), Image.NEAREST)
        sx, sy = scr(gx, gy)
        foot = (sx, sy + TH//2)
        d.ellipse([foot[0]-9, foot[1]-3, foot[0]+9, foot[1]+3], fill=(60,40,20,70))  # 접지 그림자
        img.alpha_composite(fr, (int(foot[0]-14), int(foot[1]-26)))

    out = os.path.join(os.path.dirname(__file__), '..', 'assets', 'sprites', 'env', 'iso_room_demo.png')
    img.save(out)
    print('saved', out, img.size)
    return img

if __name__ == '__main__':
    draw()
