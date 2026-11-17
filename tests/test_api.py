
from fastapi.testclient import TestClient

from backend.main import (
    app,
    bejelentkezett_felhasznalo,
)


client = TestClient(app)


# ===================================
# 1. KEZDŐOLDAL TESZT
# ===================================

def test_home():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


# ===================================
# 2. HEALTH TESZT
# ===================================

def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


# ===================================
# 3. JOGOSULATLAN AUTÓHOZZÁADÁS
# ===================================

def test_auto_hozzaadas_bejelentkezes_nelkul():
    response = client.post(
        "/autok",
        json={
            "rendszam": "TESZT-999",
            "tipus": "Ford Focus",
            "berleti_dij": 10000,
            "auto_tipus": "szemelyauto",
        },
    )

    assert response.status_code in (401, 403)


# ===================================
# 4. HIBÁS BÉRLETI DÍJ TESZT
# ===================================

def test_auto_hibas_berleti_dij():

    # Tesztfelhasználó szimulálása
    def mock_felhasznalo():
        return "teszt-token"

    app.dependency_overrides[
        bejelentkezett_felhasznalo
    ] = mock_felhasznalo

    try:
        response = client.post(
            "/autok",
            json={
                "rendszam": "TESZT-998",
                "tipus": "Ford Focus",
                "berleti_dij": -500,
                "auto_tipus": "szemelyauto",
            },
        )

        assert response.status_code == 422

    finally:
        # Teszt után visszaállítjuk
        # az eredeti jogosultságellenőrzést.
        app.dependency_overrides.clear()
