# PixelLab Character Prompts

> 16비트 도트 그래픽, top-down 정면, 32x32 그리드 기준.
> 6종 모두 스타일 통일을 위해 첫 번째 캐릭터 생성 후 **레퍼런스 이미지**로 사용할 것.

---

## 공통 스타일 (모든 프롬프트에 포함)

```
16-bit pixel art, top-down front view, retro game style,
rich color palette (16~24 colors), pixel perfect, transparent background
```

---

## 1. Sisyphus — 요크셔테리어 (키: S)

### 전신 (1회)
```
16-bit pixel art yorkshire terrier character, small size, 3~4 head tall,
silver grey fur with beige muzzle, big pointy ears,
wearing baby pink sweater, sitting cute but confident expression,
front-facing top-down view, pixel perfect, transparent background
```

### working (타이핑)
```
16-bit pixel art yorkshire terrier, small, silver fur baby pink sweater,
sitting at wooden desk typing on keyboard, focused expression,
big pointy ears, top-down view, pixel art, transparent background
```

### idle
```
16-bit pixel art yorkshire terrier, small, silver fur baby pink sweater,
sitting relaxed, looking around curiously, gentle breathing motion,
big pointy ears, top-down view, pixel art, transparent background
```

### error
```
16-bit pixel art yorkshire terrier, small, silver fur baby pink sweater,
surprised shocked expression, eyes wide open, ears perked up,
top-down view, pixel art, transparent background
```

---

## 2. Junior — 골든 리트리버 (키: L)

### 전신 (1회)
```
16-bit pixel art golden retriever character, largest size, 3~4 head tall,
thick golden fur, round friendly face, floppy ears,
big body frame, happy eager expression, wagging tail,
front-facing top-down view, pixel perfect, transparent background
```

### working
```
16-bit pixel art golden retriever, large, thick golden fur,
sitting at wooden desk typing on keyboard, happy working expression,
floppy ears, big body frame, top-down view, pixel art, transparent background
```

### idle
```
16-bit pixel art golden retriever, large, thick golden fur,
sitting relaxed, gentle smile, tail slightly wagging,
floppy ears, top-down view, pixel art, transparent background
```

### error
```
16-bit pixel art golden retriever, large, thick golden fur,
surprised confused expression, head tilted, ears flopped,
top-down view, pixel art, transparent background
```

---

## 3. Librarian — 앵무새 macaw (키: 최소, 앉음)

### 전신 (1회)
```
16-bit pixel art macaw parrot character, small sitting form,
colorful feathers red blue yellow, wearing small round glasses,
perched on desk, curious wise expression,
front-facing top-down view, pixel perfect, transparent background
```

### working
```
16-bit pixel art macaw parrot, small, colorful red blue yellow feathers,
sitting on desk perch, wearing round glasses, looking at screen,
small scholar expression, top-down view, pixel art, transparent background
```

### idle
```
16-bit pixel art macaw parrot, small, colorful red blue yellow feathers,
sitting on perch, head slightly tilted, curious expression,
wearing glasses, top-down view, pixel art, transparent background
```

### error
```
16-bit pixel art macaw parrot, small, colorful red blue yellow feathers,
surprised wide eyes, feathers slightly puffed, wings flinching,
wearing glasses, top-down view, pixel art, transparent background
```

---

## 4. Build — 웰시코기 (키: M)

### 전신 (1회)
```
16-bit pixel art welsh corgi character, medium build,
orange and white fur, big upright ears, short legs,
wearing olive mustard work clothes, happy working expression,
front-facing top-down view, pixel perfect, transparent background
```

### working
```
16-bit pixel art welsh corgi, medium, orange white fur,
wearing olive work clothes, sitting typing on keyboard,
big ears perked up, happy focused expression,
top-down view, pixel art, transparent background
```

### idle
```
16-bit pixel art welsh corgi, medium, orange white fur,
wearing olive work clothes, sitting relaxed, big ears relaxed,
gentle happy expression, top-down view, pixel art, transparent background
```

### error
```
16-bit pixel art welsh corgi, medium, orange white fur,
wearing olive work clothes, surprised expression, ears up,
mouth open in shock, top-down view, pixel art, transparent background
```

---

## 5. Oracle — 올빼미 (키: M)

### 전신 (1회)
```
16-bit pixel art owl character, medium height,
brown feathers, big glowing yellow eyes, feather horns on head,
wearing navy shoulder cape, wings slightly spread,
wise mysterious expression, front-facing top-down view,
pixel perfect, transparent background
```

### working
```
16-bit pixel art owl, medium, brown feathers navy cape,
sitting at desk, looking at screen with big yellow eyes,
wings resting, wise focused expression,
top-down view, pixel art, transparent background
```

### idle
```
16-bit pixel art owl, medium, brown feathers navy cape,
sitting calmly, big yellow eyes blinking slowly,
feather horns visible, mysterious wise expression,
top-down view, pixel art, transparent background
```

### error
```
16-bit pixel art owl, medium, brown feathers navy cape,
surprised wide yellow eyes, wings slightly spread,
feathers ruffled, shocked expression,
top-down view, pixel art, transparent background
```

---

## 6. Explore — 치즈태비 고양이 (키: M)

### 전신 (1회)
```
16-bit pixel art orange tabby cat character, medium build,
bright green eyes, pointed ears alert, orange and cream fur,
visible tabby stripes, long tail, curious playful expression,
front-facing top-down view, pixel perfect, transparent background
```

### working
```
16-bit pixel art orange tabby cat, medium, green eyes,
sitting on rug, looking at laptop screen, curious focused,
pointed ears up, tail curled, top-down view,
pixel art, transparent background
```

### idle
```
16-bit pixel art orange tabby cat, medium, green eyes,
sitting relaxed on rug, looking around curiously,
pointed ears slightly moving, tail swishing,
top-down view, pixel art, transparent background
```

### error
```
16-bit pixel art orange tabby cat, medium, green eyes wide,
surprised arched back, ears flat, tail puffed,
startled expression, top-down view, pixel art,
transparent background
```

---

## 생성 순서 (추천)

1캐릭터 먼저 테스트 → 나머지 5종으로 확장.

1. **Sisyphus 전신** (1회) — 스타일 기준 수립
2. 스타일이 마음에 들면 **레퍼런스 이미지**로 설정 → 나머지 5종 전신 (5회)
3. 전신 결과물 보고 프롬프트 보정
4. 각 캐릭터 working/idle/error (각 1회씩, 총 18회)
5. **총 약 24~30회 소요** (무료 40회 이내)

> `transparent background`가 정상 작동하지 않으면 제거 후 생성, 포토샵/Aseprite에서 배경 제거.
