
"use strict";

// =====================================
// ALAPADATOK
// =====================================

let accessToken = null;
let currentEmail = "";
let selectedCarId = null;

const $ = id => document.getElementById(id);

// =====================================
// SEGÉDFÜGGVÉNYEK
// =====================================

function showScreen(id) {
    document.querySelectorAll(".screen").forEach(screen => {
        screen.classList.toggle("hidden", screen.id !== id);
    });

    window.scrollTo(0, 0);
}

function message(id, text, success = false) {
    const element = $(id);

    if (!element) {
        console.warn(`Hiányzó üzenetmező: ${id}`);
        return;
    }

    element.textContent = text;
    element.classList.toggle("success", success);
}

function textEl(tag, text) {
    const element = document.createElement(tag);
    element.textContent = String(text);
    return element;
}

function addInfo(card, label, value) {
    card.appendChild(
        textEl("p", `${label}: ${value ?? "-"}`)
    );
}

function loggedIn() {
    if (accessToken) {
        return true;
    }

    showScreen("loginScreen");
    message("loginMessage", "A folytatáshoz jelentkezz be.");

    return false;
}

// =====================================
// API KÉRÉSEK
// =====================================

async function request(url, options = {}) {
    const headers = {
        ...(options.headers || {})
    };

    if (accessToken) {
        headers.Authorization = `Bearer ${accessToken}`;
    }

    if (options.body !== undefined) {
        headers["Content-Type"] = "application/json";
    }

    let response;

    try {
        response = await fetch(url, {
            ...options,
            headers
        });
    } catch {
        throw new Error(
            "Nem sikerült kapcsolódni a szerverhez."
        );
    }

    const result = await response.json().catch(() => ({}));

    if (!response.ok) {
        if (response.status === 401 && accessToken) {
            accessToken = null;
            currentEmail = "";
            selectedCarId = null;
            showScreen("loginScreen");
        }

        throw new Error(
            typeof result.detail === "string"
                ? result.detail
                : `HTTP ${response.status}: A művelet nem sikerült.`
        );
    }

    return result;
}

async function withButton(button, work) {
    if (!button) {
        await work();
        return;
    }

    const originalText = button.textContent;

    button.disabled = true;
    button.textContent = "Feldolgozás...";

    try {
        await work();
    } finally {
        button.disabled = false;
        button.textContent = originalText;
    }
}

// =====================================
// RENDSZÁM FORMÁZÁSA
// ABC-123 VAGY ABCD-123
// =====================================

function formatRendszam(ertek) {
    const tiszta = ertek
        .toUpperCase()
        .replace(/[^A-Z0-9]/g, "");

    const betuk = (tiszta.match(/[A-Z]/g) || [])
        .slice(0, 4)
        .join("");

    const szamok = (tiszta.match(/[0-9]/g) || [])
        .slice(0, 3)
        .join("");

    if (betuk.length >= 3) {
        return betuk + "-" + szamok;
    }

    return betuk + szamok;
}

function ervenyesRendszam(rendszam) {
    return /^[A-Z]{3,4}-[0-9]{3}$/.test(rendszam);
}

// =====================================
// REGISZTRÁCIÓS OLDAL
// =====================================

$("showRegister").addEventListener("click", () => {
    message("registerMessage", "");
    showScreen("registerScreen");
});

$("backToLogin").addEventListener("click", () => {
    showScreen("loginScreen");
});

// =====================================
// REGISZTRÁCIÓ
// =====================================

$("registerForm").addEventListener("submit", async event => {
    event.preventDefault();

    const email = $("registerEmail").value.trim();
    const jelszo = $("registerPassword").value;
    const jelszo2 = $("registerPassword2").value;

    message("registerMessage", "");

    if (jelszo !== jelszo2) {
        message(
            "registerMessage",
            "A két jelszó nem egyezik!"
        );
        return;
    }

    if (jelszo.length < 8) {
        message(
            "registerMessage",
            "A jelszónak legalább 8 karakter hosszúnak kell lennie."
        );
        return;
    }

    await withButton(event.submitter, async () => {
        try {
            await request("/regisztracio", {
                method: "POST",
                body: JSON.stringify({
                    email,
                    jelszo
                })
            });

            $("registerForm").reset();

            $("loginEmail").value = email;
            $("loginPassword").value = "";

            showScreen("loginScreen");

            message(
                "loginMessage",
                "Sikeres regisztráció! Most már bejelentkezhetsz.",
                true
            );

        } catch (error) {
            message("registerMessage", error.message);
        }
    });
});

// =====================================
// BEJELENTKEZÉS
// =====================================

$("loginForm").addEventListener("submit", async event => {
    event.preventDefault();

    const email = $("loginEmail").value.trim();
    const jelszo = $("loginPassword").value;

    message("loginMessage", "");

    await withButton(event.submitter, async () => {
        try {
            const result = await request("/bejelentkezes", {
                method: "POST",
                body: JSON.stringify({
                    email,
                    jelszo
                })
            });

            if (!result.access_token) {
                throw new Error(
                    "A szerver nem adott vissza bejelentkezési tokent."
                );
            }

            accessToken = result.access_token;
            currentEmail = email;

            $("loginPassword").value = "";

            $("welcomeText").textContent =
                `Bejelentkezve: ${email}`;

            showScreen("menuScreen");

        } catch (error) {
            message("loginMessage", error.message);
        }
    });
});

// =====================================
// KIJELENTKEZÉS
// =====================================

$("logoutButton").addEventListener("click", () => {
    accessToken = null;
    currentEmail = "";
    selectedCarId = null;

    $("loginPassword").value = "";

    showScreen("loginScreen");
});

// =====================================
// FŐMENÜ
// =====================================

$("carsButton").addEventListener("click", loadCars);
$("rentalsButton").addEventListener("click", loadRentals);

$("addCarButton").addEventListener("click", () => {
    if (!loggedIn()) return;

    message("addCarMessage", "");
    showScreen("addCarScreen");
});

// =====================================
// VISSZA GOMBOK
// =====================================

$("backFromCars").addEventListener("click", () => {
    showScreen("menuScreen");
});

$("backFromRentals").addEventListener("click", () => {
    showScreen("menuScreen");
});

$("backFromAddCar").addEventListener("click", () => {
    showScreen("menuScreen");
});

$("backFromBooking").addEventListener("click", () => {
    showScreen("carsScreen");
});

// =====================================
// AUTÓK LISTÁZÁSA
// =====================================

async function loadCars() {
    if (!loggedIn()) return;

    showScreen("carsScreen");

    const list = $("carsList");

    list.replaceChildren(
        textEl("p", "Autók betöltése...")
    );

    try {
        const result = await request("/autok");

        list.replaceChildren();

        const cars = result.autok || [];

        if (cars.length === 0) {
            list.appendChild(
                textEl("p", "Még nincs autó az adatbázisban.")
            );
            return;
        }

        cars.forEach(car => {
            const card = document.createElement("article");
            card.className = "item-card";

            card.appendChild(textEl("h3", car.tipus));

            addInfo(card, "Rendszám", car.rendszam);
            addInfo(card, "Napi díj", `${car.berleti_dij} Ft`);
            addInfo(card, "Kategória", car.auto_tipus);
            addInfo(card, "Extrák", car.extra_adat);
            addInfo(card, "Megjegyzés", car.megjegyzes);

            const button = textEl("button", "Bérlés");

            button.addEventListener("click", () => {
                selectedCarId = car.id;

                $("bookingCarText").textContent =
                    `${car.tipus} – ${car.rendszam}`;

                $("bookingEmail").value = currentEmail;


                const now = new Date();

                const today = new Date(
                    now.getTime() - now.getTimezoneOffset() * 60000
                ).toISOString().slice(0, 10);

                // Mai nap beállítása alapértelmezettként
                $("bookingStart").value = today;
                $("bookingEnd").value = today;

                // Múltbeli dátumok tiltása
                $("bookingStart").min = today;
                $("bookingEnd").min = today;


                message("bookingMessage", "");
                showScreen("bookingScreen");
            });

            card.appendChild(button);
            list.appendChild(card);
        });

    } catch (error) {
        list.replaceChildren(
            textEl("p", error.message)
        );
    }
}

// =====================================
// AUTÓFOGLALÁS
// =====================================

$("bookingForm").addEventListener("submit", async event => {
    event.preventDefault();

    if (!loggedIn() || !selectedCarId) return;

    const data = {
        auto_id: selectedCarId,
        berlo_nev: $("bookingName").value.trim(),
        kezdet_datum: $("bookingStart").value,
        veg_datum: $("bookingEnd").value,
        email: $("bookingEmail").value.trim()
    };

    if (data.veg_datum < data.kezdet_datum) {
        message(
            "bookingMessage",
            "A végdátum nem lehet korábbi a kezdő dátumnál."
        );
        return;
    }

    await withButton(event.submitter, async () => {
        try {
            const result = await request("/berlesek", {
                method: "POST",
                body: JSON.stringify(data)
            });

            message(
                "bookingMessage",
                result.message || "A foglalás sikeres!",
                true
            );

            $("bookingForm").reset();

        } catch (error) {
            message("bookingMessage", error.message);
        }
    });
});

// =====================================
// SAJÁT BÉRLÉSEK
// =====================================

async function loadRentals() {
    if (!loggedIn()) return;

    showScreen("rentalsScreen");

    const list = $("rentalsList");

    list.replaceChildren(
        textEl("p", "Bérlések betöltése...")
    );

    try {
        const result = await request("/berlesek");

        list.replaceChildren();

        const rentals = result.berlesek || [];

        if (rentals.length === 0) {
            list.appendChild(
                textEl("p", "Még nincs foglalásod.")
            );
            return;
        }

        rentals.forEach(rental => {
            const card = document.createElement("article");
            card.className = "item-card";

            card.appendChild(
                textEl("h3", `Foglalás #${rental.id}`)
            );

            addInfo(card, "Autó azonosító", rental.auto_id);
            addInfo(card, "Bérlő", rental.berlo_nev);
            addInfo(card, "Kezdet", rental.kezdet_datum);
            addInfo(card, "Vég", rental.veg_datum);

            const button = textEl(
                "button",
                "Foglalás lemondása"
            );

            button.addEventListener("click", async () => {
                if (!confirm("Biztosan lemondod a foglalást?")) {
                    return;
                }

                button.disabled = true;

                try {
                    await request(
                        `/berlesek/${rental.id}`,
                        { method: "DELETE" }
                    );

                    await loadRentals();

                } catch (error) {
                    alert(error.message);
                    button.disabled = false;
                }
            });

            card.appendChild(button);
            list.appendChild(card);
        });

    } catch (error) {
        list.replaceChildren(
            textEl("p", error.message)
        );
    }
}

// =====================================
// RENDSZÁM AUTOMATIKUS FORMÁZÁSA
// =====================================

$("carPlate").addEventListener("input", event => {
    event.target.value =
        formatRendszam(event.target.value);
});

// =====================================
// AUTÓ HOZZÁADÁSA
// =====================================

$("addCarForm").addEventListener("submit", async event => {
    event.preventDefault();

    if (!loggedIn()) return;

    const data = {
        rendszam: $("carPlate").value.trim().toUpperCase(),
        tipus: $("carName").value.trim(),
        berleti_dij: Number($("carPrice").value),
        auto_tipus: $("carCategory").value,
        extra_adat: $("carExtras").value.trim() || null,
        megjegyzes: $("carNotes").value.trim() || null
    };

    message("addCarMessage", "");

    // Rendszám ellenőrzése
    if (!ervenyesRendszam(data.rendszam)) {
        message(
            "addCarMessage",
            "Hibás rendszám! Például: ABC-123 vagy ABCD-123."
        );
        return;
    }

    // Kötelező mezők
    if (!data.tipus) {
        message(
            "addCarMessage",
            "Az autó típusa kötelező."
        );
        return;
    }

    // Ár ellenőrzése
    if (
        !Number.isInteger(data.berleti_dij) ||
        data.berleti_dij < 1000 ||
        data.berleti_dij > 100000
    ) {
        message(
            "addCarMessage",
            "A napi díj 1000 és 100000 Ft közötti egész szám legyen."
        );
        return;
    }

    await withButton(event.submitter, async () => {
        try {
            const result = await request("/autok", {
                method: "POST",
                body: JSON.stringify(data)
            });

            message(
                "addCarMessage",
                result.message || "Az autó sikeresen hozzáadva!",
                true
            );

            $("addCarForm").reset();

        } catch (error) {
            message("addCarMessage", error.message);
        }
    });
});
