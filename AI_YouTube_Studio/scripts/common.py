"""공통 도구: 경로, 설정, 비밀키(.env), 한글 폰트, ffmpeg 실행."""
import glob, json, os, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def keep_awake():
    """Mac: 이 프로그램이 도는 동안에만 잠자기 방지(화면은 꺼져도 됨). 프로그램이 끝나면 자동 해제."""
    if sys.platform == "darwin" and shutil.which("caffeinate") and not os.environ.get("AYS_AWAKE"):
        os.environ["AYS_AWAKE"] = "1"
        subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


keep_awake()


def load_config():
    import yaml
    with open(ROOT / "config" / "channel.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_env():
    """.env 파일의 KEY=VALUE 를 읽는다 (비밀키는 코드에 쓰지 않는다)."""
    env = {}
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    for k, v in env.items():
        os.environ.setdefault(k, v)
    return env


FONT_CANDIDATES = [
    # (경로 패턴, ttc 인덱스)
    ("~/Library/Fonts/NotoSansKR*.ttf", 0),
    ("/Library/Fonts/NotoSansKR*.ttf", 0),
    ("~/Library/Fonts/NotoSansCJK*.ttc", 1),
    ("/System/Library/Fonts/AppleSDGothicNeo.ttc", 0),
    ("/System/Library/Fonts/Supplemental/AppleGothic.ttf", 0),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK*.ttc", 1),
    ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 0),
]


def find_font_path(cfg=None):
    if cfg and cfg.get("style", {}).get("font_file"):
        p = os.path.expanduser(cfg["style"]["font_file"])
        if os.path.exists(p):
            return p, 0
    for pat, idx in FONT_CANDIDATES:
        hits = sorted(glob.glob(os.path.expanduser(pat)))
        if hits:
            return hits[0], idx
    sys.exit("한글 폰트를 찾지 못했습니다. config/channel.yaml 의 style.font_file 에 폰트 경로를 적어 주세요.")


def font(size, bold=False, cfg=None):
    from PIL import ImageFont
    path, idx = find_font_path(cfg)
    f = ImageFont.truetype(path, size, index=idx)
    if bold:
        try:  # 가변 폰트(Noto Sans KR 등)는 굵기 변경 가능
            f.set_variation_by_name("Bold")
        except Exception:
            pass
    return f


def need(tool):
    if not shutil.which(tool):
        sys.exit(f"'{tool}' 프로그램이 없습니다. '/setup' 을 먼저 실행해 주세요.")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-3000:])
        raise SystemExit(f"실행 실패: {' '.join(map(str, cmd[:6]))} ...")
    return r.stdout


def media_duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)])
    return float(json.loads(out)["format"]["duration"])


def slugify(s):
    s = re.sub(r"[^\w가-힣\- ]", "", s).strip().replace(" ", "_")
    return s[:60] or "untitled"


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def append_log(line):
    p = ROOT / "09_Reports" / "production_log.md"
    if not p.exists():
        p.write_text("| 날짜 | 축 | 제목 | 형식 | 길이 | 파일 |\n|---|---|---|---|---|---|\n", encoding="utf-8")
    with open(p, "a", encoding="utf-8") as f:
        f.write(line.rstrip() + "\n")
