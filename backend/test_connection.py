
import os
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

# .env betöltése
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path, override=True)

print("ENV fájl létezik:", env_path.is_file())

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

print("Supabase URL megadva:", bool(url))
print("Supabase KEY megadva:", bool(key))

if not url or not key:
    print("HIBA: Hiányzik a SUPABASE_URL vagy SUPABASE_KEY!")
    raise SystemExit(1)

try:
    print("\nKapcsolódás a Supabase API-hoz...")

    supabase = create_client(url, key)

    response = (
        supabase.table("autok")
        .select("id", count="exact")
        .limit(1)
        .execute()
    )

    print("\nSIKERES KAPCSOLAT!")
    print("Adatbázis: Supabase PostgreSQL")
    print("Autók száma:", response.count)

except Exception as e:
    print("\nHIBA TÍPUSA:", type(e).__name__)
    print("Hiba részletei:")
    print(str(e))
