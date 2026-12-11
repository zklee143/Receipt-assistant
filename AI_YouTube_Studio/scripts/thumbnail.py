"""썸네일 시안 만들기 (1280×720). 같은 영상에 문구·색을 바꾼 시안 여러 개 → 유튜브 A/B 테스트용.
사용: .venv/bin/python scripts/thumbnail.py 02_Scripts/<영상폴더>/scenes.yaml
scenes.yaml 의 thumbnails 항목 예시:
  thumbnails:
    - top: "하나님은 왜"          # 위 작은 줄
      main: "기다리게 하실까?"     # 큰 문구 (짧게!)
      image: 04_Media/images/xxx.jpg   # 선택
    - top: "기다림의 의미"
      main: "늦은 게 아니다"
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, load_config, font, hex2rgb
import yaml
from PIL import Image, ImageDraw, ImageFilter

W, H = 1280, 720

def make(t, cfg, out, variant):
    st = cfg["style"]
    img = t.get("image")
    if img and (ROOT / img).exists():
        im = Image.open(ROOT / img).convert("RGB"); r = max(W / im.width, H / im.height)
        im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1)); l, tp = (im.width - W) // 2, (im.height - H) // 2
        im = im.crop((l, tp, l + W, tp + H))
        im = Image.blend(im, Image.new("RGB", (W, H)), 0.25)
    else:
        top, bot = hex2rgb(st["bg_top"]), (30, 70, 120) if variant % 2 else (90, 20, 40)
        im = Image.new("RGB", (W, H)); d0 = ImageDraw.Draw(im)
        for y in range(H):
            k = y / H; d0.line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - k) + bot[i] * k) for i in range(3)))
    d = ImageDraw.Draw(im)
    colors = [hex2rgb(st["accent"]), (255, 255, 255), (120, 255, 140)]
    main_col = colors[variant % len(colors)]
    y = 60
    if t.get("top"):
        f = font(64, True, cfg); tw = d.textlength(t["top"], font=f)
        d.rectangle((40, y, 40 + tw + 40, y + 92), fill=(0, 0, 0)); d.text((60, y + 8), t["top"], font=f, fill=(255, 255, 255)); y += 110
    size = 150
    while size > 70:
        f = font(size, True, cfg)
        lines = t["main"].split("\n")
        if max(d.textlength(l, font=f) for l in lines) < W - 120: break
        size -= 8
    for l in lines:
        tw = d.textlength(l, font=f)
        d.rectangle((40, y, 40 + tw + 40, y + size * 1.22), fill=(0, 0, 0))
        d.text((60, y + size * 0.05), l, font=f, fill=main_col, stroke_width=3, stroke_fill=(0, 0, 0)); y += size * 1.3
    if t.get("badge"):
        f = font(52, True, cfg); tw = d.textlength(t["badge"], font=f)
        d.rounded_rectangle((W - tw - 90, H - 120, W - 40, H - 40), radius=18, fill=(220, 30, 40))
        d.text((W - tw - 65, H - 113), t["badge"], font=f, fill=(255, 255, 255))
    im.save(out, quality=92)

def main():
    sp = Path(sys.argv[1]).resolve(); spec = yaml.safe_load(open(sp, encoding="utf-8")); cfg = load_config()
    outdir = ROOT / "06_Thumbnails" / sp.parent.name; outdir.mkdir(parents=True, exist_ok=True)
    for i, t in enumerate(spec.get("thumbnails", []), 0):
        out = outdir / f"thumb_{chr(65+i)}.jpg"; make(t, cfg, out, i); print("✅", out.relative_to(ROOT))

if __name__ == "__main__":
    main()
