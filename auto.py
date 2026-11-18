import json
import os
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import tkinter as tk
from pathlib import Path
from tkinter import messagebox
import ctypes
from datetime import datetime
from tkinter import ttk
import sys


BG_COLOR = "#17172b"
CARD_COLOR = "#22233a"
TEXT_COLOR = "#f5f7ff"
MUTED_TEXT = "#b8bdd6"
ACCENT = "#6c63ff"
BTN_HOVER = "#7a72ff"
INPUT_BG = "#2b2d45"
INPUT_BORDER = "#3a3d5c"

FONT_TITLE = ("Arial", 20, "bold")
FONT_LABEL = ("Arial", 11, "bold")
FONT_BUTTON = ("Arial", 11, "bold")
FONT_INPUT = ("Arial", 11)

# =========================
# ADATBÁZIS KAPCSOLAT
# =========================

API_BASE_URL = os.getenv("AUTOKOLCSONZO_API_URL", "http://localhost:8001").rstrip("/")
access_token = None

class ApiHiba(Exception):
    pass

def api_request(method, path, payload=None, auth=True):
    headers = {"Accept": "application/json"}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    if auth:
        if not access_token:
            raise ApiHiba("A művelethez jelentkezz be!")
        headers["Authorization"] = f"Bearer {access_token}"
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = Request(API_BASE_URL + path, data=data, headers=headers, method=method)
    try:
        with urlopen(req, timeout=15) as response:
            raw = response.read()
            return json.loads(raw.decode("utf-8")) if raw else {}
    except HTTPError as exc:
        try:
            body = json.loads(exc.read().decode("utf-8"))
            detail = body.get("detail", f"HTTP {exc.code}")
            if isinstance(detail, list):
                detail = "; ".join(str(x.get("msg", x)) if isinstance(x, dict) else str(x) for x in detail)
        except (ValueError, UnicodeDecodeError):
            detail = f"HTTP {exc.code}: Sikertelen kérés."
        raise ApiHiba(str(detail)) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise ApiHiba(f"Nem érhető el az API ({API_BASE_URL}). Ellenőrizd a Docker-konténert!") from exc

# =========================
# GUI ALAP
# =========================

# Windows alkalmazásazonosító: az ablak létrehozása előtt.

try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        "autokolcsonzo.desktop.app.v2"
    )
except (AttributeError, OSError):
    pass

root = tk.Tk()
root.title("Autókölcsönző")
root.geometry("900x700")
root.resizable(False, False)
root.configure(bg=BG_COLOR)

# Fejlesztéskor az auto.py mappájából, PyInstaller EXE esetén
# a csomagolt erőforrások mappájából töltjük be az ikonokat.
app_mappa = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
png_ikon = app_mappa / "auto.png"
ico_ikon = app_mappa / "auto.ico"

# Windows-ablak és tálca ikonja.
if ico_ikon.is_file():
    try:
        root.iconbitmap(default=str(ico_ikon))
    except tk.TclError as hiba:
        print(f"ICO ikon beállítása nem sikerült: {hiba}")

# Tkinter saját ikonja és az esetleges további ablakok alapikonja.
if png_ikon.is_file():
    try:
        app_ikon = tk.PhotoImage(file=str(png_ikon))
        root.iconphoto(True, app_ikon)
    except tk.TclError as hiba:
        print(f"PNG ikon beállítása nem sikerült: {hiba}")

# Fő keret
main_frame = tk.Frame(root, bg=BG_COLOR)
main_frame.pack(fill="both", expand=True, padx=30, pady=25)

user = None  # vendég


# =========================
# Helper
# =========================


def format_rendszam(event):
    mezo = event.widget
    szoveg = mezo.get().upper()

    # csak betű + szám marad
    tiszta = "".join(ch for ch in szoveg if ch.isalnum())

    betuk = ""
    szamok = ""

    for ch in tiszta:
        if ch.isalpha() and len(betuk) < 4:
            betuk += ch
        elif ch.isdigit():
            szamok += ch

    # max 4 betű, 3 szám
    betuk = betuk[:4]
    szamok = szamok[:3]

    uj = betuk

    if len(betuk) >= 3:
        uj += "-"

    uj += szamok

    mezo.delete(0, tk.END)
    mezo.insert(0, uj)


def ervenyes_rendszam(r):
    import re

    return re.fullmatch(r"[A-Z]{3,4}-\d{3}", r) is not None


def csak_szam(uj_ertek):
    return uj_ertek.isdigit() or uj_ertek == ""


def combobox(parent, variable, values):
    style = ttk.Style()
    style.theme_use("default")

    style.configure(
        "Dark.TCombobox",
        fieldbackground=INPUT_BG,
        background=INPUT_BG,
        foreground=TEXT_COLOR,
        bordercolor=INPUT_BORDER,
        lightcolor=INPUT_BORDER,
        darkcolor=INPUT_BORDER,
        arrowcolor=TEXT_COLOR,
    )

    style.map(
        "Dark.TCombobox",
        fieldbackground=[("readonly", INPUT_BG)],
        foreground=[("readonly", TEXT_COLOR)],
    )

    combo = ttk.Combobox(
        parent,
        textvariable=variable,
        values=values,
        state="readonly",
        style="Dark.TCombobox",
        font=FONT_INPUT,
    )

    return combo


def label(parent, text):
    return tk.Label(parent, text=text, bg=CARD_COLOR, fg=TEXT_COLOR, font=FONT_LABEL)


def entry(parent):
    e = tk.Entry(
        parent,
        font=FONT_INPUT,
        bd=0,
        bg=INPUT_BG,
        fg=TEXT_COLOR,
        insertbackground=TEXT_COLOR,
        relief="flat",
    )
    return e


def button(parent, text, cmd):
    return tk.Button(
        parent,
        text=text,
        command=cmd,
        bg=ACCENT,
        fg="white",
        activebackground=BTN_HOVER,
        activeforeground="white",
        font=FONT_BUTTON,
        bd=0,
        relief="flat",
        padx=12,
        pady=10,
        cursor="hand2",
    )


def input_box(parent):
    wrapper = tk.Frame(parent, bg=INPUT_BORDER, padx=1, pady=1)
    inner = tk.Entry(
        wrapper,
        font=FONT_INPUT,
        bd=0,
        bg=INPUT_BG,
        fg=TEXT_COLOR,
        insertbackground=TEXT_COLOR,
        relief="flat",
    )
    inner.pack(fill="x", ipady=8)
    return wrapper, inner


def styled_option_menu(parent, variable, *values):
    menu = tk.OptionMenu(parent, variable, *values)

    menu.config(
        bg=INPUT_BG,
        fg=TEXT_COLOR,
        activebackground=ACCENT,
        activeforeground="white",
        font=FONT_INPUT,
        bd=0,
        relief="flat",
        highlightthickness=1,
        highlightbackground=INPUT_BORDER,
        padx=10,
        pady=6,
        cursor="hand2",
        width=30,  #  EZ FONTOS
    )

    menu["menu"].config(
        bg=INPUT_BG,
        fg=TEXT_COLOR,
        activebackground=ACCENT,
        activeforeground="white",
        font=FONT_INPUT,
        bd=0,
    )

    #  dropdown elemek szélessége
    menu["menu"].config(tearoff=0)

    return menu


def form_entry(parent, show=None):
    e = tk.Entry(
        parent,
        font=FONT_INPUT,
        bd=0,
        bg=INPUT_BG,
        fg=TEXT_COLOR,
        insertbackground=TEXT_COLOR,
        relief="flat",
        show=show,
    )
    return e


def create_scrollable(parent):
    canvas = tk.Canvas(parent, bg=BG_COLOR, highlightthickness=0)

    scrollbar = tk.Scrollbar(parent, orient="vertical", command=canvas.yview)

    scrollable_frame = tk.Frame(canvas, bg=BG_COLOR)

    window = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")

    #  EZ A LÉNYEG
    def resize(event):
        canvas.itemconfig(window, width=event.width)

    canvas.bind("<Configure>", resize)

    scrollable_frame.bind(
        "<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    # egér görgő
    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    canvas.bind_all("<MouseWheel>", _on_mousewheel)

    return scrollable_frame


def torles_confirm(berles_id):
    if messagebox.askyesno("Megerősítés", "Biztosan lemondod a saját bérlésedet?"):
        if berles_lemondas(berles_id):
            berlesek_listazasa()



# =========================
# FRAME TÖRLÉS
# =========================
def clear_frame():
    for widget in main_frame.winfo_children():
        widget.destroy()


# =========================
# KEZDŐ KÉPERNYŐ
# =========================


def start_screen():
    clear_frame()

    tk.Label(
        main_frame, text="Autókölcsönző", bg=BG_COLOR, fg="white", font=FONT_TITLE
    ).pack(anchor="w", pady=20)

    button(main_frame, "Belépés", login_screen).pack(fill="x", pady=5)
    button(main_frame, "Regisztráció", register_screen).pack(fill="x", pady=5)
    button(main_frame, "Vendég mód", vendeg).pack(fill="x", pady=5)
    button(main_frame, "Kilépes", exit).pack(fill="x", pady=5)


# =========================
# exit
# =========================


def exit():
    root.destroy()


# =========================
# VENDÉG
# =========================


def vendeg():
    global user, access_token
    user = "Vendég"
    access_token = None
    menu_screen()



# =========================
# LOGIN
# =========================
def login_screen():
    clear_frame()
    tk.Label(main_frame, text="Bejelentkezés", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_TITLE).pack(anchor="w", pady=(0,15))
    card = tk.Frame(main_frame, bg=CARD_COLOR, padx=20, pady=20)
    card.pack(fill="x")
    label(card, "E-mail-cím").pack(anchor="w", pady=(0,6))
    email_entry = entry(card)
    email_entry.pack(fill="x", pady=(0,14), ipady=8)
    label(card, "Jelszó").pack(anchor="w", pady=(0,6))
    pass_entry = form_entry(card, show="*")
    pass_entry.pack(fill="x", pady=(0,18), ipady=8)
    def belep():
        global user, access_token
        email = email_entry.get().strip()
        password = pass_entry.get()
        if not email or not password:
            messagebox.showerror("Hiba", "Add meg az e-mail-címet és a jelszót!")
            return
        try:
            result = api_request("POST", "/bejelentkezes", {"email":email,"jelszo":password}, auth=False)
            access_token = result["access_token"]
            user = email
            menu_screen()
        except (ApiHiba, KeyError) as e:
            messagebox.showerror("Bejelentkezési hiba", str(e))
    button(card, "Belépés", belep).pack(fill="x", pady=(0,10))
    button(card, "Vissza", start_screen).pack(fill="x")



# =========================
# REGISZTRÁCIÓ
# =========================
def register_screen():
    clear_frame()
    tk.Label(main_frame, text="Regisztráció", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_TITLE).pack(anchor="w", pady=(0,15))
    card = tk.Frame(main_frame, bg=CARD_COLOR, padx=20, pady=20)
    card.pack(fill="x")
    label(card, "E-mail-cím").pack(anchor="w", pady=(0,6))
    email_entry = form_entry(card)
    email_entry.pack(fill="x", pady=(0,14), ipady=8)
    label(card, "Jelszó (minimum 8 karakter)").pack(anchor="w", pady=(0,6))
    pass_entry = form_entry(card, show="*")
    pass_entry.pack(fill="x", pady=(0,14), ipady=8)
    label(card, "Jelszó újra").pack(anchor="w", pady=(0,6))
    pass2_entry = form_entry(card, show="*")
    pass2_entry.pack(fill="x", pady=(0,18), ipady=8)
    def reg():
        email = email_entry.get().strip()
        password = pass_entry.get()
        if "@" not in email or len(password) < 8:
            messagebox.showerror("Hiba", "Adj meg érvényes e-mail-címet és legalább 8 karakteres jelszót!")
            return
        if password != pass2_entry.get():
            messagebox.showerror("Hiba", "A jelszavak nem egyeznek!")
            return
        try:
            result = api_request("POST", "/regisztracio", {"email":email,"jelszo":password}, auth=False)
            if result.get("email_confirmation_required"):
                messagebox.showinfo("Regisztráció", "Regisztráció feldolgozva. Ellenőrizd az e-mailjeidet!")
            else:
                messagebox.showinfo("Regisztráció", "Sikeres regisztráció! Most jelentkezz be.")
            login_screen()
        except ApiHiba as e:
            messagebox.showerror("Regisztrációs hiba", str(e))
    button(card, "Regisztráció", reg).pack(fill="x", pady=(0,10))
    button(card, "Vissza", start_screen).pack(fill="x")



# =========================
# FŐMENÜ
# =========================
def kijelentkezes():
    global user, access_token
    user = None
    access_token = None
    start_screen()

def menu_screen():
    clear_frame()
    tk.Label(main_frame, text=f"Felhasználó: {user}", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_TITLE).pack(anchor="w", pady=10)
    button(main_frame, "Autók listázása", autok_listazasa).pack(fill="x", pady=5)
    if access_token:
        button(main_frame, "Saját bérléseim", berlesek_listazasa).pack(fill="x", pady=5)
        button(main_frame, "Autó hozzáadása", auto_hozzaadas).pack(fill="x", pady=5)
    button(main_frame, "Kijelentkezés", kijelentkezes).pack(fill="x", pady=15)



# =========================
# AUTÓK LISTÁZÁSA + BÉRLÉS
# =========================
def autok_listazasa():
    try:
        autok = api_request("GET", "/autok", auth=False).get("autok", [])
        berlesek = api_request("GET", "/berlesek").get("berlesek", []) if access_token else []
    except ApiHiba as e:
        messagebox.showerror("Hiba", str(e))
        return
    clear_frame()
    tk.Label(main_frame, text="Autók", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_TITLE).pack(anchor="w", pady=10)
    content = tk.Frame(main_frame, bg=BG_COLOR)
    content.pack(fill="both", expand=True)
    scroll = create_scrollable(content)
    today = datetime.today().date().isoformat()
    for auto in autok:
        # A backend csak a saját bérléseket adja vissza; mások foglaltságát nem tudjuk biztosan megállapítani.
        sajat_ma = any(str(b.get("auto_id")) == str(auto.get("id")) and b.get("kezdet_datum", "") <= today <= b.get("veg_datum", "") for b in berlesek)
        card = tk.Frame(scroll, bg=CARD_COLOR, padx=12, pady=12)
        card.pack(fill="x", pady=6)
        status = "Ma saját foglalásban" if sajat_ma else "Foglaltság a mentéskor ellenőrizve"
        szoveg = (f"Rendszám: {auto.get('rendszam','-')}\nTípus: {auto.get('tipus','-')}\n"
                  f"Ár: {auto.get('berleti_dij','-')} Ft / nap\nKategória: {auto.get('auto_tipus','-')}\n"
                  f"Extrák: {auto.get('extra_adat') or '-'}\nMegjegyzés: {auto.get('megjegyzes') or '-'}\n"
                  f"Állapot: {status}")
        tk.Label(card, text=szoveg, bg=CARD_COLOR, fg=TEXT_COLOR, justify="left", anchor="w").pack(side="left", fill="x", expand=True)
        jobb = tk.Frame(card, bg=CARD_COLOR)
        jobb.pack(side="right", padx=10)
        if access_token:
            button(jobb, "Bérlés", lambda id=auto["id"]: berel_auto(id)).pack()
        else:
            tk.Label(jobb, text="Bérléshez jelentkezz be", bg=CARD_COLOR, fg=MUTED_TEXT).pack()
    button(main_frame, "Vissza", menu_screen).pack(fill="x", pady=10)



# =========================
# AUTÓ HOZZÁADÁS
# =========================
def auto_hozzaadas():
    if not access_token:
        messagebox.showerror("Hiba", "Ehhez be kell jelentkezni!")
        return
    clear_frame()
    tk.Label(main_frame, text="Autó hozzáadása", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_TITLE).pack(anchor="w", pady=(0,15))
    content = tk.Frame(main_frame, bg=BG_COLOR)
    content.pack(fill="both", expand=True)
    card = tk.Frame(create_scrollable(content), bg=CARD_COLOR, padx=20, pady=20)
    card.pack(fill="x", pady=5)
    fields = {}
    for key, title in [("rendszam","Rendszám"),("tipus","Típus"),("berleti_dij","Ár (Ft/nap)"),("extra_adat","Extrák"),("megjegyzes","Megjegyzés")]:
        label(card, title).pack(anchor="w", pady=(0,6))
        e = entry(card)
        e.pack(fill="x", pady=(0,14), ipady=8)
        fields[key] = e
    fields["rendszam"].bind("<KeyRelease>", format_rendszam)
    label(card, "Autó típusa").pack(anchor="w", pady=(0,6))
    auto_tipus_var = tk.StringVar(value="szemelyauto")
    combobox(card, auto_tipus_var, ["szemelyauto","teherauto"]).pack(fill="x", pady=(0,14), ipady=6)
    def hozzaad():
        rendszam = fields["rendszam"].get().strip().upper()
        tipus = fields["tipus"].get().strip()
        if not ervenyes_rendszam(rendszam):
            messagebox.showerror("Hiba", "Hibás rendszám! Például ABC-123 vagy ABCD-123")
            return
        if not tipus:
            messagebox.showerror("Hiba", "Add meg az autó típusát!")
            return
        try:
            ar = int(fields["berleti_dij"].get().strip())
        except ValueError:
            messagebox.showerror("Hiba", "Az ár egész szám legyen!")
            return
        if not 1000 <= ar <= 100000:
            messagebox.showerror("Hiba", "Az ár 1000 és 100000 Ft között lehet!")
            return
        data = {"rendszam":rendszam,"tipus":tipus,"berleti_dij":ar,"auto_tipus":auto_tipus_var.get(),
                "extra_adat":fields["extra_adat"].get().strip(),"megjegyzes":fields["megjegyzes"].get().strip()}
        try:
            api_request("POST", "/autok", data)
            messagebox.showinfo("Siker", "Autó hozzáadva a közös adatbázishoz!")
            menu_screen()
        except ApiHiba as e:
            messagebox.showerror("Hiba", str(e))
    button(card, "Hozzáadás", hozzaad).pack(fill="x", pady=(0,10))
    button(card, "Vissza", menu_screen).pack(fill="x")



from abc import ABC


# =========================
# AUTO (ABSZTRAKT)
# =========================
class Auto(ABC):
    def __init__(self, rendszam, tipus, berleti_dij):
        self.rendszam = rendszam
        self.tipus = tipus
        self.berleti_dij = berleti_dij


# =========================
# SZEMÉLYAUTÓ
# =========================
class Szemelyauto(Auto):
    def __init__(self, rendszam, tipus, berleti_dij, ajtok_szama):
        super().__init__(rendszam, tipus, berleti_dij)
        self.ajtok_szama = ajtok_szama


# =========================
# TEHERAUTÓ
# =========================
class Teherauto(Auto):
    def __init__(self, rendszam, tipus, berleti_dij, rakter):
        super().__init__(rendszam, tipus, berleti_dij)
        self.rakter = rakter


# =========================
# BÉRLÉS
# =========================
class Berles:
    def __init__(self, auto_id, berlo_nev, datum):
        self.auto_id = auto_id
        self.berlo_nev = berlo_nev
        self.datum = datum


def berel_auto(auto_id):
    if not access_token:
        messagebox.showerror("Hiba", "A foglaláshoz jelentkezz be!")
        return
    clear_frame()
    tk.Label(main_frame, text="Foglalás", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_TITLE).pack(anchor="w", pady=(0,15))
    card = tk.Frame(main_frame, bg=CARD_COLOR, padx=20, pady=20)
    card.pack(fill="x", pady=5)
    label(card, "Kezdő dátum (ÉÉÉÉ.HH.NN)").pack(anchor="w", pady=(0,6))
    kezdet_entry = form_entry(card)
    kezdet_entry.pack(fill="x", pady=(0,14), ipady=8)
    label(card, "Végdátum (ÉÉÉÉ.HH.NN)").pack(anchor="w", pady=(0,6))
    veg_entry = form_entry(card)
    veg_entry.pack(fill="x", pady=(0,14), ipady=8)
    for e in (kezdet_entry, veg_entry):
        e.insert(0, datetime.today().strftime("%Y.%m.%d"))
        e.bind("<KeyRelease>", format_datum)
        e.bind("<FocusOut>", datum_mezo_ellenorzes)
    label(card, "Bérlő neve").pack(anchor="w", pady=(0,6))
    nev_entry = form_entry(card)
    nev_entry.pack(fill="x", pady=(0,14), ipady=8)
    label(card, "E-mail-cím").pack(anchor="w", pady=(0,6))
    email_entry = form_entry(card)
    email_entry.insert(0, user or "")
    email_entry.pack(fill="x", pady=(0,18), ipady=8)
    def ment():
        kezdet, veg = kezdet_entry.get().strip(), veg_entry.get().strip()
        ok, msg = ervenyes_datumok(kezdet, veg)
        if not ok:
            messagebox.showerror("Hiba", msg)
            return
        nev, email = nev_entry.get().strip(), email_entry.get().strip()
        if len(nev) < 2 or "@" not in email:
            messagebox.showerror("Hiba", "Add meg a bérlő nevét és érvényes e-mail-címét!")
            return
        data = {"auto_id":auto_id,"berlo_nev":nev,"kezdet_datum":datetime.strptime(kezdet,"%Y.%m.%d").date().isoformat(),
                "veg_datum":datetime.strptime(veg,"%Y.%m.%d").date().isoformat(),"email":email}
        try:
            api_request("POST", "/berlesek", data)
            messagebox.showinfo("Siker", "A foglalás sikeresen mentve a közös adatbázisba!")
            menu_screen()
        except ApiHiba as e:
            messagebox.showerror("Foglalási hiba", str(e))
    button(card, "Foglalás", ment).pack(fill="x", pady=(0,10))
    button(card, "Vissza", autok_listazasa).pack(fill="x")



def berles_lemondas(berles_id):
    try:
        api_request("DELETE", f"/berlesek/{berles_id}")
        messagebox.showinfo("Siker", "A foglalás lemondva!")
        return True
    except ApiHiba as e:
        messagebox.showerror("Hiba", str(e))
        return False



def berlesek_listazasa():
    if not access_token:
        messagebox.showerror("Hiba", "A bérlések megtekintéséhez jelentkezz be!")
        return
    try:
        berlesek = api_request("GET", "/berlesek").get("berlesek", [])
        autok = api_request("GET", "/autok", auth=False).get("autok", [])
    except ApiHiba as e:
        messagebox.showerror("Hiba", str(e))
        return
    auto_map = {str(a["id"]):a for a in autok}
    clear_frame()
    tk.Label(main_frame, text="Saját bérléseim", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_TITLE).pack(anchor="w", pady=10)
    content = tk.Frame(main_frame, bg=BG_COLOR)
    content.pack(fill="both", expand=True)
    scroll = create_scrollable(content)
    if not berlesek:
        tk.Label(scroll, text="Nincs még bérlésed.", bg=BG_COLOR, fg=MUTED_TEXT).pack(pady=20)
    for b in berlesek:
        auto = auto_map.get(str(b.get("auto_id")), {})
        card = tk.Frame(scroll, bg=CARD_COLOR, padx=15, pady=15)
        card.pack(fill="x", pady=6)
        veg = b.get("veg_datum") or ""
        status = "Aktív / jövőbeli" if veg >= datetime.today().date().isoformat() else "Lejárt"
        szoveg = (f"Rendszám: {auto.get('rendszam','-')}\nTípus: {auto.get('tipus','-')}\n"
                  f"Bérlő: {b.get('berlo_nev','-')}\nKezdet: {b.get('kezdet_datum','-')}\n"
                  f"Vég: {veg or '-'}\nStátusz: {status}")
        tk.Label(card, text=szoveg, bg=CARD_COLOR, fg=TEXT_COLOR, justify="left", anchor="w").pack(side="left", fill="x", expand=True)
        button(card, "Lemondás", lambda id=b["id"]: torles_confirm(id)).pack(side="right", padx=10)
    button(main_frame, "Vissza", menu_screen).pack(fill="x", pady=10)



def szabad_e(auto_id, kezdet, veg):
    # A foglaltságot a backend/adatbázis ellenőrzi az INSERT során.
    # A régi helyi SQL lekérdezésre már nincs szükség.
    return True



def ervenyes_datumok(kezdet, veg):
    try:
        k = datetime.strptime(kezdet, "%Y.%m.%d").date()
        v = datetime.strptime(veg, "%Y.%m.%d").date()
        ma = datetime.today().date()
        aktualis_ev = ma.year

        if k.year != aktualis_ev or v.year != aktualis_ev:
            return False, f"Csak a(z) {aktualis_ev}. évben lehet foglalni!"

        if k < ma:
            return False, "Nem választhatsz múltbeli dátumot!"

        if v < k:
            return False, "A vég dátum nem lehet korábbi, mint a kezdő dátum!"

        if (v - k).days + 1 > 14:
            return False, "Maximum 14 napra lehet bérelni!"

        return True, ""

    except ValueError:
        return False, "Hibás dátum formátum! Használd ezt: ÉÉÉÉ.HH.NN"


def format_datum(event):
    mezo = event.widget
    szoveg = mezo.get()

    # csak számok maradjanak
    szamok = "".join(ch for ch in szoveg if ch.isdigit())

    # max 8 szám: YYYYMMDD
    szamok = szamok[:8]

    uj = ""
    if len(szamok) >= 1:
        uj += szamok[:4]
    if len(szamok) >= 5:
        uj += "." + szamok[4:6]
    if len(szamok) >= 7:
        uj += "." + szamok[6:8]

    mezo.delete(0, tk.END)
    mezo.insert(0, uj)


def datum_mezo_ellenorzes(event):
    mezo = event.widget
    ertek = mezo.get().strip()

    if not ertek:
        return

    aktualis_ev = datetime.today().year

    try:
        datum = datetime.strptime(ertek, "%Y.%m.%d").date()

        # csak az aktuális évet engedjük

        if datum.year != aktualis_ev:
            mezo.delete(0, tk.END)
            messagebox.showerror("Hiba", f"Csak a(z) {aktualis_ev}. év adható meg!")
            return

        # ha valós dátum, maradhat

    except ValueError:
        mezo.delete(0, tk.END)
        messagebox.showerror("Hiba", "Hibás dátum! Formátum: ÉÉÉÉ.HH.NN")


# =========================
# AUTÓKÖLCSÖNZŐ
# =========================


class Autokolcsonzo:
    def __init__(self, nev):
        self.nev = nev
        self.autok = []

    def auto_hozzaad(self, auto):
        self.autok.append(auto)


# =========================
# INDÍTÁS
# =========================
start_screen()
root.mainloop()
