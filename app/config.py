import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required setting: {name}")
    return value


@dataclass(frozen=True)
class Settings:
    client_id: str
    client_secret: str
    username: str
    password: str
    agency: str
    environment: str
    scope: str
    auth_url: str = "https://auth.accela.com/oauth2/token"
    api_base: str = "https://apis.accela.com/v4"

    # Document Category name to identify actual EC Document (compared lowercase)
    ec_category: str = "final elevation certificate"
    # Filter by doc group to ensure we only look at BLD_DOC document group.
    ec_group: str = "BLD"

    # Record types that can carry certificates
    # HAVE TO EXPAND THIS FILTER TO INCLUDE ALL APPROPRIATE APP TYPES, Currently only has Acc. Str. and Residential for testing.
    record_types: tuple = (
        "Building/Accessory Structure/NA/NA",
        "Building/Residential/NA/NA",
        "Building/Commercial/NA/NA"
    )


settings = Settings(
    client_id=_require("ACCELA_CLIENT_ID"),
    client_secret=_require("ACCELA_CLIENT_SECRET"),
    username=_require("ACCELA_USERNAME"),
    password=_require("ACCELA_PASSWORD"),
    agency=_require("ACCELA_AGENCY"),
    environment=_require("ACCELA_ENVIRONMENT"),
    scope=os.getenv("ACCELA_SCOPE", "records documents parcels addresses"),
)