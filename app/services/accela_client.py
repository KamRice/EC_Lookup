from urllib.parse import quote
from typing import Callable, Optional
from dataclasses import dataclass

import httpx
import datetime  # using for testing can be removed along with _ts function

from app.config import settings
from app.services.accela_auth import get_token


@dataclass(frozen=True)
class DownloadedDocument:
    content: bytes
    content_type: str


records_examined_num = 0


def _ts(stampTitle: str):  # Debgguin function Timestamp, toggle timeStampOn for global off/on
    timestampOn = False
    if timestampOn:
        print(f"{stampTitle} @ {datetime.datetime.now().isoformat(timespec="seconds")}")


def _headers(force_refresh: bool = False) -> dict:
    return {
        "Authorization": get_token(force_refresh=force_refresh),
        "x-accela-appid": settings.client_id,
    }


def _request(path: str, params: dict | None = None) -> httpx.Response:
    url = f"{settings.api_base}{path}"
    with httpx.Client(timeout=30) as client:
        resp = client.get(url, headers=_headers(), params=params)
        if resp.status_code == 401:  # token rejected: refresh once and retry
            resp = client.get(url, headers=_headers(
                force_refresh=True), params=params)
    if resp.status_code != 200:
        raise RuntimeError(
            f"GET {path} failed ({resp.status_code}): {resp.text}")
    return resp


def _get(path: str, params: dict | None = None) -> dict:
    _ts(f"_get()")
    return _request(path, params).json()


def _get_all(path: str, params: dict | None = None, page_size: int = 100) -> list:
    params = dict(params or {})
    results, offset = [], 0
    _ts(f"_get_all() with path: {path}")
    while True:
        params.update({"limit": page_size, "offset": offset})
        page = _get(path, params).get("result", [])
        results.extend(page)
        if len(page) < page_size:
            return results
        offset += page_size


def _post(path: str, payload: dict, params: dict | None = None) -> dict:
    url = f"{settings.api_base}{path}"
    # _ts(f"_post() with parcel: {payload["parcels"][0]["parcelNumber"]}")
    with httpx.Client(timeout=30) as client:
        resp = client.post(url, headers=_headers(), params=params, json=payload)
        if resp.status_code == 401:
            resp = client.post(
                url,
                headers=_headers(force_refresh=True),
                params=params,
                json=payload,
            )
    if resp.status_code != 200:
        raise RuntimeError(f"POST {path} failed ({resp.status_code}): {resp.text}")
    return resp.json()


def _post_all(path: str, payload: dict, params: dict | None = None, page_size: int = 100) -> list:
    params = dict(params or {})
    results, offset = [], 0
    # _ts(f"_post_all() with parcel: {payload["parcels"][0]["parcelNumber"]}")
    while True:
        params.update({"limit": page_size, "offset": offset})
        page = _post(path, payload, params=params).get("result", [])
        first_id = page[0].get("customId") or page[0].get("id") if page else None
        results.extend(page)
        if len(page) < page_size:
            return results
        offset += page_size


def get_parcel_records(parcel_number: str, types: tuple) -> list:

    _ts(f"get_parcel_records() with parcel: {parcel_number}")

    params = {
        "types": ",".join(types),
        "fields": "openedDate,customId,updateDate,name,id,type",
    }

    path = f"/parcels/{quote(parcel_number, safe='')}/records"
    return _get_all(path, params)


def get_record_documents(record_id: str, on_progress: Optional[Callable[[str], None]] = None) -> list:
    _ts(f"get_record() with record ID: {record_id}")
    if on_progress:
        on_progress(record_id)
    return _get_all(f"/records/{quote(record_id, safe='')}/documents")


def get_document_download(document_id) -> DownloadedDocument:
    resp = _request(f"/documents/{quote(str(document_id), safe='')}/download")
    return DownloadedDocument(
        content=resp.content,
        content_type=resp.headers.get(
            "content-type", "application/octet-stream"),
    )


def post_search_parcel_records(parcel_number: str, types: tuple, page_size: int = 100, ) -> list:
    params = {
        "types": ",".join(types),
        "fields": "openedDate,customId,updateDate,name,id,type",
    }

    print(params)

    payload = {
        "module": "Building",
        "parcel": {
            "parcelNumber": parcel_number
        }
    }

    _ts(f"post_search_parcel_records() with parcel: {payload["parcel"]["parcelNumber"]}")

    return _post_all("/search/records", payload=payload, params=params, page_size=page_size)
