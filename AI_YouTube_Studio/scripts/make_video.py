"""대본(scenes.yaml) → 완성 MP4 (롱폼 16:9 또는 쇼츠 9:16) + SRT 자막 + 챕터 + 설명문.
사용: .venv/bin/python scripts/make_video.py 02_Scripts/<영상폴더>/scenes.yaml
- 장면별 녹음 파일이 03_Voice/<영상폴더>/scene01.m4a 처럼 있으면 그 길이에 맞춰 자막이 흐른다.
- 없으면 읽기 속도로 길이를 계산한다(시험용, 무음). 수익화 영상에는 목소리를 넣는 것을 권장.
- 장면 image 가 있으면 사진 위에 어둡게 글자를 얹고, 천천히 확대되는 효과를 준다."""
import argparse, json, re, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, load_config, need, run, media_duration, font, hex2rgb, append_log
import yaml
from PIL import Image, ImageDraw, ImageFilter

FPS = 30

def split_captions(text, maxc):
    """대본 문장을 자막 단위로 나눈다."""
    text = re.sub(r"\s+", " ", text.strip())
    sents = [s.strip() for s in re.split(r"(?<=[.?!。…])\s+|\n", text) if s.strip()]
    out = []
    for s in sents:
        while len(s) > maxc:
            cut = max(s.rfind(", ", 0, maxc), s.rfind(" ", 0, maxc))
            cut = cut if cut > maxc * 0.4 else maxc
            out.append(s[:cut].strip(" ,")); s = s[cut:].strip(" ,")
        if s: out.append(s)
    return out

def wrap(draw, text, fnt, maxw):
    lines = []
    for para in str(text).split("\n"):
        cur = ""
        for word in para.split(" "):
            cand = (cur + " " + word).strip()
            if draw.textlength(cand, font=fnt) <= maxw or not cur:
                cur = cand
                while draw.textlength(cur, font=fnt) > maxw:  # 띄어쓰기 없는 긴 단어
                    k = len(cur)
                    while k > 1 and draw.textlength(cur[:k], font=fnt) > maxw: k -= 1
                    lines.append(cur[:k]); cur = cur[k:]
            else:
                lines.append(cur); cur = word
        lines.append(cur)
    return lines

class Painter:
    def __init__(self, cfg, W, H):
        self.cfg, self.W, self.H = cfg, W, H
        self.st = cfg["style"]; self.short = H > W
        self.u = W / 1920 if not self.short else W / 1080 * 0.95

    def background(self, image=None):
        W, H = self.W, self.H
        if image and Path(image).exists():
            im = Image.open(image).convert("RGB")
            r = max(W / im.width, H / im.height)
            im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1))
            l, t = (im.width - W) // 2, (im.height - H) // 2
            im = im.crop((l, t, l + W, t + H))
            shade = Image.new("RGB", (W, H), (0, 0, 0))
            return Image.blend(im, shade, 0.55)
        top, bot = hex2rgb(self.st["bg_top"]), hex2rgb(self.st["bg_bottom"])
        g = Image.new("RGB", (1, 256))
        for y in range(256):
            k = y / 255
            g.putpixel((0, y), tuple(int(top[i] * (1 - k) + bot[i] * k) for i in range(3)))
        bg = g.resize((W, H))
        glow = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(glow)
        d.ellipse((int(W * .55), -int(H * .3), int(W * 1.2), int(H * .5)), fill=(40, 90, 150))
        return Image.blend(bg, glow.filter(ImageFilter.GaussianBlur(160)), 0.35)

    def scene(self, sc, idx, total):
        W, H, u, st = self.W, self.H, self.u, self.st
        im = self.background(sc.get("image_path")); d = ImageDraw.Draw(im)
        acc, acc2, txt = hex2rgb(st["accent"]), hex2rgb(st["accent2"]), hex2rgb(st["text"])
        d.rectangle((0, 0, int(W * (idx + 1) / total), int(8 * u)), fill=acc)
        x = int((70 if self.short else 120) * u); y = int((230 if self.short else 110) * u)
        maxw = W - 2 * x
        d.text((x, int((110 if self.short else 45) * u)), self.cfg["channel"]["name"], font=font(int(30 * u), cfg=self.cfg), fill=acc2)
        if sc.get("tag"):
            f = font(int(34 * u), True, self.cfg); tw = d.textlength(sc["tag"], font=f)
            d.rounded_rectangle((x, y, x + tw + 48 * u, y + 62 * u), radius=int(31 * u), fill=acc)
            d.text((x + 24 * u, y + 9 * u), sc["tag"], font=f, fill=hex2rgb(st["bg_top"])); y += int(95 * u)
        pts = sc.get("points") or []
        hero = not pts
        hsize = int((120 if self.short else 104) * u) if hero else int((96 if self.short else 74) * u)
        if hero: y += int((260 if self.short else 120) * u)
        fh = font(hsize, True, self.cfg)
        for line in wrap(d, sc.get("heading", ""), fh, maxw):
            d.text((x, y), line, font=fh, fill=txt); y += int(hsize * 1.3)
        y += int(30 * u)
        fp = font(int((50 if self.short else 40) * u), cfg=self.cfg)
        for p in pts:
            lines = wrap(d, p, fp, maxw - int(70 * u)); bh = int(len(lines) * fp.size * 1.35 + 34 * u)
            d.rounded_rectangle((x, y, x + maxw, y + bh), radius=int(10 * u), fill=tuple(int(c * .8 + 255 * .08) for c in hex2rgb(st["bg_top"])))
            d.rectangle((x, y, x + int(8 * u), y + bh), fill=acc2)
            ty = y + int(17 * u)
            for ln in lines:
                d.text((x + int(36 * u), ty), ln, font=fp, fill=txt); ty += int(fp.size * 1.35)
            y += bh + int(18 * u)
        if sc.get("note"):
            d.text((x, y + 10 * u), sc["note"], font=font(int(28 * u), cfg=self.cfg), fill=(160, 180, 205))
        return im

    def caption(self, text):
        W, H, u = self.W, self.H, self.u
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        f = font(int((54 if self.short else 46) * u), True, self.cfg)
        lines = wrap(d, text, f, W * (0.86 if self.short else 0.8))
        lh = int(f.size * 1.35); bh = lh * len(lines) + int(30 * u)
        bottom = H - int((330 if self.short else 70) * u)
        bw = max(d.textlength(l, font=f) for l in lines) + 60 * u
        d.rounded_rectangle(((W - bw) / 2, bottom - bh, (W + bw) / 2, bottom), radius=int(14 * u), fill=(0, 0, 0, 190))
        y = bottom - bh + int(15 * u)
        for l in lines:
            d.text(((W - d.textlength(l, font=f)) / 2, y), l, font=f, fill=(255, 255, 255, 255)); y += lh
        return im

def find_voice(voice_dir, i):
    for ext in (".m4a", ".wav", ".mp3", ".aac"):
        p = voice_dir / f"scene{i:02d}{ext}"
        if p.exists(): return p
    return None

def synth_music(path, dur):
    chords = [(261.63, 329.63, 392.0), (220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (196.0, 246.94, 293.66)]
    seg = 4.0
    tone = lambda fr: "+".join(f"sin(2*PI*{x}*t)+0.3*sin(2*PI*{x*2}*t)" for x in fr)
    expr = "0.06*(" + "+".join(f"between(mod(t,{seg*4}),{i*seg},{(i+1)*seg})*({tone(c)})*(0.6+0.4*sin(PI*mod(t,{seg})/{seg}))"
                               for i, c in enumerate(chords)) + ")"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"aevalsrc='{expr}':s=44100:d={dur+1}",
         "-af", "lowpass=f=1800,aecho=0.8:0.7:60:0.3", "-c:a", "aac", str(path)])

def tc(t, srt=True):
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h):02}:{int(m):02}:{int(s):02},{int((s-int(s))*1000):03}" if srt else (f"{int(h)}:{int(m):02}:{int(s):02}" if h else f"{int(m):02}:{int(s):02}")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("scenes"); ap.add_argument("--preview", action="store_true", help="장면 그림만 만들고 멈춤")
    a = ap.parse_args(); need("ffmpeg"); cfg = load_config()
    sp = Path(a.scenes).resolve(); spec = yaml.safe_load(open(sp, encoding="utf-8"))
    name = sp.parent.name
    short = spec.get("format", "long") == "short"
    W, H = (1080, 1920) if short else (1920, 1080)
    work = ROOT / "05_Work" / name; frames = work / "frames"
    shutil.rmtree(work / "frames", ignore_errors=True); frames.mkdir(parents=True)
    voice_dir = ROOT / "03_Voice" / name
    painter = Painter(cfg, W, H)
    maxc = 20 if short else 34
    cps = cfg["long"]["reading_chars_per_sec"]
    scenes = spec["scenes"]; clips = []; srt = []; chapters = []; t = 0.0; voiced = 0
    for i, sc in enumerate(scenes, 1):
        if sc.get("image"):
            sc["image_path"] = str((ROOT / sc["image"]) if not Path(sc["image"]).is_absolute() else sc["image"])
        caps = split_captions(sc.get("narration", ""), maxc) or [""]
        voice = find_voice(voice_dir, i)
        if voice:
            D = media_duration(voice) + 0.6; voiced += 1
            tot = sum(len(c) for c in caps) or 1
            durs = [D * len(c) / tot for c in caps]
        else:
            durs = [max(2.2, len(c) / cps + 0.6) for c in caps]; D = sum(durs)
        bg = frames / f"s{i:02d}_bg.png"; painter.scene(sc, i - 1, len(scenes)).save(bg)
        if a.preview: continue
        inputs = ["-loop", "1", "-framerate", str(FPS), "-t", f"{D:.3f}", "-i", str(bg)]
        flt = (f"[0:v]scale={W*2}:{H*2},zoompan=z='1+0.06*on/{int(D*FPS)}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
               f":d=1:s={W}x{H}:fps={FPS}[v0]")
        ct = 0.0; last = "v0"
        for j, (c, cd) in enumerate(zip(caps, durs), 1):
            if not c: ct += cd; continue
            cp = frames / f"s{i:02d}_c{j:02d}.png"; painter.caption(c).save(cp)
            inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{D:.3f}", "-i", str(cp)]
            nxt = f"v{j}"
            flt += f";[{last}][{inputs.count('-i')-1}:v]overlay=0:0:enable='between(t,{ct:.2f},{ct+cd:.2f})'[{nxt}]"
            srt.append(f"{len(srt)+1}\n{tc(t+ct)} --> {tc(t+ct+cd-0.05)}\n{c}\n")
            ct += cd; last = nxt
        flt += f";[{last}]fade=in:st=0:d=0.4,fade=out:st={max(D-0.4,0):.2f}:d=0.4,format=yuv420p[vout]"
        if voice:
            inputs += ["-i", str(voice)]
            amap = f"{inputs.count('-i') - 1}:a"
            flt += f";[{amap}]aresample=44100,apad,atrim=0:{D:.3f}[aout]"
        else:
            flt += f";anullsrc=r=44100:cl=stereo,atrim=0:{D:.3f}[aout]"
        clip = work / f"scene{i:02d}.mp4"
        run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", flt, "-map", "[vout]", "-map", "[aout]",
             "-t", f"{D:.3f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
             "-c:a", "aac", "-ar", "44100", "-ac", "2", str(clip)])
        clips.append(clip); chapters.append((t, sc.get("chapter") or sc.get("heading", "").replace("\n", " ")))
        t += D
        print(f"  장면 {i}/{len(scenes)} 완료 ({D:.1f}초{', 녹음 사용' if voice else ''})")
    if a.preview:
        print(f"미리보기 그림: {frames}"); return
    lst = work / "list.txt"; lst.write_text("".join(f"file '{c}'\n" for c in clips))
    joined = work / "joined.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])
    # 배경음악: 04_Media/music 의 지정 곡 → 없으면 합성 음악(저작권 문제 없음)
    music = spec.get("music")
    mp = (ROOT / music) if music and music not in ("auto", "none") else None
    if music != "none" and not mp:
        cands = sorted(p for p in (ROOT / "04_Media" / "music").glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a"))
        mp = cands[0] if cands else None
        if not mp:
            mp = work / "synth_music.m4a"; synth_music(mp, t)
    outdir = ROOT / "07_Final_Videos" / ("shorts" if short else "long") / name
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / "final_video.mp4"
    if mp:
        vol = 0.10 if voiced else 0.35
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(joined), "-stream_loop", "-1", "-i", str(mp), "-filter_complex",
             f"[1:a]volume={vol},afade=in:d=2,afade=out:st={max(t-3,0):.2f}:d=3,atrim=0:{t:.2f}[m];[0:a][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)])
    else:
        shutil.copy(joined, out)
    (outdir / "subtitles.srt").write_text("\n".join(srt), encoding="utf-8")
    meta = spec.get("youtube", {})
    chap = "\n".join(f"{tc(s, False)} {h}" for s, h in chapters) if not short and len(chapters) >= 3 else ""
    (outdir / "title_description.md").write_text(
        f"# 제목 후보\n" + "\n".join(f"- {x}" for x in meta.get("titles", [spec.get("title", "")])) +
        f"\n\n# 설명란\n```\n{meta.get('description','').strip()}\n\n{chap}\n\n{' '.join(meta.get('hashtags', []))}\n```\n"
        f"\n# 태그\n{', '.join(meta.get('tags', []))}\n\n# 길이\n{t/60:.1f}분 · 장면 {len(scenes)}개 · 녹음 {voiced}/{len(scenes)}장면\n",
        encoding="utf-8")
    append_log(f"| {name[:10]} | {spec.get('pillar','?')} | {spec.get('title','')} | {'쇼츠' if short else '롱폼'} | {t/60:.1f}분 | {out.relative_to(ROOT)} |")
    print(f"\n✅ 완성: {out.relative_to(ROOT)}  ({t/60:.1f}분)")
    if voiced < len(scenes):
        print(f"⚠️ 녹음 없는 장면 {len(scenes)-voiced}개: 무음+배경음악입니다. 수익화 영상은 녹음을 넣어 주세요 → 03_Voice/{name}/scene01.m4a ...")

if __name__ == "__main__":
    main()
