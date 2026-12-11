"""선정된 구간 → 9:16 세로 쇼츠 (얼굴 중심 자르기 + 큰 자막 + 상단 제목).
사용: .venv/bin/python scripts/cut_shorts.py 05_Work/<영상이름>/clips.yaml
clips.yaml 예시:
  source: 00_Sermon_Inbox/2027-01-03_설교.mp4
  clips:
    - id: 1
      start: "12:03.5"      # 분:초 또는 초
      end: "12:58.0"
      title: "하나님은 늦지 않으신다"   # 화면 상단 제목 (2줄 이내)
      scripture: "창세기 50:20"        # 선택: 하단 작은 글씨
  원본은 절대 수정하지 않는다."""
import argparse, json, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, load_config, need, run, media_duration, slugify, append_log
import yaml

W, H = 1080, 1920

def secs(v):
    if isinstance(v, (int, float)): return float(v)
    p = [float(x) for x in str(v).split(":")]
    return p[0]*3600+p[1]*60+p[2] if len(p) == 3 else (p[0]*60+p[1] if len(p) == 2 else p[0])

def face_center_x(video, start, end, src_w):
    """구간에서 프레임 몇 장을 뽑아 얼굴의 가로 위치(중앙값)를 찾는다. 못 찾으면 None."""
    import cv2
    cap = cv2.VideoCapture(str(video))
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    xs = []
    for i in range(12):
        cap.set(cv2.CAP_PROP_POS_MSEC, (start + (end-start)*(i+0.5)/12) * 1000)
        ok, fr = cap.read()
        if not ok: continue
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        faces = casc.detectMultiScale(g, 1.1, 6, minSize=(int(g.shape[0]*0.06),)*2)
        if len(faces):
            x, y, w, h = max(faces, key=lambda f: f[2]*f[3])
            xs.append((x + w/2) * src_w / g.shape[1])
    cap.release()
    return statistics.median(xs) if len(xs) >= 3 else None

def ass_time(t):
    return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"

def build_ass(words, start, end, title, scripture, cfg, path):
    st = cfg["style"]; n = cfg["shorts"]["subtitle_chars_per_line"]
    fontname = st.get("subtitle_font", "Apple SD Gothic Neo")
    def col(h):  # #RRGGBB → &H00BBGGRR
        h = h.lstrip("#"); return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}"
    lines = []
    # 단어를 모아 한 줄(최대 n글자) 자막 묶음으로
    cur, cs = "", None
    for w in words:
        if w["e"] < start or w["s"] > end: continue
        txt = w["w"].strip()
        if not txt: continue
        if cs is None: cs = max(w["s"], start)
        cand = (cur + " " + txt).strip()
        if len(cand) > n and cur:
            lines.append((cs, w["s"], cur)); cur, cs = txt, w["s"]
        else:
            cur = cand
        ce = min(w["e"], end)
        if txt[-1:] in ".?!" and len(cur) >= 4:
            lines.append((cs, ce, cur)); cur, cs = "", None
    if cur: lines.append((cs, min(end, ce), cur))
    name = cfg["channel"].get("preacher_name", "") if cfg["shorts"].get("show_preacher_name") else ""
    foot = " · ".join(x for x in [scripture, name] if x)
    dur = end - start
    ev = []
    for a, b, t in lines:
        ev.append(f"Dialogue: 1,{ass_time(a-start)},{ass_time(max(b-start, a-start+0.4))},Sub,,0,0,0,,{t}")
    if title and cfg["shorts"].get("title_on_top", True):
        t2 = title.replace("\n", "\\N")
        ev.append(f"Dialogue: 0,{ass_time(0)},{ass_time(dur)},Title,,0,0,0,,{t2}")
    if foot:
        ev.append(f"Dialogue: 0,{ass_time(0)},{ass_time(dur)},Foot,,0,0,0,,{foot}")
    path.write_text(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{fontname},78,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,6,2,2,60,60,560,1
Style: Title,{fontname},84,{col(st['accent'])},&H00FFFFFF,&H00000000,&HB4000000,1,0,0,0,100,100,0,0,3,18,0,8,70,70,190,1
Style: Foot,{fontname},44,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,3,0,2,60,60,300,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n", encoding="utf-8")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("clips"); ap.add_argument("--only", type=int)
    a = ap.parse_args(); need("ffmpeg"); cfg = load_config()
    spec = yaml.safe_load(open(a.clips, encoding="utf-8"))
    src = (ROOT / spec["source"]).resolve() if not Path(spec["source"]).is_absolute() else Path(spec["source"])
    work = Path(a.clips).resolve().parent
    tj = work / "transcript.json"
    words = [w for s in json.load(open(tj, encoding="utf-8")) for w in s["words"]] if tj.exists() else []
    info = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", str(src)]))["streams"][0]
    sw, sh = info["width"], info["height"]
    outdir = ROOT / "07_Final_Videos" / "shorts" / src.stem
    outdir.mkdir(parents=True, exist_ok=True)
    for c in spec["clips"]:
        if a.only and c["id"] != a.only: continue
        s, e = secs(c["start"]), secs(c["end"])
        ass = work / f"clip{c['id']:02d}.ass"
        build_ass(words, s, e, c.get("title", ""), c.get("scripture", ""), cfg, ass)
        fx = face_center_x(src, s, e, sw)
        cw = int(sh * 9 / 16) // 2 * 2
        assf = str(ass).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        if fx is not None and cw <= sw:
            # 얼굴이 가운데 오도록 세로로 자르기
            x = int(min(max(fx - cw/2, 0), sw - cw))
            vf = f"crop={cw}:{sh}:{x}:0,scale={W}:{H},setsar=1,subtitles='{assf}'"
            layout = "얼굴 중심"
        else:
            # 얼굴을 못 찾으면: 흐린 배경 + 원본 전체를 가운데 배치
            vf = None; layout = "흐린 배경"
        out = outdir / f"{c['id']:02d}_{slugify(c.get('title','short').replace(chr(10),' '))}.mp4"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(s), "-to", str(e), "-i", str(src)]
        if vf:
            cmd += ["-vf", vf]
        else:
            cmd += ["-filter_complex", f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.15[bg];"
                    f"[b]scale={W}:-2[fg];[bg][fg]overlay=0:(H-h)/2-80,setsar=1,subtitles='{assf}'"]
        cmd += ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)]
        run(cmd)
        d = media_duration(out)
        meta = out.with_suffix(".md")
        meta.write_text(f"# {c.get('title','')}\n\n- 원본: {src.name} {c['start']} ~ {c['end']}\n- 길이: {d:.1f}초 · 배치: {layout}\n"
                        f"- 성경: {c.get('scripture','')}\n\n## 유튜브 제목\n{c.get('yt_title', c.get('title',''))} #shorts\n\n"
                        f"## 설명\n{c.get('description','')}\n\n## 선정 이유\n{c.get('reason','')}\n", encoding="utf-8")
        append_log(f"| {src.stem[:10]} | A | {c.get('title','')} | 쇼츠 | {d:.0f}초 | {out.relative_to(ROOT)} |")
        print(f"✅ {out.relative_to(ROOT)}  ({d:.1f}초, {layout})")

if __name__ == "__main__":
    main()
