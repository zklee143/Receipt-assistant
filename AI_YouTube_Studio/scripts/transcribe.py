"""설교 영상 → 단어별 시간이 있는 자막 (무료, Mac에서 직접 실행).
사용: .venv/bin/python scripts/transcribe.py 00_Sermon_Inbox/2027-01-03_설교.mp4
결과: 05_Work/<영상이름>/transcript.json, transcript.txt(시간 표시, Claude가 읽고 구간을 고름)"""
import argparse, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, load_config, need, run

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--model", default=None)
a = ap.parse_args()
need("ffmpeg")
cfg = load_config()
video = Path(a.video).resolve()
work = ROOT / "05_Work" / video.stem
work.mkdir(parents=True, exist_ok=True)

wav = work / "audio16k.wav"   # 원본은 건드리지 않고 음성만 복사
run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(wav)])

from faster_whisper import WhisperModel
model_name = a.model or cfg["transcribe"]["model"]
print(f"음성 인식 모델 '{model_name}' 준비 중... (처음 한 번은 모델 다운로드로 시간이 걸립니다)")
model = WhisperModel(model_name, device="auto", compute_type="int8")
t0 = time.time()
segs, info = model.transcribe(str(wav), language=cfg["transcribe"]["language"], word_timestamps=True,
                              vad_filter=True, beam_size=5)
out = []
for s in segs:
    out.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                "words": [{"s": round(w.start, 2), "e": round(w.end, 2), "w": w.word} for w in (s.words or [])]})
    print(f"\r진행: {s.end/60:5.1f}분 / {info.duration/60:.1f}분", end="", flush=True)
print()
(work / "transcript.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

def tc(t): return f"{int(t//60):02d}:{t%60:05.2f}"
(work / "transcript.txt").write_text("\n".join(f"[{tc(s['start'])} → {tc(s['end'])}] {s['text']}" for s in out), encoding="utf-8")
print(f"완료 ({(time.time()-t0)/60:.1f}분): {work/'transcript.txt'}")
