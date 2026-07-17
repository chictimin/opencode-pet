#!/usr/bin/env python3
"""
process_assets.py — agent-pet 탑다운 에셋 후처리 (로파이 톤다운 + 정규화)

배경:
  무료 에셋(Classic Furniture Set 등)은 채도·대비가 선명해서
  컨셉의 '로파이 재생목록' 무드와 안 맞는다. 이 스크립트가
  1) 채도/대비/색조를 눌러 로파이 톤으로 만들고 (--lofi)
  2) 필요시 배경투명화 + 발밑앵커 정규화까지 처리한다 (캐릭터용).

원본은 항상 보존할 것: raw/ 에 원본 보관, processed/ 에 이 스크립트 결과물 저장.
(파괴적 편집이지만, raw/를 소스로 남겨두면 언제든 다른 프리셋으로 재처리 가능)

사용법:
  # 인테리어 시트 전체에 로파이 필터만 적용 (배경투명화/크롭 없이, 시트 그대로)
  python process_assets.py raw/furniture out/furniture --lofi cozy-bright-b

  # 캐릭터 스프라이트: 로파이 + 배경투명화 + 팔레트 강제 + 발밑앵커 정규화까지
  python process_assets.py raw/characters out/characters \\
      --lofi cozy-bright-b --normalize --canvas 64 --palette palettes.json

프리셋 (--lofi):
  cozy-bright-b (기본, 확정본) : 밝고 코지한 로파이. 어둡지 않게 명도 보정 포함.
  strong                       : 더 눌린 무드지만 어두워짐 (참고용, 비추천)
  mild                         : 아주 약하게만 톤다운
  none                         : 필터 미적용 (정규화만 하고 싶을 때)

의존성: pip install pillow numpy
"""
import argparse, json, os, sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

# ── 로파이 프리셋 ─────────────────────────────────────────────
# sat: 채도(1=원본), contrast: 대비압축(1=원본), warmth: (R,G,B) 오프셋,
# gamma: 감마(<1=밝게), outline_darken: 어두운 픽셀(아웃라인) 추가 다크닝,
# brightness: 전체 밝기 오프셋, midtone_lift: 밝은 영역 추가 리프트(해살 느낌)
LOFI_PRESETS = {
    "none":          dict(sat=1.0, contrast=1.0, warmth=(0, 0, 0), gamma=1.0,
                           outline_darken=0.0, brightness=0, midtone_lift=0),
    "mild":          dict(sat=0.75, contrast=0.92, warmth=(5, 2, -3), gamma=1.03,
                           outline_darken=0.0, brightness=0, midtone_lift=0),
    "strong":        dict(sat=0.4, contrast=0.72, warmth=(14, 7, -10), gamma=1.15,
                           outline_darken=0.15, brightness=0, midtone_lift=0),
    # 확정본: strong의 무드는 유지하되 어두워지는 문제를 밝기+미드톤 리프트로 보정
    "cozy-bright-b": dict(sat=0.5, contrast=0.88, warmth=(18, 10, -6), gamma=0.92,
                           outline_darken=0.05, brightness=20, midtone_lift=14),
}


def lofi_filter(im, sat, contrast, warmth, gamma, outline_darken, brightness, midtone_lift):
    arr = np.array(im.convert("RGBA")).astype(float)
    rgb, alpha = arr[:, :, :3], arr[:, :, 3]

    gray = rgb.mean(axis=2, keepdims=True)
    rgb = gray + (rgb - gray) * sat                 # 채도
    rgb = 128 + (rgb - 128) * contrast               # 대비 압축
    rgb[:, :, 0] += warmth[0]
    rgb[:, :, 1] += warmth[1]
    rgb[:, :, 2] += warmth[2]                        # 웜톤 오프셋

    rgb = np.clip(rgb, 0, 255) / 255.0
    rgb = np.power(rgb, gamma) * 255.0               # 감마

    rgb = rgb + brightness                            # 전체 밝기
    lum = rgb.mean(axis=2, keepdims=True)
    lift_mask = np.clip(lum / 255.0, 0, 1)
    rgb = rgb + midtone_lift * lift_mask              # 밝은 영역 추가 리프트
    rgb = np.clip(rgb, 0, 255)

    if outline_darken > 0:
        lum2 = rgb.mean(axis=2)
        mask = (lum2 < 90).astype(float)[:, :, None]  # 어두운=아웃라인 추정
        rgb = rgb * (1 - mask * outline_darken)

    rgb = np.clip(rgb, 0, 255)
    return Image.fromarray(np.dstack([rgb, alpha]).astype("uint8"))


# ── 정규화(캐릭터용, 선택적) ──────────────────────────────────
def remove_bg_floodfill(im, tol=30):
    im = im.convert("RGBA")
    arr = np.array(im)
    h, w = arr.shape[:2]
    rgb = arr[:, :, :3].astype(int)
    visited = np.zeros((h, w), bool)
    q = deque([(0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)])
    seed = rgb[0, 0]
    while q:
        y, x = q.popleft()
        if not (0 <= y < h and 0 <= x < w) or visited[y, x]:
            continue
        if np.abs(rgb[y, x] - seed).sum() > tol:
            continue
        visited[y, x] = True
        arr[y, x, 3] = 0
        q.extend([(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)])
    return Image.fromarray(arr)


def crop_to_content(im):
    arr = np.array(im.convert("RGBA"))
    ys, xs = np.where(arr[:, :, 3] > 10)
    if len(xs) == 0:
        return im
    return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


def quantize(im, n=16):
    arr = np.array(im.convert("RGBA"))
    alpha = arr[:, :, 3]
    rgb = Image.fromarray(arr[:, :, :3]).convert("RGB")
    q = rgb.quantize(colors=n, method=Image.MEDIANCUT).convert("RGB")
    return Image.fromarray(np.dstack([np.array(q), alpha]).astype("uint8"))


def force_palette(im, hex_list):
    pal = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in hex_list])
    arr = np.array(im.convert("RGBA"))
    alpha = arr[:, :, 3]
    rgb = arr[:, :, :3].astype(int)
    flat = rgb.reshape(-1, 3)
    dists = ((flat[:, None, :] - pal[None, :, :]) ** 2).sum(2)
    idx = dists.argmin(1)
    out = pal[idx].reshape(rgb.shape)
    return Image.fromarray(np.dstack([out, alpha]).astype("uint8"))


def anchor_normalize(im, canvas=64, fill=0.92, resample=Image.LANCZOS):
    """발밑(콘텐츠 하단 중앙)을 캔버스 하단 중앙에 앵커링.
    축소는 LANCZOS 권장 — NEAREST 축소는 디테일을 뭉갠다."""
    im = crop_to_content(im)
    maxdim = int(canvas * fill)
    scale = min(maxdim / im.width, maxdim / im.height, 1.0)
    nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
    im = im.resize((nw, nh), resample)
    out = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    out.paste(im, ((canvas - nw) // 2, canvas - nh), im)
    return out


# ── 메인 처리 ─────────────────────────────────────────────────
def process(path, out_dir, lofi_preset, do_normalize, canvas, colors, palettes, resample):
    im = Image.open(path)

    if do_normalize:
        im = remove_bg_floodfill(im)
        im = crop_to_content(im)

    if lofi_preset != "none":
        im = lofi_filter(im, **LOFI_PRESETS[lofi_preset])

    if do_normalize:
        stem = Path(path).stem.split("_")[0].lower()
        if palettes and stem in palettes:
            im = force_palette(im, palettes[stem])
        else:
            im = quantize(im, colors)
        im = anchor_normalize(im, canvas, resample=resample)

    out_path = Path(out_dir) / Path(path).name
    im.save(out_path)
    arr = np.array(im.convert("RGBA"))
    vis = arr[:, :, 3] > 10
    ncol = len(np.unique(arr[:, :, :3][vis].reshape(-1, 3), axis=0)) if vis.any() else 0
    print(f"  {Path(path).name:32} -> {im.size[0]}x{im.size[1]}, {ncol} colors, lofi={lofi_preset}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", help="원본 폴더 (raw/... 의 .png)")
    ap.add_argument("dst", help="출력 폴더 (processed/...)")
    ap.add_argument("--lofi", choices=list(LOFI_PRESETS), default="cozy-bright-b",
                     help="로파이 프리셋 (기본: cozy-bright-b, 확정본)")
    ap.add_argument("--normalize", action="store_true",
                     help="배경투명화+팔레트강제+발밑앵커 정규화까지 수행 (캐릭터 스프라이트용)")
    ap.add_argument("--canvas", type=int, default=64, help="정규화 캔버스 크기(정사각)")
    ap.add_argument("--colors", type=int, default=16, help="팔레트 미지정 시 양자화 색 수")
    ap.add_argument("--palette", help="캐릭터별 hex 팔레트 json")
    ap.add_argument("--resample", choices=["lanczos", "nearest", "box"], default="lanczos")
    args = ap.parse_args()

    resample = {"lanczos": Image.LANCZOS, "nearest": Image.NEAREST, "box": Image.BOX}[args.resample]

    palettes = {}
    if args.palette:
        with open(args.palette) as f:
            palettes = {k.lower(): v for k, v in json.load(f).items()}

    os.makedirs(args.dst, exist_ok=True)
    pngs = sorted(Path(args.src).glob("*.png"))
    if not pngs:
        sys.exit(f"[!] {args.src} 에 png가 없습니다.")

    print(f"처리 {len(pngs)}장 (lofi={args.lofi}, normalize={args.normalize}) -> {args.dst}")
    for p in pngs:
        process(str(p), args.dst, args.lofi, args.normalize, args.canvas, args.colors, palettes, resample)
    print("완료. (원본은 src 폴더에 그대로 보존됨 — raw/processed 분리 유지 권장)")


if __name__ == "__main__":
    main()
