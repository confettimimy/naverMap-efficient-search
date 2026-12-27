# naverMap-efficient-search

강남권·과천·판교·서현·별내·석계·태릉입구의 음식점, 카페, 술집, 활동을 지역마다 리뷰 많은 순으로 나열하는 웹앱. FastAPI + Jinja2, Python 3.9 호환.

- `app/data.py`: 지역, 카테고리, 검색어
- `app/places.py`: 네이버 지역 검색 API 수집
- `app/usage.py`: 하루 호출 한도
- `app/geo.py`: 거리 계산(지역에서 먼 결과 제외)
- 실행: `.venv/bin/uvicorn app.main:app --reload`
- 테스트: `.venv/bin/python -m pytest`

## 작업 규칙

- 커밋과 푸시는 사용자가 직접 한다. Claude는 변경 요약과 커밋 메시지 초안만 제공한다.
- API 키는 `.env`에만 둔다.
- 네이버 API 호출은 반드시 `app/usage.py`의 하루 한도를 거친다. 한도를 사용자 확인 없이 올리거나 없애지 않는다.
- 네이버 API에서는 무료인 지역 검색(Local)만 쓴다. 과금이 발생했거나 유료 전환 안내를 발견하면 호출을 멈추고 답변 맨 위에 `🔴 **과금 경고**`로 알린다.
- 지도 화면을 직접 크롤링하지 않고 공식 API를 사용한다.
- API가 리뷰 개수를 주지 않으므로 서로 다른 검색어의 결과를 하나의 순위로 합치지 않는다.
