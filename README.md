# naverMap-efficient-search

강남권·과천·판교·서현·별내·석계·태릉입구의 음식점, 카페, 술집, 활동 장소를 지역마다 리뷰 많은 순으로 나열하는 개인 프로젝트입니다.
네이버 지역 검색 API(NAVER API HUB)를 사용하며, 장소 이름을 누르면 네이버지도가 열립니다. 네이버의 공식 서비스가 아닙니다.

## 실행

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # NAVER_CLIENT_ID, NAVER_CLIENT_SECRET 입력
.venv/bin/uvicorn app.main:app --reload
```

http://127.0.0.1:8000 에서 확인합니다. API 키가 없으면 가상의 장소가 나오는 샘플 모드로 실행됩니다.

## 제한

- 순서는 네이버 카페·블로그 리뷰 개수 기준입니다. API가 리뷰 개수와 별점은 알려주지 않습니다.
- 검색어마다 최대 5곳이 나옵니다.
- 요금 방지를 위해 네이버 API는 하루 300회까지만 호출합니다. 한도는 `app/usage.py`의 `DAILY_CALL_LIMIT`에서 바꿀 수 있습니다.

## 테스트

```bash
.venv/bin/python -m pytest
```
