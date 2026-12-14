"""Pexels 무료 사진 검색·다운로드 + 라이선스 자동 기록 (상업적 이용 가능, 출처표시 선택).
사용: .venv/bin/python scripts/fetch_media.py "sunrise mountain" --n 3 --orientation landscape
필요: .env 에 PEXELS_API_KEY (pexels.com/api 에서 무료 발급)"""
import argparse, csv, datetime, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, load_env, slugify
import requests

ap = argparse.ArgumentParser(); ap.add_argument("query"); ap.add_argument("--n", type=int, default=3)
ap.add_argument("--orientation", default="landscape", choices=["landscape", "portrait", "square"])
a = ap.parse_args(); load_env()
key = os.environ.get("PEXELS_API_KEY")
if not key:
    sys.exit("PEXELS_API_KEY 가 없습니다. 시작하기.md 의 'Pexels 키 만들기'를 참고하세요. (없으면 사진 없이 그래픽 배경으로 제작됩니다)")
r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": key},
                 params={"query": a.query, "per_page": a.n, "orientation": a.orientation}, timeout=30)
r.raise_for_status()
outdir = ROOT / "04_Media" / "images"; outdir.mkdir(parents=True, exist_ok=True)
log = ROOT / "08_Licenses" / "media_log.csv"; new = not log.exists()
with open(log, "a", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    if new: w.writerow(["file", "source_url", "creator", "license", "commercial_use", "attribution_required", "date"])
    for p in r.json().get("photos", []):
        fn = outdir / f"pexels_{p['id']}_{slugify(a.query)}.jpg"
        fn.write_bytes(requests.get(p["src"]["large2x"], timeout=60).content)
        w.writerow([fn.relative_to(ROOT), p["url"], p["photographer"], "Pexels License (pexels.com/license)", "yes", "no (권장)", datetime.date.today()])
        print("✅", fn.relative_to(ROOT), "-", p["photographer"])
