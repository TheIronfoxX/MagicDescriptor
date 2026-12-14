"""Magic Descriptor - busca cartas de Magic y copia sus descripciones (ES / EN).

Usa la API de Scryfall. Solo libreria estandar de Python.
"""
import json
import os
import re
import threading
import time
import tkinter as tk
import urllib.error
import urllib.parse
import urllib.request
from tkinter import ttk, messagebox

# En los ejecutables (sobre todo en Mac) Python no encuentra los certificados del sistema.
try:
    import certifi
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
except ImportError:
    pass

API = "https://api.scryfall.com"
HEADERS = {
    "User-Agent": "MagicDescriptor/1.0",
    "Accept": "application/json;q=0.9,*/*;q=0.8",
}
_last_call = 0.0


def _request(url, data=None, tries=4):
    """GET/POST con limite de 2 peticiones/segundo y reintento (pide Scryfall)."""
    global _last_call
    wait = 0.5 - (time.time() - _last_call)
    if wait > 0:
        time.sleep(wait)
    _last_call = time.time()
    body = None
    headers = dict(HEADERS)
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        if e.code == 429 and tries > 1:
            time.sleep(int(e.headers.get("Retry-After") or 30))
            return _request(url, data, tries - 1)
        raise


def parse_list(text):
    """Devuelve lista de nombres. Acepta '1 Nombre', '1x Nombre' o 'Nombre'.
    Tambien ignora codigos de edicion tipo '(MH2) 123'."""
    names = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("//", "#")):
            continue
        line = re.sub(r"^\d+\s*x?\s+", "", line, flags=re.I)
        line = re.sub(r"\s*\([A-Za-z0-9]{2,6}\)\s*\S*$", "", line)
        line = line.strip()
        if line:
            names.append(line)
    # quitar duplicados conservando orden
    seen, out = set(), []
    for n in names:
        if n.lower() not in seen:
            seen.add(n.lower())
            out.append(n)
    return out


def find_english(name):
    """Busca la carta por nombre (exacto, luego aproximado)."""
    q = urllib.parse.urlencode({"exact": name})
    card = _request(f"{API}/cards/named?{q}")
    if card is None:
        q = urllib.parse.urlencode({"fuzzy": name})
        card = _request(f"{API}/cards/named?{q}")
    return card


def find_spanish(english_name):
    """Devuelve una impresion en espanol de la carta, o None."""
    q = urllib.parse.urlencode(
        {"q": f'!"{english_name}" lang:es', "unique": "prints", "order": "released"}
    )
    res = _request(f"{API}/cards/search?{q}")
    if res and res.get("data"):
        return res["data"][-1]  # la mas reciente
    return None


def _faces(card, spanish):
    faces = card.get("card_faces") or [card]
    out = []
    for f in faces:
        if spanish:
            name = f.get("printed_name") or f.get("name")
            type_line = f.get("printed_type_line") or f.get("type_line")
            text = f.get("printed_text")
            if text is None:
                text = f.get("oracle_text", "")
        else:
            name = f.get("name")
            type_line = f.get("type_line")
            text = f.get("oracle_text", "")
        uris = f.get("image_uris") or card.get("image_uris") or {}
        out.append(
            {
                "image": uris.get("png") or uris.get("large") or uris.get("normal"),
                "name": name,
                "mana": f.get("mana_cost", ""),
                "type": type_line or "",
                "text": text or "",
                "pt": (
                    f"{f['power']}/{f['toughness']}"
                    if "power" in f and "toughness" in f
                    else (f"Lealtad {f['loyalty']}" if "loyalty" in f else "")
                ),
            }
        )
    return out


def describe(name, lang):
    """Devuelve (caras, aviso). Cada cara es un dict con name, mana, type, pt, text."""
    en = find_english(name)
    if en is None:
        return None, "No encontrada"
    card, note, spanish = en, "", False
    if lang == "es":
        es = find_spanish(en["name"])
        if es:
            card, spanish = es, True
        else:
            note = "sin version en espanol, se uso ingles"
    faces = _faces(card, spanish)
    if spanish and len(faces) == 1 and faces[0]["name"] != en["name"]:
        faces[0]["name"] += f" ({en['name']})"
    return faces, note


def fetch_image(url):
    """Descarga la imagen (PNG). Devuelve bytes o None."""
    if not url or ".png" not in url.split("?")[0].lower():
        return None  # tkinter sin Pillow solo lee PNG
    try:
        req = urllib.request.Request(url, headers={"User-Agent": HEADERS["User-Agent"]})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read()
    except Exception:
        return None


PARTS = (("name", "Nombre"), ("mana", "Coste"), ("type", "Tipo"),
         ("pt", "F/R"), ("text", "Texto"))


def compose(face):
    lines = [face["name"] + (f"  {face['mana']}" if face["mana"] else "")]
    if face["type"]:
        lines.append(face["type"] + (f"  [{face['pt']}]" if face["pt"] else ""))
    if face["text"]:
        lines.append(face["text"])
    return "\n".join(lines)


BG = "#14161c"
PANEL = "#1d2029"
CARD = "#242835"
FG = "#e8e9ee"
MUTED = "#8b90a0"
ACCENT = "#7c5cff"
ACCENT_H = "#9479ff"
OK = "#3ecf8e"
WARN = "#f5a524"
ERR = "#ff6b6b"
FONT = ("Segoe UI", 10)
FONT_B = ("Segoe UI", 10, "bold")
FONT_H = ("Segoe UI", 18, "bold")


class Btn(tk.Label):
    """Boton plano con hover."""

    def __init__(self, parent, text, command, primary=False):
        self.bg = ACCENT if primary else CARD
        self.hv = ACCENT_H if primary else "#2f3445"
        super().__init__(parent, text=text, bg=self.bg, fg="white" if primary else FG,
                         font=FONT_B, padx=16, pady=7, cursor="hand2")
        self.command = command
        self.enabled = True
        self.bind("<Enter>", lambda e: self.enabled and self.config(bg=self.hv))
        self.bind("<Leave>", lambda e: self.config(bg=self.bg))
        self.bind("<Button-1>", lambda e: self.enabled and self.command())

    def set_enabled(self, on):
        self.enabled = on
        self.config(bg=self.bg, cursor="hand2" if on else "arrow",
                    fg=("white" if self.bg == ACCENT else FG) if on else MUTED)


class Seg(tk.Frame):
    """Selector segmentado (Espanol | English)."""

    def __init__(self, parent, options, variable):
        super().__init__(parent, bg=CARD)
        self.var = variable
        self.labels = {}
        for text, val in options:
            l = tk.Label(self, text=text, font=FONT_B, padx=14, pady=6, cursor="hand2")
            l.pack(side="left", padx=2, pady=2)
            l.bind("<Button-1>", lambda e, v=val: self.select(v))
            self.labels[val] = l
        self.select(variable.get())

    def select(self, val):
        self.var.set(val)
        for v, l in self.labels.items():
            l.config(bg=ACCENT if v == val else CARD, fg="white" if v == val else MUTED)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Magic Descriptor")
        self.geometry("1150x720")
        self.minsize(780, 500)
        self.configure(bg=BG)
        self.results = []
        self.images = []
        self._build()

    def _build(self):
        # Cabecera
        head = tk.Frame(self, bg=BG)
        head.pack(fill="x", padx=20, pady=(16, 8))
        tk.Label(head, text="\u2728 Magic Descriptor", font=FONT_H, bg=BG, fg=FG).pack(side="left")
        self.lang = tk.StringVar(value="es")
        Seg(head, [("Espa\u00f1ol", "es"), ("English", "en")], self.lang).pack(side="right")
        tk.Label(head, text="Idioma", font=FONT, bg=BG, fg=MUTED).pack(side="right", padx=8)

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=4)
        body.columnconfigure(0, weight=2, uniform="c")
        body.columnconfigure(1, weight=3, uniform="c")
        body.rowconfigure(0, weight=1)

        # Panel izquierdo
        left = tk.Frame(body, bg=PANEL)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(left, text="CARTAS", font=("Segoe UI", 9, "bold"), bg=PANEL, fg=MUTED).pack(anchor="w", padx=14, pady=(12, 0))
        tk.Label(left, text="Una por l\u00ednea, con o sin cantidad", font=("Segoe UI", 9), bg=PANEL, fg=MUTED).pack(anchor="w", padx=14)
        self.inp = tk.Text(left, bg=CARD, fg=FG, insertbackground=FG, relief="flat", font=("Segoe UI", 11),
                           wrap="none", undo=True, padx=10, pady=10, highlightthickness=0,
                           selectbackground=ACCENT)
        self.inp.pack(fill="both", expand=True, padx=14, pady=10)
        self.inp.insert("1.0", "Etherium Sculptor\nEnthusiastic Mechanaut\nFoundry Inspector")

        self.btn = Btn(left, "Buscar descripciones", self.search, primary=True)
        self.btn.pack(fill="x", padx=14, pady=(0, 14))

        # Panel derecho (scroll de tarjetas)
        right = tk.Frame(body, bg=PANEL)
        right.grid(row=0, column=1, sticky="nsew")
        top = tk.Frame(right, bg=PANEL)
        top.pack(fill="x", padx=14, pady=(12, 0))
        tk.Label(top, text="RESULTADOS", font=("Segoe UI", 9, "bold"), bg=PANEL, fg=MUTED).pack(side="left")
        Btn(top, "Copiar todo", self.copy_all).pack(side="right")

        wrap = tk.Frame(right, bg=PANEL)
        wrap.pack(fill="both", expand=True, padx=(14, 4), pady=10)
        self.canvas = tk.Canvas(wrap, bg=PANEL, highlightthickness=0)
        sb = tk.Scrollbar(wrap, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.cards = tk.Frame(self.canvas, bg=PANEL)
        self.win = self.canvas.create_window((0, 0), window=self.cards, anchor="nw")
        self.cards.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.win, width=e.width))
        for ev, d in (("<MouseWheel>", None), ("<Button-4>", -1), ("<Button-5>", 1)):
            self.bind_all(ev, lambda e, d=d: self.canvas.yview_scroll(
                d if d else int(-e.delta / 120), "units"))

        self.status = tk.Label(self, text="Listo", font=FONT, bg=BG, fg=MUTED, anchor="w")
        self.status.pack(fill="x", padx=20, pady=(4, 12))
        self._placeholder("Aqu\u00ed aparecer\u00e1n las descripciones")

    def _placeholder(self, text):
        for w in self.cards.winfo_children():
            w.destroy()
        tk.Label(self.cards, text=text, font=FONT, bg=PANEL, fg=MUTED).pack(pady=40)

    def set_status(self, s, color=MUTED):
        self.after(0, lambda: self.status.config(text=s, fg=color))

    def search(self):
        if not self.btn.enabled:
            return
        names = parse_list(self.inp.get("1.0", "end"))
        if not names:
            self.set_status("Escribe al menos una carta", WARN)
            return
        self.btn.set_enabled(False)
        self.btn.config(text="Buscando...")
        args = (names, self.lang.get())
        threading.Thread(target=self._worker, args=args, daemon=True).start()

    def _worker(self, names, lang):
        results = []
        try:
            for i, n in enumerate(names, 1):
                self.set_status(f"Buscando {i}/{len(names)}: {n}")
                try:
                    text, note = describe(n, lang)
                    for f in text or []:
                        f["img_bytes"] = fetch_image(f.get("image"))
                except Exception as e:
                    text, note = None, f"Error: {e}"
                results.append((n, text, note))
        finally:
            self.results = results
            self.after(0, self._render)

    def _render(self):
        for w in self.cards.winfo_children():
            w.destroy()
        self.images = []
        ok = 0
        for n, faces, note in self.results:
            card = tk.Frame(self.cards, bg=CARD)
            card.pack(fill="x", pady=(0, 10), padx=(0, 10))
            if faces is None:
                tk.Label(card, text=n, font=FONT_B, bg=CARD, fg=ERR, anchor="w").pack(fill="x", padx=14, pady=(10, 0))
                tk.Label(card, text=note, font=FONT, bg=CARD, fg=MUTED, anchor="w").pack(fill="x", padx=14, pady=(0, 10))
                continue
            ok += 1
            for fi, face in enumerate(faces):
                if fi:
                    tk.Frame(card, bg=PANEL, height=2).pack(fill="x", padx=14, pady=6)
                row = tk.Frame(card, bg=CARD)
                row.pack(fill="x", padx=14, pady=(10, 4))
                title = n if len(faces) == 1 else f"{n}  \u2022  cara {fi + 1}"
                tk.Label(row, text=title, font=FONT_B, bg=CARD, fg=ACCENT_H).pack(side="left")
                self._small_btn(row, "Copiar carta" if len(faces) == 1 else "Copiar cara",
                                lambda f=face: self._clip(compose(f), "Copiada: " + f["name"]))
                body = tk.Frame(card, bg=CARD)
                body.pack(fill="x", padx=14)
                img = self._photo(face.get("img_bytes"))
                if img:
                    tk.Label(body, image=img, bg=CARD, bd=0).pack(side="left", anchor="n", padx=(0, 10), pady=4)
                parts = tk.Frame(body, bg=CARD)
                parts.pack(side="left", fill="both", expand=True)
                for key, label in PARTS:
                    val = face.get(key)
                    if not val:
                        continue
                    pr = tk.Frame(parts, bg=CARD)
                    pr.pack(fill="x", pady=2)
                    tk.Label(pr, text=label.upper(), font=("Segoe UI", 8, "bold"), bg=CARD,
                             fg=MUTED, width=7, anchor="nw").pack(side="left", anchor="n", pady=3)
                    self._small_btn(pr, "Copiar", lambda v=val, l=label: self._clip(v, f"Copiado: {l}"),
                                    side="right")
                    tk.Label(pr, text=val, font=FONT, bg=CARD, fg=FG, justify="left", anchor="w",
                             wraplength=300).pack(side="left", fill="x", expand=True, padx=6)
            if note:
                tk.Label(card, text=note, font=("Segoe UI", 9), bg=CARD, fg=WARN, anchor="w").pack(fill="x", padx=14)
            tk.Frame(card, bg=CARD, height=10).pack()
        self.btn.set_enabled(True)
        self.btn.config(text="Buscar descripciones")
        bad = len(self.results) - ok
        self.set_status(f"{ok} encontradas" + (f", {bad} no encontradas" if bad else ""), OK if not bad else WARN)
        self.canvas.yview_moveto(0)

    def _photo(self, data):
        if not data:
            return None
        try:
            img = tk.PhotoImage(data=data).subsample(3, 3)  # 745px -> ~250px
        except tk.TclError:
            return None
        self.images.append(img)  # evitar que el recolector la borre
        return img

    def _small_btn(self, parent, text, cmd, side="right"):
        b = Btn(parent, text, cmd)
        b.bg, b.hv = PANEL, "#2f3445"
        b.config(bg=PANEL, padx=10, pady=3, font=("Segoe UI", 9, "bold"))
        b.pack(side=side, anchor="n")
        return b

    def _clip(self, text, msg):
        if not text.strip():
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()
        self.set_status("\u2713 " + msg, OK)

    def copy_all(self):
        text = "\n\n".join(compose(f) for _, fs, _ in self.results if fs for f in fs)
        self._clip(text, "Todo copiado al portapapeles")


def _dpi_aware():
    """En Windows evita que la ventana salga borrosa en pantallas con escala."""
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


if __name__ == "__main__":
    _dpi_aware()
    App().mainloop()
