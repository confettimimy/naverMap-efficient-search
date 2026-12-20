import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.data import ALL_AREAS, AREAS, CATEGORIES
from app.places import PlaceSearchError, sample_places, search_naver
from app.usage import usage_warning

BASE = Path(__file__).parent
load_dotenv(BASE.parent / ".env")

app = FastAPI(title="naverMap-efficient-search")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")


def plan_searches(area: str, category: str):
    """화면에 나열할 (제목, 지역, 검색어) 목록을 만든다."""
    queries = CATEGORIES[category]
    if area == ALL_AREAS:
        return [(name, item, queries[0]) for name, item in AREAS.items()]
    return [(query, AREAS[area], query) for query in queries]


@app.get("/", response_class=HTMLResponse)
def index(request: Request, area: str = "", category: str = ""):
    client_id = os.getenv("NAVER_CLIENT_ID", "").strip()
    client_secret = os.getenv("NAVER_CLIENT_SECRET", "").strip()
    has_keys = bool(client_id and client_secret)
    groups, error = [], None

    if (area == ALL_AREAS or area in AREAS) and category in CATEGORIES:
        searches = plan_searches(area, category)
        try:
            if has_keys:
                with httpx.Client(timeout=5) as client:
                    for title, item, query in searches:
                        groups.append((title, search_naver(
                            client, client_id, client_secret, query, item)))
            else:
                groups = [(title, sample_places(query, item))
                          for title, item, query in searches]
        except PlaceSearchError as exc:
            error = str(exc)  # 그 전까지 찾은 결과는 그대로 보여준다.
    elif area or category:
        error = "지역과 카테고리를 목록에서 선택해 주세요."

    return templates.TemplateResponse(request, "index.html", {
        "areas": [ALL_AREAS, *AREAS], "categories": CATEGORIES,
        "area": area, "category": category,
        "groups": groups, "error": error, "sample_mode": not has_keys,
        "billing_warning": usage_warning(),
    })
