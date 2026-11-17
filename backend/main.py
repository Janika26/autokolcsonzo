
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
# BEĂLLĂŤTĂSOK
# ==============================

load_dotenv(Path(__file__).resolve().parent / ".env")

logger = logging.getLogger(__name__)

app = FastAPI(
    title="AutĂłkĂ¶lcsĂ¶nzĹ‘ API",
    description="FelhĹ‘alapĂş autĂłkĂ¶lcsĂ¶nzĹ‘ rendszer",
    version="1.1.1",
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
            "HiĂˇnyzik a SUPABASE_URL vagy SUPABASE_KEY!"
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
            raise ValueError("Ă‰rvĂ©nytelen token")

        return token

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Ă‰rvĂ©nytelen vagy lejĂˇrt bejelentkezĂ©s."
        )


# ==============================
# ALAP VĂ‰GPONTOK
# ==============================

@app.get("/")
def home():
    return {
        "status": "ok",
        "message": "Az AutĂłkĂ¶lcsĂ¶nzĹ‘ API mĹ±kĂ¶dik!"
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
        logger.exception("Supabase adatbĂˇzishiba")

        raise HTTPException(
            status_code=503,
            detail={
                "status": "error",
                "error_type": type(e).__name__
            }
        )


# ==============================
# REGISZTRĂCIĂ“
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
            "message": "RegisztrĂˇciĂł feldolgozva. EllenĹ‘rizd az e-mailjeidet!",
            "email_confirmation_required": result.session is None
        }

    except AuthApiError:
        raise HTTPException(
            status_code=400,
            detail="A regisztrĂˇciĂł nem sikerĂĽlt."
        )


# ==============================
# BEJELENTKEZĂ‰S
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
                detail="Nem sikerĂĽlt lĂ©trehozni a munkamenetet."
            )

        return {
            "status": "success",
            "access_token": result.session.access_token,
            "token_type": "bearer"
        }

    except AuthApiError:
        raise HTTPException(
            status_code=401,
            detail="HibĂˇs bejelentkezĂ©si adatok vagy meg nem erĹ‘sĂ­tett e-mail."
        )


# ==============================
# AUTĂ“K LISTĂZĂSA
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
        logger.exception("Nem sikerĂĽlt lekĂ©rni az autĂłkat")

        raise HTTPException(
            status_code=503,
            detail="Nem sikerĂĽlt lekĂ©rni az autĂłkat."
        )


# ==============================
# AUTĂ“ HOZZĂADĂSA
# ==============================

@app.post("/autok", status_code=201)
def auto_hozzaadasa(
    adatok: UjAuto,
    token: str = Depends(bejelentkezett_felhasznalo),
):
    try:
        client = auth_client()

        # A mĹ±velet a bejelentkezett felhasznĂˇlĂł
        # Supabase jogosultsĂˇgaival tĂ¶rtĂ©nik.
        client.postgrest.auth(token)

        result = (
            client.table("autok")
            .insert(adatok.model_dump())
            .execute()
        )

        return {
            "status": "success",
            "message": "Az autĂł sikeresen rĂ¶gzĂ­tve!",
            "auto": result.data
        }

    except Exception:
        logger.exception("AutĂł hozzĂˇadĂˇsa sikertelen")

        raise HTTPException(
            status_code=503,
            detail="Nem sikerĂĽlt rĂ¶gzĂ­teni az autĂłt."
        )

