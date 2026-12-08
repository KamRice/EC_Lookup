from app.config import settings
from typing import Callable, Optional
import datetime  # using for testing can be removed along with _ts function
import json  # using for console debugging, file not dependent on this library can be removed after testing.
from app.services.accela_client import get_parcel_records, get_record_documents, post_search_parcel_records

# Debgguin function Timestamp


def _ts(stampTitle: str):
    timestampOn = False
    if timestampOn:
        print(f"{stampTitle} @ {datetime.datetime.now().isoformat(timespec="seconds")}")


def normalize_parcel(parcel_number: str) -> str:
    return parcel_number.strip()


def is_final_ec(doc: dict) -> bool:
    category = ((doc.get("category") or {}).get("value") or "").strip().lower()

    if category != settings.ec_category:
        return False
    return True


def find_elevation_certificates(parcel_number: str, on_progress: Optional[Callable[[str], None]] = None) -> list:
    parcel = normalize_parcel(parcel_number)
    _ts(f"find_elevation_certificate() with parcel: {parcel}")
    records = post_search_parcel_records(parcel, settings.record_types)

    foundDocuments = []
    for rec in records:
        for doc in get_record_documents(rec["id"],  on_progress=on_progress):
            if is_final_ec(doc):
                foundDocuments.append({
                    "recordId": rec["id"],
                    "permit": rec.get("customId"),
                    "documentId": doc.get("id"),
                    "fileName": doc.get("fileName"),
                    "uploaded": doc.get("uploadedDate"),
                    "downloadLink": f"/documents/{str(doc.get('id'))}/download",
                    "fileType": doc.get("type")
                })

    # sort by upload date.
    documents_sorted_by_upload_date = sorted(foundDocuments, key=lambda x: x["uploaded"])

    return documents_sorted_by_upload_date[::-1]
