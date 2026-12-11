---
name: setup
description: 처음 한 번 실행. Mac에 영상 제작 도구(Homebrew, FFmpeg, Python 패키지, 한글 폰트)를 설치하고 점검한다. 사용자가 "설치", "세팅", "준비"를 말하거나 프로그램이 없다는 오류가 날 때 사용.
---
# 처음 설치 (Mac)

사용자는 코딩을 모른다. 각 단계 전에 **무엇을 왜 설치하는지 한 줄로** 말하고 진행한다. 모두 무료 도구다.

1. 점검: `uname -m`, `sw_vers`, `which brew python3 ffmpeg`.
2. **Homebrew가 없으면**: 비밀번호 입력이 필요하므로 직접 설치하지 말고 사용자에게 안내한다.
   > 터미널(⌘+스페이스 → "터미널")을 열고 아래 한 줄을 붙여넣고 엔터 → Mac 로그인 비밀번호 입력(글자가 안 보여도 정상) → 끝나면 "다 됐어"라고 말해 주세요.
   > `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"`
   설치 후 화면 마지막의 "Next steps" 두 줄(eval ... brew shellenv)도 실행하도록 안내한다.
3. `brew install ffmpeg python@3.12` (이미 있으면 건너뜀).
4. 한글 폰트: `brew install --cask font-noto-sans-kr` (실패하면 Mac 기본 Apple SD Gothic Neo 사용 — 문제없음).
5. 프로젝트 폴더에서 가상환경: `python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt`
6. 점검: `.venv/bin/python scripts/check_setup.py` 결과를 쉬운 말로 요약.
7. `.env` 가 없으면 `cp .env.example .env` (키는 비워둬도 됨).
8. 음성 인식 모델은 첫 설교를 처리할 때 자동 다운로드된다(약 1.5GB, 한 번만)고 알려준다.
9. 시험 제작: `.venv/bin/python scripts/make_video.py 02_Scripts/_example_short_waiting/scenes.yaml` 로 30초 시안을 만들어 정상 작동을 확인하고, 사용자에게 `07_Final_Videos/shorts/_example_short_waiting/final_video.mp4` 를 열어 보라고 안내.
10. 끝으로 "이제 `00_Sermon_Inbox` 폴더에 설교 영상을 넣고 `/make-shorts` 라고 입력하시면 됩니다" 라고 안내.
