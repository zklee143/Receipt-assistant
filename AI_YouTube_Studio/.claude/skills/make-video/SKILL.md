---
name: make-video
description: 주제를 받아(또는 추천해서) 대본·썸네일·영상을 만든다. 롱폼(16:9) 또는 쇼츠(9:16). 설교자 돕기, 복음 소개, 찬송가 이야기, 건전한 문화 영상에 사용. "영상 만들어", "롱폼", "대본 써줘" 요청에 사용.
---
# 대본 기반 영상 제작 (축 B~E)

## 0. 주제와 형식 정하기
- 주제가 없으면 최신 `01_Topic_Research/` 보고서에서 추천 1순위를 제안하거나 `/find-topics` 를 권한다.
- `09_Reports/production_log.md` 의 최근 형식과 겹치지 않게 구성을 바꾼다(예: 질문형, 이야기형, 비교형, 리스트형, 인물 탐구형).

## 1. 썸네일 문구 먼저 (목적지 먼저)
- 썸네일 시안 2~3개(top 작은 줄 + main 큰 문구 2줄 이내)와 제목 후보 2~3개를 먼저 정한다(묻지 않고 결정).
- 영상은 그 약속을 반드시 지킨다(낚시 금지).

## 2. 조사와 대본
- 사실·역사·숫자는 웹에서 확인하고 `02_Scripts/<YYYY-MM-DD_주제>/sources.md` 에 출처·확인 날짜 기록. 확인 안 된 내용은 쓰지 않는다.
- 성경은 장·절 표기, 긴 인용 시 번역본 저작권 확인(CLAUDE.md §4).
- **사람의 관점 넣기**: 설교학적 통찰, 목회 현장의 질문, "제가 설교를 준비하며 발견한 것" 같은 1인칭 해설 자리를 만들고,
  그 부분은 [목사님 경험: ___] 빈칸으로 표시해 목사님께 채워 달라고 요청한다. 경험담을 지어내지 않는다.
- 구성: 첫 15초 안에 질문/반전 → 배경 → 핵심 → 적용/의미 → 마무리.
- 길이: 롱폼 6~10분 ≈ 장면 15~30개, 내레이션 2,400~4,000자 / 쇼츠 4~7장면, 150~300자.
- `02_Scripts/_example_long_grace/scenes.yaml`, `_example_short_waiting/scenes.yaml` 형식을 따라 `scenes.yaml` 작성.
  장면마다 points 는 화면에 보일 핵심 3개 이하, narration 은 실제 말하는 문장.
- 대본은 Claude가 완성한다. 사용자에게는 녹음할 원고만 전달한다.

## 3. 녹음 안내 (수익화의 핵심)
- `02_Scripts/<폴더>/narration_for_recording.md` 생성: 장면 번호별 낭독 원고.
- 사용자에게: "아이폰 '음성 메모'로 장면마다 따로 녹음해서 `03_Voice/<폴더>/scene01.m4a, scene02.m4a …` 이름으로 넣어 주세요. 조용한 방에서, 폰을 입에서 한 뼘 거리." (AirDrop으로 Mac에 보내는 법도 안내)
- 녹음 없이 진행하라고 하면 무음+배경음악 시안으로 만들되, "수익화용은 녹음 권장"이라고 알린다.

## 4. 자료(선택)
- 사진이 필요하면 `PEXELS_API_KEY` 가 있을 때 `.venv/bin/python scripts/fetch_media.py "영어 검색어" --n 3` → scenes.yaml 의 `image:` 에 지정. 기록은 자동으로 `08_Licenses/media_log.csv`.
- 사람 얼굴이 크게 나오는 사진, 상표·로고, 출처 불명 이미지는 쓰지 않는다.

## 5. 제작과 검수
1. `.venv/bin/python scripts/make_video.py 02_Scripts/<폴더>/scenes.yaml --preview` → `05_Work/<폴더>/frames/` 그림 몇 장을 직접 열어 글자 넘침·겹침 확인 후 고침.
2. `.venv/bin/python scripts/make_video.py 02_Scripts/<폴더>/scenes.yaml`
3. `.venv/bin/python scripts/thumbnail.py 02_Scripts/<폴더>/scenes.yaml`
4. 완성 영상에서 3~4프레임 확인, 길이 확인.
5. 보고: 파일 위치(영상, 썸네일 A/B, title_description.md, subtitles.srt), 업로드 체크리스트:
   비공개 업로드 → 저작권 검사 확인 → 썸네일 '테스트 및 비교'에 A/B 등록 → 자막 파일 업로드 → 공개.
