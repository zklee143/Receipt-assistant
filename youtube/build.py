"""PNG 프레임 → MP4 (배경음악 + 장면 전환 페이드) + SRT 자막.
사용법: python3 build.py <frames_dir> <out.mp4> <long|short>"""
import json, subprocess, sys, os
fdir, out, mode = sys.argv[1:4]
frames = json.load(open(f"{fdir}/frames.json"))
cps = 7.0 if mode == "long" else 5.5          # 초당 읽는 글자 수
mn = 3.2 if mode == "long" else 4.2
for f in frames:
    f["dur"] = round(max(mn, len(f["text"]) / cps + 1.0), 2)
total = sum(f["dur"] for f in frames)

def ts(t):
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h):02}:{int(m):02}:{int(s):02},{int(round((s-int(s))*1000)):03}"
t = 0; srt = []
for i, f in enumerate(frames, 1):
    srt.append(f"{i}\n{ts(t)} --> {ts(t+f['dur']-0.1)}\n{f['text']}\n"); t += f["dur"]
open(out.replace(".mp4", ".srt"), "w").write("\n".join(srt))

# 장면 단위 클립: 같은 장면 안은 자막만 바뀌고, 장면 시작/끝에 페이드
clips = []; tmp = f"{fdir}/clips"; os.makedirs(tmp, exist_ok=True)
scenes = sorted({f["scene"] for f in frames})
for s in scenes:
    fs = [f for f in frames if f["scene"] == s]
    lst = f"{tmp}/s{s}.txt"
    with open(lst, "w") as fh:
        for f in fs: fh.write(f"file '{os.path.abspath(f['file'])}'\nduration {f['dur']}\n")
        fh.write(f"file '{os.path.abspath(fs[-1]['file'])}'\n")
    d = sum(f["dur"] for f in fs); c = f"{tmp}/s{s}.mp4"
    subprocess.run(["ffmpeg","-loglevel","error","-y","-f","concat","-safe","0","-i",lst,
        "-vf",f"fps=30,format=yuv420p,fade=in:st=0:d=0.35,fade=out:st={d-0.35}:d=0.35",
        "-t",str(d),"-c:v","libx264","-preset","medium","-crf","20",c], check=True)
    clips.append(c)
with open(f"{tmp}/all.txt","w") as fh:
    for c in clips: fh.write(f"file '{os.path.abspath(c)}'\n")

# 배경음악: 잔잔한 4코드 패드(C-Am-F-G) 합성, 낮은 볼륨
chords = [(261.63,329.63,392.0),(220.0,261.63,329.63),(174.61,220.0,261.63),(196.0,246.94,293.66)]
seg = 4.0
def tone(fr): return "+".join(f"sin(2*PI*{x}*t)+0.3*sin(2*PI*{x*2}*t)" for x in fr)
expr = "0.06*(" + "+".join(
    f"between(mod(t,{seg*4}),{i*seg},{(i+1)*seg})*({tone(c)})*(0.6+0.4*sin(PI*mod(t,{seg})/{seg}))"
    for i, c in enumerate(chords)) + ")"
subprocess.run(["ffmpeg","-loglevel","error","-y","-f","concat","-safe","0","-i",f"{tmp}/all.txt",
    "-f","lavfi","-i",f"aevalsrc='{expr}':s=44100:d={total}",
    "-filter_complex",f"[1]lowpass=f=1800,aecho=0.8:0.7:60:0.3,afade=in:d=2,afade=out:st={total-3}:d=3,volume=0.9[a]",
    "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",out], check=True)
print(f"{out}: {total:.1f}s, {len(frames)} captions")
