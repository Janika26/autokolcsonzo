
import os
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv(
    Path(__file__).resolve().parent / ".env"
)


def get_supabase() -> Client:
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")

    if not url or not key:
        raise RuntimeError(
            "Hiányzik a SUPABASE_URL vagy SUPABASE_KEY!"
        )

    return create_client(url, key)
