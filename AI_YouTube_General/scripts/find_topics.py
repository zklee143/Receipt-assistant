"""유튜브 인기 주제 조사 (YouTube Data API 무료 할당량).
최근 N일 영상 중 '구독자 대비 조회수'와 '하루 평균 조회수'가 높은 것을 찾아 보고서로 만든다.
사용: .venv/bin/python scripts/find_topics.py   (검색어는 config/channel.yaml 의 topics.queries)
필요: .env 에 YOUTUBE_API_KEY. 키가 없으면 Claude가 웹 검색으로 대신 조사한다(/find-topics)."""
import datetime as dt, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, load_config, load_env
import requests

API = "https://www.googleapis.com/youtube/v3/"
load_env(); cfg = load_config()["topics"]; key = os.environ.get("YOUTUBE_API_KEY")
if not key:
    sys.exit("YOUTUBE_API_KEY 가 없습니다. (선택 기능) /find-topics 는 웹 검색으로 대신 조사합니다.")
def get(ep, **p):
    r = requests.get(API + ep, params={**p, "key": key}, timeout=30); r.raise_for_status(); return r.json()
now = dt.datetime.now(dt.timezone.utc); after = (now - dt.timedelta(days=cfg["days"])).strftime("%Y-%m-%dT%H:%M:%SZ")
rows = []
for q in cfg["queries"]:
    ids = [it["id"]["videoId"] for it in get("search", part="snippet", q=q, type="video", order="viewCount",
           publishedAfter=after, maxResults=cfg["max_per_query"]).get("items", [])]   # 검색 1회 = 할당량 100
    if not ids: continue
    vids = get("videos", part="snippet,statistics,contentDetails", id=",".join(ids))["items"]
    chs = {c["id"]: c for c in get("channels", part="statistics", id=",".join({v["snippet"]["channelId"] for v in vids}))["items"]}
    for v in vids:
        views = int(v["statistics"].get("viewCount", 0)); pub = dt.datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
        days = max((now - pub).total_seconds() / 86400, 0.5)
        ch = chs.get(v["snippet"]["channelId"], {}).get("statistics", {})
        subs = int(ch.get("subscriberCount", 0)) if not ch.get("hiddenSubscriberCount") else 0
        rows.append(dict(q=q, title=v["snippet"]["title"], url=f"https://youtu.be/{v['id']}", ch=v["snippet"]["channelTitle"],
                         views=views, subs=subs, per_day=views / days, ratio=(views / subs) if subs else None,
                         date=pub.date().isoformat(), dur=v["contentDetails"]["duration"]))
rows.sort(key=lambda r: (r["ratio"] or 0) * 0.5 + r["per_day"] / 10000, reverse=True)
out = ROOT / "01_Topic_Research" / f"{now.date()}_youtube_data.md"
lines = [f"# 유튜브 인기 영상 데이터 ({now.date()}, 최근 {cfg['days']}일)\n", "실제 API 수치입니다. 구독자 비공개 채널은 비율 '-'.\n",
         "| 검색어 | 제목 | 채널 | 조회수 | 구독자 | 조회/구독 | 하루 조회 | 게시일 | 길이 |", "|---|---|---|---|---|---|---|---|---|"]
for r in rows[:60]:
    lines.append(f"| {r['q']} | [{r['title'][:45]}]({r['url']}) | {r['ch'][:20]} | {r['views']:,} | {r['subs']:,} | "
                 f"{r['ratio']:.1f}배 | {r['per_day']:,.0f} | {r['date']} | {r['dur']} |" if r["ratio"] else
                 f"| {r['q']} | [{r['title'][:45]}]({r['url']}) | {r['ch'][:20]} | {r['views']:,} | - | - | {r['per_day']:,.0f} | {r['date']} | {r['dur']} |")
out.write_text("\n".join(lines), encoding="utf-8"); print("✅", out.relative_to(ROOT), f"({len(rows)}개 영상)")
