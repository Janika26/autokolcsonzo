
import logging
import os

from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from supabase import create_client
from supabase_auth.errors import AuthApiError

from backend.database import get_supabase


# ==============================
# BEÁLLÍTÁSOK
# ==============================

load_dotenv(Path(__file__).resolve().parent / ".env")

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Autókölcsönző API",
    description="Felhőalapú autókölcsönző rendszer",
    version="1.1.0",
)

bearer_scheme = HTTPBearer()


# ==============================
# ADATMODELLEK
# ==============================

class Regisztracio(BaseModel):
    email: EmailStr
    jelszo: str = Field(min_length=8)


class Bejelentkezes(BaseModel):
    email: EmailStr
    jelszo: str


class UjAuto(BaseModel):
    rendszam: str = Field(min_length=3, max_length=20)
    tipus: str = Field(min_length=1, max_length=150)
    berleti_dij: int = Field(ge=1000, le=100000)
    auto_tipus: str
    extra_adat: str | None = None
    megjegyzes: str | None = None


# ==============================
# SUPABASE AUTH
# ==============================

def auth_client():
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")

    if not url or not key:
        raise RuntimeError(
            "Hiányzik a SUPABASE_URL vagy SUPABASE_KEY!"
        )

    return create_client(url, key)


def bejelentkezett_felhasznalo(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
):
    token = credentials.credentials

    try:
        client = auth_client()
        result = client.auth.get_user(token)

        if not result.user:
            raise ValueError("Érvénytelen token")

        return token

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Érvénytelen vagy lejárt bejelentkezés."
        )


# ==============================
# ALAP VÉGPONTOK
# ==============================

@app.get("/")
def home():
    return {
        "status": "ok",
        "message": "Az Autókölcsönző API működik!"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/database-test")
def database_test():
    try:
        client = get_supabase()

        response = (
            client.table("autok")
            .select("id", count="exact")
            .limit(1)
            .execute()
        )

        return {
            "status": "connected",
            "database": "Supabase PostgreSQL",
            "autok_szama": response.count
        }

    except Exception as e:
        logger.exception("Supabase adatbázishiba")

        raise HTTPException(
            status_code=503,
            detail={
                "status": "error",
                "error_type": type(e).__name__
            }
        )


# ==============================
# REGISZTRÁCIÓ
# ==============================

@app.post("/regisztracio")
def regisztracio(adatok: Regisztracio):
    try:
        client = auth_client()

        result = client.auth.sign_up({
            "email": str(adatok.email),
            "password": adatok.jelszo
        })

        return {
            "status": "success",
            "message": "Regisztráció feldolgozva. Ellenőrizd az e-mailjeidet!",
            "email_confirmation_required": result.session is None
        }

    except AuthApiError:
        raise HTTPException(
            status_code=400,
            detail="A regisztráció nem sikerült."
        )


# ==============================
# BEJELENTKEZÉS
# ==============================

@app.post("/bejelentkezes")
def bejelentkezes(adatok: Bejelentkezes):
    try:
        client = auth_client()

        result = client.auth.sign_in_with_password({
            "email": str(adatok.email),
            "password": adatok.jelszo
        })

        if not result.session:
            raise HTTPException(
                status_code=401,
                detail="Nem sikerült létrehozni a munkamenetet."
            )

        return {
            "status": "success",
            "access_token": result.session.access_token,
            "token_type": "bearer"
        }

    except AuthApiError:
        raise HTTPException(
            status_code=401,
            detail="Hibás bejelentkezési adatok vagy meg nem erősített e-mail."
        )


# ==============================
# AUTÓK LISTÁZÁSA
# ==============================

@app.get("/autok")
def autok_listazasa():
    try:
        client = get_supabase()

        response = (
            client.table("autok")
            .select(
                "id,rendszam,tipus,berleti_dij,"
                "auto_tipus,extra_adat,megjegyzes,letrehozva"
            )
            .order("id")
            .execute()
        )

        return {
            "status": "success",
            "darab": len(response.data),
            "autok": response.data
        }

    except Exception:
        logger.exception("Nem sikerült lekérni az autókat")

        raise HTTPException(
            status_code=503,
            detail="Nem sikerült lekérni az autókat."
        )


# ==============================
# AUTÓ HOZZÁADÁSA
# ==============================

@app.post("/autok", status_code=201)
def auto_hozzaadasa(
    adatok: UjAuto,
    token: str = Depends(bejelentkezett_felhasznalo),
):
    try:
        client = auth_client()

        # A művelet a bejelentkezett felhasználó
        # Supabase jogosultságaival történik.
        client.postgrest.auth(token)

        result = (
            client.table("autok")
            .insert(adatok.model_dump())
            .execute()
        )

        return {
            "status": "success",
            "message": "Az autó sikeresen rögzítve!",
            "auto": result.data
        }

    except Exception:
        logger.exception("Autó hozzáadása sikertelen")

        raise HTTPException(
            status_code=503,
            detail="Nem sikerült rögzíteni az autót."
        )
