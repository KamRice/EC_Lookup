import re
import time
import uuid
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from app.services.accela_client import DownloadedDocument, get_document_download
from app.services.ec_lookup import find_elevation_certificates

app = FastAPI(title="Elevation Certificate Lookup")
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Maps opaque download token -> {"document_id": str, "file_name": str, "expires_at": float}
_DOWNLOAD_TOKENS: dict[str, dict] = {}
_TOKEN_TTL_SECONDS = 900  # 15 minutes


def _prune_expired_tokens() -> None:
    now = time.time()
    expired = [tok for tok, meta in _DOWNLOAD_TOKENS.items() if meta["expires_at"] <= now]
    for tok in expired:
        _DOWNLOAD_TOKENS.pop(tok, None)


def _safe_filename(name: str | None) -> str:
    cleaned = re.sub(r'[^A-Za-z0-9._ -]', "_", (name or "elevation_certificate.pdf").strip())
    return cleaned or "elevation_certificate.pdf"


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse("app/static/index.html")


@app.get("/api/certificates")
def get_certificates(parcel: str = Query(..., min_length=1)) -> dict:
    _prune_expired_tokens()
    try:
        certs = find_elevation_certificates(parcel)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Accela lookup failed: {exc}") from exc

    now = time.time()
    safe_certs = []
    for item in certs:
        doc_id = item.get("documentId")
        if not doc_id:
            continue

        token = str(uuid.uuid4())
        filename = f"{_safe_filename(item.get("fileName"))}.pdf"
        _DOWNLOAD_TOKENS[token] = {
            "document_id": str(doc_id),
            "file_name": filename,
            "expires_at": now + _TOKEN_TTL_SECONDS,
        }

        safe_certs.append({
            "recordId": item.get("recordId"),
            "permit": item.get("permit"),
            "fileName": filename,
            "uploaded": item.get("uploaded"),
            "downloadUrl": f"/api/download/{token}",
        })

    return {"parcel": parcel.strip(), "results": safe_certs}


@app.get("/api/download/{token}")
def download_document(token: str) -> Response:
    _prune_expired_tokens()
    meta = _DOWNLOAD_TOKENS.get(token)
    if not meta:
        raise HTTPException(status_code=404, detail="Download link is invalid or expired.")

    try:
        doc: DownloadedDocument = get_document_download(meta["document_id"])
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Document download failed: {exc}") from exc

    headers = {
        "Content-Disposition": f'attachment; filename="{meta["file_name"]}"'
    }
    return Response(content=doc.content, media_type=doc.content_type, headers=headers)