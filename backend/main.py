
import logging
import os

from datetime import date
from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from postgrest.exceptions import APIError
from supabase import create_client
from supabase_auth.errors import AuthApiError

from backend.database import get_supabase


# =====================================
# BEÁLLÍTÁSOK
# =====================================

load_dotenv(Path(__file__).resolve().parent / ".env")

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Autókölcsönző API",
    description="Autókölcsönző rendszer Supabase adatbázissal",
    version="1.2.0",
)
# =====================================
# WEBES FELÜLET
# =====================================

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/static",
    StaticFiles(directory=str(FRONTEND_DIR)),
    name="static"
)

@app.get("/app", include_in_schema=False)
def webalkalmazas():
    return FileResponse(FRONTEND_DIR / "index.html")

bearer_scheme = HTTPBearer()


# =====================================
# ADATMODELLEK
# =====================================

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


class UjBerles(BaseModel):
    auto_id: int = Field(gt=0)
    berlo_nev: str = Field(min_length=2, max_length=150)
    kezdet_datum: date
    veg_datum: date
    email: EmailStr


# =====================================
# SUPABASE KAPCSOLAT
# =====================================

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

        return {
            "token": token,
            "user_id": str(result.user.id),
        }

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Érvénytelen vagy lejárt bejelentkezés."
        )


def felhasznaloi_kliens(felhasznalo: dict):
    client = auth_client()
    client.postgrest.auth(felhasznalo["token"])
    return client


# =====================================
# ALAP VÉGPONTOK
# =====================================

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

    except Exception:
        logger.exception("Supabase adatbázishiba")
        raise HTTPException(
            status_code=503,
            detail="Nem sikerült csatlakozni az adatbázishoz."
        )


# =====================================
# REGISZTRÁCIÓ
# =====================================

@app.post("/regisztracio")
def regisztracio(adatok: Regisztracio):
    try:
        client = auth_client()

        result = client.auth.sign_up({
            "email": str(adatok.email),
            "password": adatok.jelszo,
        })

        return {
            "status": "success",
            "message": "Regisztráció feldolgozva. Ellenőrizd az e-mailjeidet!",
            "email_confirmation_required": result.session is None,
        }

    except AuthApiError as e:
        logger.warning("Supabase regisztrációs hiba: %s", e)
        raise HTTPException(
            status_code=400,
            detail="A regisztráció nem sikerült. Ellenőrizd az adatokat."
    )


# =====================================
# BEJELENTKEZÉS
# =====================================

@app.post("/bejelentkezes")
def bejelentkezes(adatok: Bejelentkezes):
    try:
        client = auth_client()

        result = client.auth.sign_in_with_password({
            "email": str(adatok.email),
            "password": adatok.jelszo,
        })

        if not result.session:
            raise HTTPException(
                status_code=401,
                detail="Nem sikerült létrehozni a munkamenetet."
            )

        return {
            "status": "success",
            "access_token": result.session.access_token,
            "token_type": "bearer",
        }

    except AuthApiError:
        raise HTTPException(
            status_code=401,
            detail="Hibás bejelentkezési adatok vagy meg nem erősített e-mail."
        )


# =====================================
# AUTÓK LISTÁZÁSA
# =====================================

@app.get("/autok")
def autok_listazasa():
    try:
        client = get_supabase()

        result = (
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
            "darab": len(result.data),
            "autok": result.data,
        }

    except Exception:
        logger.exception("Autók lekérdezése sikertelen")
        raise HTTPException(
            status_code=503,
            detail="Nem sikerült lekérni az autókat."
        )


# =====================================
# AUTÓ HOZZÁADÁSA
# =====================================

@app.post("/autok", status_code=201)
def auto_hozzaadasa(
    adatok: UjAuto,
    felhasznalo: dict = Depends(bejelentkezett_felhasznalo),
):
    try:
        client = felhasznaloi_kliens(felhasznalo)

        result = (
            client.table("autok")
            .insert(adatok.model_dump())
            .execute()
        )

        return {
            "status": "success",
            "message": "Az autó sikeresen rögzítve!",
            "auto": result.data,
        }

    except Exception:
        logger.exception("Autó hozzáadása sikertelen")
        raise HTTPException(
            status_code=503,
            detail="Nem sikerült rögzíteni az autót."
        )


# =====================================
# ÚJ BÉRLÉS
# =====================================

@app.post("/berlesek", status_code=201)
def berles_letrehozasa(
    adatok: UjBerles,
    felhasznalo: dict = Depends(bejelentkezett_felhasznalo),
):
    if adatok.kezdet_datum < date.today():
        raise HTTPException(
            status_code=400,
            detail="A bérlés nem kezdődhet a múltban."
        )

    if adatok.veg_datum < adatok.kezdet_datum:
        raise HTTPException(
            status_code=400,
            detail="A végdátum nem lehet korábbi a kezdődátumnál."
        )

    napok = (
        adatok.veg_datum - adatok.kezdet_datum
    ).days + 1

    if napok > 14:
        raise HTTPException(
            status_code=400,
            detail="Legfeljebb 14 napra lehet autót bérelni."
        )

    try:
        client = felhasznaloi_kliens(felhasznalo)

        auto = (
            client.table("autok")
            .select("id")
            .eq("id", adatok.auto_id)
            .limit(1)
            .execute()
        )

        if not auto.data:
            raise HTTPException(
                status_code=404,
                detail="A kiválasztott autó nem található."
            )

        uj_berles = adatok.model_dump(mode="json")
        uj_berles["user_id"] = felhasznalo["user_id"]

        result = (
            client.table("berlesek")
            .insert(uj_berles)
            .execute()
        )

        return {
            "status": "success",
            "message": "A foglalás sikeresen létrejött!",
            "berles": result.data,
        }

    except HTTPException:
        raise

    
    except APIError as e:
            logger.exception("Supabase foglalási hiba")

            print("SUPABASE HIBA KÓD:", e.code)
            print("SUPABASE HIBA ÜZENET:", e.message)
            print("SUPABASE HIBA RÉSZLETEK:", e.details)

            if str(e.code) == "23P01":
                raise HTTPException(
                    status_code=409,
                    detail="Az autó a megadott időszakban már foglalt."
                )

            raise HTTPException(
                status_code=503,
                detail="Nem sikerült létrehozni a foglalást."
            )

    except Exception:
        logger.exception("Váratlan foglalási hiba")
        raise HTTPException(
            status_code=503,
            detail="Nem sikerült létrehozni a foglalást."
        )


# =====================================
# SAJÁT BÉRLÉSEK LISTÁZÁSA
# =====================================

@app.get("/berlesek")
def berlesek_listazasa(
    felhasznalo: dict = Depends(bejelentkezett_felhasznalo),
):
    try:
        client = felhasznaloi_kliens(felhasznalo)

        result = (
            client.table("berlesek")
            .select(
                "id,auto_id,berlo_nev,kezdet_datum,"
                "veg_datum,email,letrehozva"
            )
            .eq("user_id", felhasznalo["user_id"])
            .order("kezdet_datum")
            .execute()
        )

        return {
            "status": "success",
            "darab": len(result.data),
            "berlesek": result.data,
        }

    except Exception:
        logger.exception("Bérlések lekérdezése sikertelen")
        raise HTTPException(
            status_code=503,
            detail="Nem sikerült lekérni a bérléseket."
        )


# =====================================
# SAJÁT BÉRLÉS LEMONDÁSA
# =====================================

@app.delete("/berlesek/{berles_id}")
def berles_torlese(
    berles_id: int,
    felhasznalo: dict = Depends(bejelentkezett_felhasznalo),
):
    try:
        client = felhasznaloi_kliens(felhasznalo)

        result = (
            client.table("berlesek")
            .delete()
            .eq("id", berles_id)
            .eq("user_id", felhasznalo["user_id"])
            .execute()
        )

        if not result.data:
            raise HTTPException(
                status_code=404,
                detail="A bérlés nem található, vagy nincs jogosultságod törölni."
            )

        return {
            "status": "success",
            "message": "A foglalás sikeresen lemondva.",
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Bérlés törlése sikertelen")
        raise HTTPException(
            status_code=503,
            detail="Nem sikerült lemondani a foglalást."
        )
