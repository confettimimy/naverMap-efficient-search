import httpx
import pytest
from fastapi.testclient import TestClient

from app import places, usage
from app.data import AREAS, CATEGORIES
from app.geo import distance_m
from app.main import app

AREA = AREAS["판교"]
ITEM = {
    "title": "<b>판교</b> 테스트 &amp; 카페", "link": "", "category": "음식점>카페",
    "address": "경기도 성남시 분당구", "roadAddress": "",
    "mapx": "1271112000", "mapy": "373948000",
}


@pytest.fixture(autouse=True)
def clean(monkeypatch, tmp_path):
    monkeypatch.setattr(usage, "USAGE_FILE", tmp_path / "usage.json")
    monkeypatch.setenv("NAVER_CLIENT_ID", "")
    monkeypatch.setenv("NAVER_CLIENT_SECRET", "")
    places._cache.clear()


def mock_client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_distance():
    assert distance_m((37.0, 127.0), (37.0, 127.0)) == 0
    assert distance_m((37.0, 127.0), (38.0, 127.0)) == pytest.approx(111_195, abs=10)


def test_naver_request_parse_and_cache():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={"items": [ITEM]})

    with mock_client(handler) as client:
        first = places.search_naver(client, "id", "secret", "카페", AREA)
        second = places.search_naver(client, "id", "secret", "카페", AREA)
    assert first == second and len(calls) == 1
    assert calls[0].headers["X-NCP-APIGW-API-KEY-ID"] == "id"
    assert calls[0].headers["X-NCP-APIGW-API-KEY"] == "secret"
    assert calls[0].url.params["query"] == "판교 카페"
    assert calls[0].url.params["sort"] == "comment"
    place = first[0]
    assert place.name == "판교 테스트 & 카페"
    assert place.category == "카페"
    assert place.address == "경기도 성남시 분당구"
    assert (place.lat, place.lng) == pytest.approx((37.3948, 127.1112))
    assert place.url.startswith("https://map.naver.com/p/search/")


def test_coordinate_formats():
    assert places.parse_coordinate("1271112000") == pytest.approx(127.1112)
    assert places.parse_coordinate("127.1112") == pytest.approx(127.1112)


def test_far_places_are_excluded():
    far = {**ITEM, "mapx": "1290000000", "mapy": "351000000"}
    with mock_client(lambda r: httpx.Response(200, json={"items": [far]})) as client:
        assert places.search_naver(client, "id", "secret", "카페", AREA) == []


def test_naver_auth_error_is_readable():
    with mock_client(lambda r: httpx.Response(401)) as client:
        with pytest.raises(places.PlaceSearchError, match="API 키"):
            places.search_naver(client, "bad", "bad", "카페", AREA)


def test_daily_limit_blocks_calls(monkeypatch):
    monkeypatch.setattr(usage, "DAILY_CALL_LIMIT", 2)
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={"items": []})

    with mock_client(handler) as client:
        places.search_naver(client, "id", "secret", "a", AREA)
        places.search_naver(client, "id", "secret", "b", AREA)
        with pytest.raises(places.PlaceSearchError, match="하루 호출 한도"):
            places.search_naver(client, "id", "secret", "c", AREA)
    assert len(calls) == 2


def test_limit_resets_on_a_new_day(monkeypatch):
    monkeypatch.setattr(usage, "DAILY_CALL_LIMIT", 1)
    usage.USAGE_FILE.write_text('{"date": "2000-01-01", "count": 1}')
    usage.reserve_call()
    with pytest.raises(usage.UsageLimitError):
        usage.reserve_call()


def test_broken_usage_file_blocks_calls():
    usage.USAGE_FILE.write_text("broken")
    with pytest.raises(usage.UsageLimitError, match="확인할 수 없어"):
        usage.reserve_call()


def test_billing_warning_appears_near_the_limit(monkeypatch):
    client = TestClient(app)
    monkeypatch.setattr(usage, "WARNING_AT", 2)
    usage.reserve_call()
    assert "과금 주의" not in client.get("/").text
    usage.reserve_call()
    assert "과금 주의" in client.get("/").text
    usage.USAGE_FILE.write_text("broken")
    assert "과금 주의" in client.get("/").text


def test_one_area_is_split_by_query():
    client = TestClient(app)
    assert client.get("/").status_code == 200
    for category, queries in CATEGORIES.items():
        text = client.get("/", params={"area": "판교", "category": category}).text
        assert "샘플 모드" in text
        for query in queries:
            assert f"<h2>{query}</h2>" in text


def test_all_areas_are_listed():
    text = TestClient(app).get("/", params={"area": "전체", "category": "카페"}).text
    for name in AREAS:
        assert f"<h2>{name}</h2>" in text


def test_unknown_choice_is_rejected():
    text = TestClient(app).get("/", params={"area": "홍대", "category": "카페"}).text
    assert "목록에서 선택" in text
