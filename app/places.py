"""네이버 지역 검색 API(NAVER API HUB)로 장소를 수집한다."""
import html
import re
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote

import httpx

from app.data import Area
from app.geo import distance_m
from app.usage import UsageLimitError, reserve_call

NAVER_URL = "https://naverapihub.apigw.ntruss.com/search/v1/local"
MAX_DISTANCE_M = 3000
CACHE_SECONDS = 600


class PlaceSearchError(Exception):
    """사용자에게 보여줄 수 있는 검색 오류."""


@dataclass(frozen=True)
class Place:
    name: str
    category: str
    address: str
    url: Optional[str]
    lat: float
    lng: float


_cache: Dict[str, Tuple[float, List[Place]]] = {}


def clean_text(value: str) -> str:
    """네이버가 검색어에 붙이는 <b> 태그와 HTML 엔티티를 없앤다."""
    return html.unescape(re.sub(r"</?b>", "", value))


def parse_coordinate(value: str) -> float:
    """WGS84 좌표를 도 단위로 바꾼다. 10,000,000을 곱한 정수로 오는 경우도 처리한다."""
    number = float(value)
    return number / 1e7 if abs(number) > 1000 else number


def parse_place(item: dict) -> Place:
    name = clean_text(item["title"])
    lot_address = item.get("address", "")
    address = item.get("roadAddress") or lot_address
    # 응답에 장소 ID나 지도 링크가 없어 이름과 주소로 대신한다.
    map_query = f"{name} {address}".strip()
    return Place(
        name=name,
        category=clean_text(item.get("category", "")).split(">")[-1],
        address=address,
        url="https://map.naver.com/p/search/" + quote(map_query, safe=""),
        lat=parse_coordinate(item["mapy"]),
        lng=parse_coordinate(item["mapx"]),
    )


def search_naver(client: httpx.Client, client_id: str, client_secret: str,
                 query: str, area: Area) -> List[Place]:
    """카페·블로그 리뷰가 많은 순으로 검색하고, 지역 중심에서 먼 결과는 뺀다."""
    full_query = f"{area.keyword} {query}"
    cached = _cache.get(full_query)
    if cached and time.monotonic() - cached[0] < CACHE_SECONDS:
        return cached[1]

    try:
        reserve_call()
        response = client.get(
            NAVER_URL,
            headers={"X-NCP-APIGW-API-KEY-ID": client_id,
                     "X-NCP-APIGW-API-KEY": client_secret},
            params={"query": full_query, "display": 5, "sort": "comment"},
        )
        response.raise_for_status()
    except UsageLimitError as exc:
        raise PlaceSearchError(str(exc)) from exc
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status in (401, 403):
            message = "네이버 API 키 또는 검색 API 사용 설정을 확인해 주세요."
        elif status == 429:
            message = "네이버 API 사용 한도를 넘었습니다. 나중에 다시 시도해 주세요."
        else:
            message = f"네이버 API 오류가 발생했습니다. (HTTP {status})"
        raise PlaceSearchError(message) from exc
    except httpx.RequestError as exc:
        raise PlaceSearchError("네이버 API에 연결하지 못했습니다.") from exc

    places = [parse_place(item) for item in response.json()["items"]]
    center = (area.lat, area.lng)
    places = [p for p in places
              if distance_m(center, (p.lat, p.lng)) <= MAX_DISTANCE_M]
    _cache[full_query] = (time.monotonic(), places)
    return places


def sample_places(query: str, area: Area) -> List[Place]:
    """API 키가 없을 때 화면 확인용으로 쓰는 가상의 장소."""
    return [
        Place(
            name=f"[샘플] {query} {i}",
            category=query,
            address="가상의 주소",
            url=None,
            lat=area.lat + 0.001 * i,
            lng=area.lng + 0.001 * (i % 3),
        )
        for i in range(1, 6)
    ]
