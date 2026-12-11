"""설치 상태 점검: 무엇이 준비됐고 무엇이 빠졌는지 쉬운 말로 알려준다."""
import importlib, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, find_font_path, load_env

ok = True
def show(name, good, fix=""):
    global ok
    print(("✅ " if good else "❌ ") + name + ("" if good else f"  → {fix}"))
    ok = ok and good

show("FFmpeg (영상 편집)", bool(shutil.which("ffmpeg")), "brew install ffmpeg")
for mod, label in [("PIL", "Pillow (그래픽)"), ("yaml", "PyYAML (설정)"), ("numpy", "NumPy"),
                   ("cv2", "OpenCV (얼굴 위치)"), ("faster_whisper", "faster-whisper (설교 자막)"), ("requests", "requests")]:
    try:
        importlib.import_module(mod); show(label, True)
    except Exception:
        show(label, False, ".venv/bin/pip install -r requirements.txt")
try:
    p, _ = find_font_path(); show(f"한글 폰트: {p}", True)
except SystemExit:
    show("한글 폰트", False, "brew install --cask font-noto-sans-kr")
env = load_env()
print(("✅ " if env.get("YOUTUBE_API_KEY") else "➖ ") + "YouTube API 키 (선택: 주제 조사 자동화)")
print(("✅ " if env.get("PEXELS_API_KEY") else "➖ ") + "Pexels API 키 (선택: 무료 사진 자동 검색)")
music = [p for p in (ROOT / "04_Media" / "music").glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a")]
print(("✅ " if music else "➖ ") + f"배경음악 {len(music)}곡 (없으면 자체 합성 음악 사용)")
print("\n준비 완료!" if ok else "\n❌ 표시된 항목을 설치해야 합니다.")
