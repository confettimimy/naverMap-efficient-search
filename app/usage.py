"""예상치 못한 요금을 막기 위해 하루 API 호출 횟수를 제한한다."""
import json
import threading
from datetime import date
from pathlib import Path
from typing import Optional

DAILY_CALL_LIMIT = 300  # 전체 지역 보기는 14회, 지역 하나는 최대 5회 호출한다.
WARNING_AT = 240  # 이 횟수부터 화면에 빨간 경고를 띄운다.
USAGE_FILE = Path(__file__).parent.parent / ".usage.json"

_lock = threading.Lock()


class UsageLimitError(Exception):
    """호출을 더 허용할 수 없는 상태."""


def _read_count() -> int:
    if not USAGE_FILE.exists():
        return 0
    saved = json.loads(USAGE_FILE.read_text(encoding="utf-8"))
    return int(saved["count"]) if saved["date"] == date.today().isoformat() else 0


def usage_warning() -> Optional[str]:
    """한도에 가까워지면 화면에 보여줄 경고를 돌려준다."""
    with _lock:
        try:
            count = _read_count()
        except (OSError, ValueError, KeyError, TypeError):
            return "과금 주의: 네이버 API 호출 횟수를 확인할 수 없습니다."
    if count < WARNING_AT:
        return None
    return (f"과금 주의: 오늘 네이버 API를 {count}회 호출했습니다. "
            f"{DAILY_CALL_LIMIT}회가 되면 자동으로 멈춥니다.")


def reserve_call() -> None:
    """호출 직전에 횟수를 1 늘린다. 한도를 넘거나 기록할 수 없으면 막는다."""
    with _lock:
        try:
            count = _read_count()
            if count >= DAILY_CALL_LIMIT:
                raise UsageLimitError(
                    f"요금 방지를 위해 정한 하루 호출 한도({DAILY_CALL_LIMIT}회)에 "
                    "도달했습니다. 내일 다시 시도해 주세요.")
            USAGE_FILE.write_text(
                json.dumps({"date": date.today().isoformat(), "count": count + 1}),
                encoding="utf-8")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise UsageLimitError(
                "호출 횟수를 확인할 수 없어 검색을 막았습니다. "
                ".usage.json 파일을 확인해 주세요.") from exc
