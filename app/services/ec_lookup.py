from app.config import settings
from app.services.accela_client import get_parcel_records, get_record_documents


def normalize_parcel(parcel_number: str) -> str:
    # Placeholder: adjust once you know how GIS formats parcel IDs
    return parcel_number.strip()


def is_final_ec(doc: dict) -> bool:
    category = ((doc.get("category") or {}).get("value") or "").strip().lower()

    if category != settings.ec_category:
        return False
    return True

def order_documents_by_date(listOfDocuments: list) -> list:
    
    n = len(listOfDocuments)

    for i in range(n - 1):
        print(f"|---- {i} ----|")
        print(listOfDocuments)
        print(f"compare |{listOfDocuments[i]["uploaded"]} : {listOfDocuments[i + 1]["uploaded"]}")
        if (listOfDocuments[i]["uploaded"] > listOfDocuments[i + 1]["uploaded"]):
            #swap
            print(f"Swapping {listOfDocuments[i]["uploaded"]} ahead of {listOfDocuments[i + 1]["uploaded"]}")
            temp = listOfDocuments[i]["uploaded"]
            listOfDocuments[i] = listOfDocuments[i + 1]
            listOfDocuments[i + 1] = temp
        
    #print(f"{listOfDocuments[0]["uploaded"]} < {listOfDocuments[1]["uploaded"]} : {listOfDocuments[0]["uploaded"] < listOfDocuments[1]["uploaded"]}")


def find_elevation_certificates(parcel_number: str) -> list:
    parcel = normalize_parcel(parcel_number)
    records = get_parcel_records(parcel, settings.record_types)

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
                    "downloadLink": f"/documents/{str(doc.get('id'))}/download"
                })
    order_documents_by_date(foundDocuments)


    return foundDocuments
