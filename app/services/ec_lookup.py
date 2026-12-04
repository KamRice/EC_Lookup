from app.config import settings
from app.services.accela_client import get_parcel_records, get_record_documents, post_search_parcel_records


def normalize_parcel(parcel_number: str) -> str:
    # Placeholder: adjust once you know how GIS formats parcel IDs
    return parcel_number.strip()


def is_final_ec(doc: dict) -> bool:
    category = ((doc.get("category") or {}).get("value") or "").strip().lower()

    if category != settings.ec_category:
        return False
    return True


def find_elevation_certificates(parcel_number: str) -> list:
    parcel = normalize_parcel(parcel_number)
    records = get_parcel_records(parcel, settings.record_types)

    print(post_search_parcel_records("5131017090000-0059599446", settings.record_types))

    foundDocuments = []
    for rec in records:
        for doc in get_record_documents(rec["id"]):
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
