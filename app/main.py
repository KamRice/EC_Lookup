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
    expired = [tok for tok, meta in _DOWNLOAD_TOKENS.items()
               if meta["expires_at"] <= now]
    for tok in expired:
        _DOWNLOAD_TOKENS.pop(tok, None)


def _safe_filename(name: str | None, extensionType: str) -> str:

    cleaned = re.sub(r'[^A-Za-z0-9._ -]', "_", (name or "elevation_certificate.pdf").strip())

    # identifies the native file extension type of file an appends correct extension.
    # prevents issue with downloaded file not knowing what to open as on end user pc. Supports pdf, png, jpg, jpeg, docx
    match extensionType:
        case "application/pdf":
            if cleaned[len(cleaned) - 4: len(cleaned)].lower() == ".pdf":
                return cleaned or "elevation_certificate.pdf"
            else:
                return f"{cleaned}.pdf" or "elevation_certificate.pdf"
        case "image/x-png":  # might need additional case for "image/png" "image/x-png" is outdated, but currently is in returns from Accela API.
            if cleaned[len(cleaned) - 4: len(cleaned)].lower() == ".png":
                return cleaned or "elevation_certificate.png"
            else:
                return f"{cleaned}.png" or "elevation_certificate.png"
        case "image/jpeg":
            if cleaned[len(cleaned) - 4: len(cleaned)].lower() == ".jpg":
                return cleaned or "elevation_certificate.jpg"
            elif cleaned[len(cleaned) - 4: len(cleaned)].lower() == ".jpeg":  # not sure if .jpeg is needed here?
                return cleaned or "elevation_certificate.jpg"
            else:
                return f"{cleaned}.jpg" or "elevation_certificate.jpg"
        case "application/msword":
            if cleaned[len(cleaned) - 4: len(cleaned)].lower() == ".docx":
                return cleaned or "elevation_certificate.docx"
            else:
                return f"{cleaned}.docx" or "elevation_certificate.docx"
        case _:
            return cleaned


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse("app/static/index.html")


@app.get("/api/certificates")
def get_certificates(parcel: str = Query(..., min_length=1)) -> dict:
    _prune_expired_tokens()
    try:
        certs = find_elevation_certificates(parcel)
    except Exception as exc:
        raise HTTPException(
            status_code=502, detail=f"Accela lookup failed: {exc}") from exc

    now = time.time()
    safe_certs = []

    for item in certs:
        doc_id = item.get("documentId")
        if not doc_id:
            continue

        token = str(uuid.uuid4())
        filename = f"{_safe_filename(item.get("fileName"), item.get("fileType"))}"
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
            "fileType": item.get("fileType"),
            "downloadUrl": f"/api/download/{token}",
        })
    return {"parcel": parcel.strip(), "results": safe_certs}


@app.get("/api/download/{token}")
def download_document(token: str) -> Response:
    _prune_expired_tokens()
    meta = _DOWNLOAD_TOKENS.get(token)
    if not meta:
        raise HTTPException(
            status_code=404, detail="Download link is invalid or expired.")

    try:
        doc: DownloadedDocument = get_document_download(meta["document_id"])
    except Exception as exc:
        raise HTTPException(
            status_code=502, detail=f"Document download failed: {exc}") from exc

    headers = {
        "Content-Disposition": f'attachment; filename="{meta["file_name"]}"'
    }

    print(doc.content_type)
    return Response(content=doc.content, media_type=doc.content_type, headers=headers)
