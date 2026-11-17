import pyodbc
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

conn = pyodbc.connect(
    "DRIVER={SQL Server};"
    "SERVER=localhost;"
    "DATABASE=AutokolcsonzoDB;"
    "Trusted_Connection=yes;"
)
cursor = conn.cursor()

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
    valasz = messagebox.askyesno("Megerősítés", "Biztos törölni akarod a bérlést?")
    if valasz:
        berles_lemondas(berles_id)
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
    global user
    user = "Vendég"
    menu_screen()


# =========================
# LOGIN
# =========================
def login_screen():
    clear_frame()

    tk.Label(
        main_frame, text="Bejelentkezés", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_TITLE
    ).pack(anchor="w", pady=(0, 15))

    card = tk.Frame(main_frame, bg=CARD_COLOR, padx=20, pady=20)
    card.pack(fill="x")

    label(card, "Felhasználónév").pack(anchor="w", pady=(0, 6))
    user_entry = entry(card)
    user_entry.pack(fill="x", pady=(0, 14), ipady=8)

    label(card, "Jelszó").pack(anchor="w", pady=(0, 6))
    pass_entry = entry(card)
    pass_entry.config(show="*")
    pass_entry.pack(fill="x", pady=(0, 18), ipady=8)

    def belep():
        global user
        cursor.execute(
            "SELECT * FROM felhasznalok WHERE felhasznalonev=? AND jelszo=?",
            user_entry.get(),
            pass_entry.get(),
        )

        if cursor.fetchone():
            user = user_entry.get()
            menu_screen()
        else:
            messagebox.showerror("Hiba", "Hibás adatok!")

    button(card, "Belépés", belep).pack(fill="x", pady=(0, 10))
    button(card, "Vissza", start_screen).pack(fill="x")


# =========================
# REGISZTRÁCIÓ
# =========================
def register_screen():
    clear_frame()

    # ===== HEADER =====
    tk.Label(
        main_frame, text="Regisztráció", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_TITLE
    ).pack(anchor="w", pady=(0, 15))

    # ===== KÁRTYA =====
    card = tk.Frame(main_frame, bg=CARD_COLOR, padx=20, pady=20)
    card.pack(fill="x")

    # ===== FELHASZNÁLÓNÉV =====
    label(card, "Felhasználónév").pack(anchor="w", pady=(0, 6))
    user_entry = form_entry(card)
    user_entry.pack(fill="x", pady=(0, 14), ipady=8)

    # ===== JELSZÓ =====
    label(card, "Jelszó").pack(anchor="w", pady=(0, 6))
    pass_entry = form_entry(card, show="*")
    pass_entry.pack(fill="x", pady=(0, 14), ipady=8)

    # ===== JELSZÓ MÉG EGYSZER =====
    label(card, "Jelszó újra").pack(anchor="w", pady=(0, 6))
    pass2_entry = form_entry(card, show="*")
    pass2_entry.pack(fill="x", pady=(0, 18), ipady=8)

    # ===== REGISZTRÁCIÓ LOGIKA =====
    def reg():
        username = user_entry.get().strip()
        password = pass_entry.get().strip()
        password2 = pass2_entry.get().strip()

        if not username or not password:
            messagebox.showerror("Hiba", "Tölts ki minden mezőt!")
            return

        if password != password2:
            messagebox.showerror("Hiba", "A jelszavak nem egyeznek!")
            return

        try:
            cursor.execute(
                "INSERT INTO felhasznalok (felhasznalonev, jelszo) VALUES (?, ?)",
                username,
                password,
            )
            conn.commit()

            messagebox.showinfo("OK", "Sikeres regisztráció!")
            start_screen()

        except:
            messagebox.showerror("Hiba", "Felhasználónév már létezik!")

    # ===== GOMBOK =====
    button(card, "Regisztráció", reg).pack(fill="x", pady=(0, 10))
    button(card, "Vissza", start_screen).pack(fill="x")


# =========================
# FŐMENÜ
# =========================
def menu_screen():
    clear_frame()

    tk.Label(
        main_frame,
        text=f"Felhasználó: {user}",
        bg=BG_COLOR,
        fg=TEXT_COLOR,
        font=FONT_TITLE,
    ).pack(anchor="w", pady=10)

    button(main_frame, "Autók listázása", autok_listazasa).pack(fill="x", pady=5)
    button(main_frame, "Bérlések", berlesek_listazasa).pack(fill="x", pady=5)

    if user != "Vendég":
        button(main_frame, "Autó hozzáadása", auto_hozzaadas).pack(fill="x", pady=5)

    button(main_frame, "Kijelentkezés", start_screen).pack(fill="x", pady=15)


# =========================
# AUTÓK LISTÁZÁSA + BÉRLÉS
# =========================
def autok_listazasa():
    clear_frame()

    # ===== HEADER =====
    header = tk.Frame(main_frame, bg=BG_COLOR)
    header.pack(fill="x")

    tk.Label(header, text="Autók", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_TITLE).pack(
        anchor="w", pady=10
    )

    # ===== SCROLL TERÜLET =====
    content_frame = tk.Frame(main_frame, bg=BG_COLOR)
    content_frame.pack(fill="both", expand=True)

    scrollable_frame = create_scrollable(content_frame)

    # ===== ADATOK =====
    cursor.execute("""
        SELECT a.*,
        CASE
            WHEN EXISTS (
                SELECT 1 FROM berlesek b
                WHERE b.auto_id = a.id
                AND NOT (
                    b.veg_datum < CAST(GETDATE() AS DATE) OR
                    b.kezdet_datum > CAST(GETDATE() AS DATE)
                )
            )
            THEN 0 ELSE 1
        END AS elerheto
        FROM autok a
    """)

    autok = cursor.fetchall()

    for auto in autok:
        card = tk.Frame(scrollable_frame, bg=CARD_COLOR, padx=12, pady=12)
        card.pack(fill="x", pady=6)

        status = "Elérhető" if auto.elerheto == 1 else "Használatban"

        szoveg = (
            f"Rendszám: {auto.rendszam}\n"
            f"Típus: {auto.tipus}\n"
            f"Ár: {auto.berleti_dij} Ft / nap\n"
            f"Kategória: {auto.auto_tipus}\n"
            f"Extrák: {auto.extra_adat if auto.extra_adat else '-'}\n"
            f"Megjegyzés: {auto.megjegyzes if auto.megjegyzes else '-'}\n"
            f"Állapot: {status}"
        )

        tk.Label(
            card, text=szoveg, bg=CARD_COLOR, fg=TEXT_COLOR, justify="left", anchor="w"
        ).pack(side="left", fill="x", expand=True)

        jobb = tk.Frame(card, bg=CARD_COLOR)
        jobb.pack(side="right", padx=10)

        if auto.elerheto == 1:
            button(jobb, "Bérlés", lambda id=auto.id: berel_auto(id)).pack()
        else:
            tk.Label(jobb, text="Nem elérhető", bg=CARD_COLOR, fg="tomato").pack()

    # ===== FOOTER =====
    footer = tk.Frame(main_frame, bg=BG_COLOR)
    footer.pack(fill="x", pady=10)

    button(footer, "Vissza", menu_screen).pack(fill="x")


# =========================
# AUTÓ HOZZÁADÁS
# =========================
def auto_hozzaadas():
    if user == "Vendég":
        messagebox.showerror("Hiba", "Ehhez be kell jelentkezni!")
        return

    clear_frame()

    # ===== HEADER =====
    header = tk.Frame(main_frame, bg=BG_COLOR)
    header.pack(fill="x")

    tk.Label(
        header, text="Autó hozzáadása", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_TITLE
    ).pack(anchor="w", pady=(0, 15))

    # ===== SCROLL TERÜLET =====
    content_frame = tk.Frame(main_frame, bg=BG_COLOR)
    content_frame.pack(fill="both", expand=True)

    scrollable_frame = create_scrollable(content_frame)

    # ===== FORM KÁRTYA =====
    form_card = tk.Frame(scrollable_frame, bg=CARD_COLOR, padx=20, pady=20)
    form_card.pack(fill="x", pady=5)

    label(form_card, "Rendszám").pack(anchor="w", pady=(0, 6))
    rendszam = entry(form_card)
    rendszam.pack(fill="x", pady=(0, 14), ipady=8)
    rendszam.bind("<KeyRelease>", format_rendszam)

    label(form_card, "Típus").pack(anchor="w", pady=(0, 6))
    tipus = entry(form_card)
    tipus.pack(fill="x", pady=(0, 14), ipady=8)

    label(form_card, "Ár").pack(anchor="w", pady=(0, 6))
    vcmd = (root.register(csak_szam), "%P")

    ar = tk.Entry(
        form_card,
        font=FONT_INPUT,
        bd=0,
        bg=INPUT_BG,
        fg=TEXT_COLOR,
        insertbackground=TEXT_COLOR,
        relief="flat",
        validate="key",
        validatecommand=vcmd,
    )

    ar.pack(fill="x", pady=(0, 14), ipady=8)

    label(form_card, "Autó típusa").pack(anchor="w", pady=(0, 6))
    auto_tipus_var = tk.StringVar(value="szemelyauto")
    combo = combobox(form_card, auto_tipus_var, ["szemelyauto", "teherauto"])
    combo.pack(fill="x", pady=(0, 14), ipady=6)

    label(form_card, "Extrák").pack(anchor="w", pady=(0, 6))
    extra_entry = entry(form_card)
    extra_entry.pack(fill="x", pady=(0, 14), ipady=8)

    label(form_card, "Megjegyzés").pack(anchor="w", pady=(0, 18))
    megjegyzes_entry = entry(form_card)
    megjegyzes_entry.pack(fill="x", pady=(0, 18), ipady=8)

    def hozzaad():
        try:
            if (
                not rendszam.get().strip()
                or not tipus.get().strip()
                or not ar.get().strip()
            ):
                messagebox.showerror("Hiba", "Minden kötelező mezőt tölts ki!")
                return

            ar_ertek = int(ar.get())

            #  MINIMUM ÁR
            if ar_ertek < 1000:
                messagebox.showerror("Hiba", "Minimum ár: 1000 Ft!")
                return
            if ar_ertek > 100000:
                messagebox.showerror("Hiba", "Túl magas ár!")
                return

            cursor.execute(
                """
                INSERT INTO autok (rendszam, tipus, berleti_dij, auto_tipus, extra_adat, megjegyzes)
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                rendszam.get().strip(),
                tipus.get().strip(),
                ar_ertek,  #  ITT IS EZ!
                auto_tipus_var.get(),
                extra_entry.get().strip(),
                megjegyzes_entry.get().strip(),
            )

            conn.commit()
            messagebox.showinfo("OK", "Autó hozzáadva!")
            menu_screen()

        except ValueError:
            messagebox.showerror("Hiba", "Az ár csak szám lehet!")
        except Exception as e:
            messagebox.showerror("Hiba", f"Hiba történt: {e}")

            if not ervenyes_rendszam(rendszam.get().strip()):
                messagebox.showerror(
                    "Hiba", "Hibás rendszám! Pl: ABC-123 vagy ABCD-123"
                )
            return

    button(form_card, "Hozzáadás", hozzaad).pack(fill="x", pady=(0, 10))
    button(form_card, "Vissza", menu_screen).pack(fill="x")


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
    clear_frame()

    tk.Label(
        main_frame, text="Foglalás", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_TITLE
    ).pack(anchor="w", pady=(0, 15))

    form_card = tk.Frame(main_frame, bg=CARD_COLOR, padx=20, pady=20)
    form_card.pack(fill="x", pady=5)

    label(form_card, "Kezdő dátum (ÉÉÉÉ.HH.NN)").pack(anchor="w", pady=(0, 6))
    kezdet_entry = form_entry(form_card)
    kezdet_entry.pack(fill="x", pady=(0, 14), ipady=8)
    kezdet_entry.bind("<KeyRelease>", format_datum)
    kezdet_entry.bind("<FocusOut>", datum_mezo_ellenorzes)

    label(form_card, "Vég dátum (ÉÉÉÉ.HH.NN)").pack(anchor="w", pady=(0, 6))
    veg_entry = form_entry(form_card)
    veg_entry.pack(fill="x", pady=(0, 14), ipady=8)
    veg_entry.bind("<KeyRelease>", format_datum)
    veg_entry.bind("<FocusOut>", datum_mezo_ellenorzes)

    label(form_card, "Email (opcionális)").pack(anchor="w", pady=(0, 6))
    email_entry = form_entry(form_card)
    email_entry.pack(fill="x", pady=(0, 14), ipady=8)

    if user == "Vendég":
        label(form_card, "Név").pack(anchor="w", pady=(0, 6))
        nev_entry = form_entry(form_card)
        nev_entry.pack(fill="x", pady=(0, 18), ipady=8)
    else:
        nev_entry = None

    def ment():
        kezdet = kezdet_entry.get().strip()
        veg = veg_entry.get().strip()
        email = email_entry.get().strip()

        if not kezdet or not veg:
            messagebox.showerror("Hiba", "Add meg a kezdő és vég dátumot!")
            return

        if user == "Vendég":
            berlo_nev = nev_entry.get().strip()
            if not berlo_nev:
                messagebox.showerror("Hiba", "Add meg a neved!")
                return
        else:
            berlo_nev = user

        ok, msg = ervenyes_datumok(kezdet, veg)
        if not ok:
            messagebox.showerror("Hiba", msg)
            return

        kezdet_sql = datetime.strptime(kezdet, "%Y.%m.%d").strftime("%Y-%m-%d")
        veg_sql = datetime.strptime(veg, "%Y.%m.%d").strftime("%Y-%m-%d")

        if not szabad_e(auto_id, kezdet_sql, veg_sql):
            messagebox.showerror("Hiba", "Az autó ebben az időszakban már foglalt!")
            return

        try:
            cursor.execute(
                """
                INSERT INTO berlesek (auto_id, berlo_nev, kezdet_datum, veg_datum, email)
                VALUES (?, ?, ?, ?, ?)
            """,
                auto_id,
                berlo_nev,
                kezdet_sql,
                veg_sql,
                email,
            )

            conn.commit()
            messagebox.showinfo("Siker", "A foglalás sikeresen mentve lett!")
            menu_screen()

        except Exception as e:
            messagebox.showerror("Hiba", f"Mentési hiba: {e}")

    button(form_card, "Foglalás", ment).pack(fill="x", pady=(0, 10))
    button(form_card, "Vissza", autok_listazasa).pack(fill="x")


def berles_lemondas(berles_id):
    cursor.execute("SELECT * FROM berlesek WHERE id=?", berles_id)

    if not cursor.fetchone():
        messagebox.showerror("Hiba", "Nincs ilyen bérlés!")
        return

    cursor.execute("DELETE FROM berlesek WHERE id=?", berles_id)
    conn.commit()

    messagebox.showinfo("OK", "Bérlés törölve!")


def berlesek_listazasa():
    clear_frame()

    # ===== HEADER =====

    header = tk.Frame(main_frame, bg=BG_COLOR)
    header.pack(fill="x")

    tk.Label(header, text="Bérlések", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_TITLE).pack(
        anchor="w", pady=10
    )

    # ===== SCROLL TERÜLET =====

    content_frame = tk.Frame(main_frame, bg=BG_COLOR)
    content_frame.pack(fill="both", expand=True)

    scrollable_frame = create_scrollable(content_frame)

    # ===== ADATOK =====

    cursor.execute("""
        SELECT b.id, a.rendszam, a.tipus, b.berlo_nev, b.kezdet_datum, b.veg_datum
        FROM berlesek b
        JOIN autok a ON b.auto_id = a.id
        ORDER BY b.kezdet_datum
    """)

    berlesek = cursor.fetchall()

    if not berlesek:
        tk.Label(
            scrollable_frame, text="Nincs bérlés még.", bg=BG_COLOR, fg=MUTED_TEXT
        ).pack(pady=20)
    else:
        for row in berlesek:
            card = tk.Frame(scrollable_frame, bg=CARD_COLOR, padx=15, pady=15)
            card.pack(fill="x", pady=6)

            ma = datetime.today().date()
            veg = row.veg_datum

            # NULL védelem
            if veg is None:
                status = "Ismeretlen"
                status_color = "gray"
            else:
                if isinstance(veg, str):
                    veg = datetime.strptime(veg, "%Y-%m-%d").date()
                elif isinstance(veg, datetime):
                    veg = veg.date()

                status = "Aktív" if veg >= ma else "Lejárt"
                status_color = "#4CAF50" if status == "Aktív" else "tomato"

            szoveg = (
                f"Rendszám: {row.rendszam}\n"
                f"Típus: {row.tipus}\n"
                f"Bérlő: {row.berlo_nev}\n"
                f"Kezdet: {row.kezdet_datum}\n"
                f"Vég: {row.veg_datum}\n"
                f"Státusz: {status}"
            )

            tk.Label(
                card,
                text=szoveg,
                bg=CARD_COLOR,
                fg=TEXT_COLOR,
                justify="left",
                anchor="w",
            ).pack(side="left", fill="x", expand=True)

            jobb = tk.Frame(card, bg=CARD_COLOR)
            jobb.pack(side="right")

            # státusz szín
            tk.Label(
                jobb,
                text=status,
                bg=CARD_COLOR,
                fg=status_color,
                font=("Arial", 10, "bold"),
            ).pack(pady=(0, 8))

            # törlés gomb
            button(jobb, "Törlés", lambda id=row.id: torles_confirm(id)).pack()

    # ===== FOOTER =====
    footer = tk.Frame(main_frame, bg=BG_COLOR)
    footer.pack(fill="x", pady=10)

    button(footer, "Vissza", menu_screen).pack(fill="x")


def szabad_e(auto_id, kezdet, veg):
    cursor.execute(
        """
    SELECT * FROM berlesek
    WHERE auto_id = ?
    AND NOT (veg_datum < ? OR kezdet_datum > ?)
    """,
        auto_id,
        kezdet,
        veg,
    )

    return cursor.fetchone() is None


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

        if (v - k).days > 14:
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
