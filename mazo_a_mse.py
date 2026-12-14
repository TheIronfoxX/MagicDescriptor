"""Mazo a MSE - de una lista de mazo a un set de Magic Set Editor.

Una carta de cada, con todo relleno. Solo quedan la foto y la plantilla.

    python mazo_a_mse.py                              # ventana
    python mazo_a_mse.py mazo.txt mazo.mse-set [es|en]  # sin ventana
"""
import re
import sys
import threading
import tkinter as tk
import urllib.parse
import zipfile
from tkinter import filedialog

from magic_descriptor import (ACCENT, API, BG, CARD, ERR, FG, FONT, FONT_H, MUTED, OK,
                              PANEL, WARN, Btn, Seg, _dpi_aware, _request, find_english,
                              parse_list)

# cabeceras que meten Moxfield, Arena, etc. al exportar
SECTIONS = {"deck", "mazo", "sideboard", "banquillo", "commander", "comandante",
            "companion", "maybeboard", "tokens", "about"}

# nombre de la plantilla -> version (la del Magic Pack)
STYLES = {
    "m15": "2024-05-26",
    "m15-planeswalker": "2024-09-01",
    "m15-saga": "2026-10-06",
    "m15-adventure": "2026-09-06",
    "m15-split-fusable": "2026-09-06",
    "m15-flip": "2024-06-06",
    "m15-mainframe-battles": "2026-09-13",
}


def deck_names(text):
    lines = []
    for line in text.splitlines():
        line = re.sub(r"^\s*SB:\s*", "", line, flags=re.I)
        line = re.sub(r"\s*\*[A-Za-z]+\*\s*$", "", line)  # marcas *F* de foil
        head = re.sub(r"\s*(\(\d+\)|:)\s*$", "", line.strip()).lower()
        if head not in SECTIONS:
            lines.append(line)
    return parse_list("\n".join(lines))


# ---------------------------------------------------------------- Scryfall

def _search(query):
    q = urllib.parse.urlencode({"q": query, "unique": "prints"})
    res = _request(f"{API}/cards/search?{q}")
    return res["data"] if res else []


def _bad_type(face):
    """Algunas impresiones traen el texto metido en el tipo."""
    return (face.get("printed_type_line") or "").endswith(".")


def _best_printed(prints):
    """La impresion mejor traducida; a igualdad, la mas reciente."""
    def score(c):
        faces = c.get("card_faces") or [c]
        return (
            all(f.get("printed_name") not in (None, f["name"]) for f in faces),
            all(f.get("printed_text") or not f.get("oracle_text") for f in faces),
            all(f.get("printed_type_line") and not _bad_type(f) for f in faces),
            c["released_at"],
        )

    named = [c for c in prints if any(f.get("printed_name") for f in c.get("card_faces") or [c])]
    return max(named, key=score) if named else None


# para las impresiones que no traen el tipo traducido
TYPES = {"Instant": "Instantáneo", "Sorcery": "Conjuro", "Artifact": "Artefacto",
         "Creature": "Criatura", "Enchantment": "Encantamiento", "Land": "Tierra",
         "Artifact Creature": "Criatura artefacto", "Basic Land": "Tierra básica",
         "Legendary Creature": "Criatura legendaria", "Legendary Artifact": "Artefacto legendario",
         "Legendary Land": "Tierra legendaria", "Basic Snow Land": "Tierra básica nevada"}
BASICS = {"Plains": "Llanura", "Island": "Isla", "Swamp": "Pantano", "Mountain": "Montaña",
          "Forest": "Bosque"}


def spanish_type(type_line):
    sup, dash, sub = type_line.partition(" — ")
    if "Land" in sup:
        sub = " ".join(BASICS.get(w, w) for w in sub.split())
    return TYPES.get(sup, sup) + dash + sub


def fetch(name, lang):
    """Devuelve (carta_oracle, impresion_es_o_None, aviso). carta None = no encontrada."""
    card = find_english(name)
    if card is None:  # quiza el nombre esta en espanol
        hits = _search(f'!"{name}" lang:es')
        if hits:
            card = find_english(hits[0]["name"])
    if card is None:
        return None, None, "No encontrada"
    notes = []
    es = None
    if lang == "es":
        es = _best_printed(_search(f'!"{card["name"]}" lang:es'))
        if es is None:
            notes.append("sin versión en español, va en inglés")
    wanted = name.lower()
    known = [card["name"]] + card["name"].split(" // ")
    if es:
        faces = es.get("card_faces") or [es]
        known += [f.get("printed_name", "") for f in faces]
        known.append(" // ".join(f.get("printed_name", "") for f in faces))
    if wanted not in (k.lower() for k in known):
        notes.append(f"revisa: pediste «{name}» y salió «{card['name']}»")
    return card, es, "; ".join(notes)


# ---------------------------------------------------------------- formato MSE

def mana(cost):
    """{2}{W/U}{G/P} -> 2W/UH/G"""
    out = ""
    for s in re.findall(r"\{([^}]+)\}", cost or ""):
        if s.endswith("/P"):
            s = "H/" + s[:-2]
        out += s
    return out


def rules(text):
    """Cambia {T}, {2}{U}... por los simbolos de MSE."""
    return re.sub(r"(?:\{[^}]+\})+",
                  lambda m: "<sym>" + mana(m.group()).replace("{", "") + "</sym>",
                  text or "")


COLORS = {"W": "white", "U": "blue", "B": "black", "R": "red", "G": "green"}


def faces_of(card, es):
    """Caras de la carta: texto en espanol si lo hay, el resto de la version inglesa."""
    base = card.get("card_faces") or [card]
    local = (es.get("card_faces") or [es]) if es else []
    out = []
    for i, f in enumerate(base):
        e = local[i] if i < len(local) else {}
        english = f.get("type_line", "")
        if _bad_type(e):  # datos estropeados: mejor el texto en ingles
            e = {"printed_name": e.get("printed_name")}
        type_line = e.get("printed_type_line") or (spanish_type(english) if es else english)
        sup, _, sub = type_line.replace(" – ", " — ").replace(" - ", " — ").partition(" — ")
        text = e.get("printed_text")
        if "Basic" in english:  # Scryfall en espanol trae solo la letra del mana
            text = f.get("oracle_text", "")
            if es:
                text = text.replace("Add ", "Agrega ")
        elif not text:
            text = f.get("oracle_text", "")
        out.append({
            "name": e.get("printed_name") or f["name"],
            "cost": mana(f.get("mana_cost")),
            "en_type": english,
            "super": sup.strip(),
            "sub": sub.strip(),
            "text": text,
            "english_text": bool(es and f.get("oracle_text") and not e.get("printed_text")
                                 and "Basic" not in english),
            # color de las caras sin coste (traseras de doble cara)
            "color": [COLORS[c] for c in f.get("color_indicator", [])],
            "power": f.get("power"),
            "toughness": f.get("toughness"),
            "loyalty": f.get("loyalty") or f.get("defense"),
        })
    return out


def _common(face, suffix=""):
    fields = [("name", face["name"]), ("casting_cost", face["cost"]),
              ("super_type", face["super"]), ("sub_type", face["sub"])]
    if face["power"] is not None:
        fields += [("power", face["power"]), ("toughness", face["toughness"])]
    if face["color"]:
        colors = ", ".join(face["color"])
        many = ", multicolor" if len(face["color"]) > 1 else ""
        fields += [("card_color", colors + many), ("indicator", colors)]
    return [(f"{k}{suffix}", v) for k, v in fields]


def _walker(face):
    fields = [("loyalty", face["loyalty"] or "")]
    lines = [l for l in face["text"].split("\n") if l.strip()]
    bodies = []
    for i, line in enumerate(lines, 1):
        m = re.match(r"^\[?([+−–-]?(?:\d+|X))\]?\s*:\s*(.*)$", line)
        cost, body = (m.group(1), m.group(2)) if m else ("", line)
        fields.append((f"loyalty_cost_{i}", cost.replace("−", "-").replace("–", "-")))
        bodies.append(body)
    fields.append(("rule_text", rules("\n".join(bodies))))
    return fields


ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6}


def _saga(face):
    """Cada linea 'I, II — texto' es una caja; snap dice en que caja va cada capitulo."""
    reminder, boxes, snap = "", [], {}
    for line in face["text"].split("\n"):
        m = re.match(r"^([IVX]+(?:\s*,\s*[IVX]+)*)\s*[—–-]\s*(.*)$", line)
        if m:
            boxes.append(m.group(2))
            for numeral in m.group(1).split(","):
                snap[ROMAN.get(numeral.strip(), 1)] = len(boxes)
        elif boxes:
            boxes[-1] += "\n" + line
        else:
            reminder = line.strip("()")
    fields = [("chapter_text", f"({rules(reminder)})" if reminder else "")]
    fields += [(f"level_{i}_text", rules(t)) for i, t in enumerate(boxes, 1)]
    count = ["one", "two", "three", "four", "five", "six"][max(len(boxes), 1) - 1]
    styling = {
        "chapter_textboxes": count,
        "snap_chapter_to_box": "".join(f"{snap[k]}," for k in sorted(snap)),
    }
    return fields, styling


def mse_cards(card, es):
    """Lista de (plantilla, campos, estilo). Las de doble cara dan dos cartas."""
    faces = faces_of(card, es)
    layout = card.get("layout")
    rarity = {"mythic": "mythic rare"}.get(card.get("rarity"), card.get("rarity"))

    two = {"adventure": "m15-adventure", "split": "m15-split-fusable", "flip": "m15-flip"}
    if layout in two and len(faces) > 1:
        a, b = faces[0], faces[1]
        fields = _common(a) + _common(b, "_2")
        fields += [("rule_text", rules(a["text"])), ("rule_text_2", rules(b["text"])),
                   ("rarity", rarity)]
        return [(two[layout], fields, {})]

    out = []
    for face in faces:
        fields = _common(face)
        styling = {}
        kind = face["en_type"]
        if "Planeswalker" in kind:
            style = "m15-planeswalker"
            fields += _walker(face)
        elif "Saga" in kind:
            style = "m15-saga"
            extra, styling = _saga(face)
            fields += extra
        else:
            style = "m15"
            if "Battle" in kind:
                style = "m15-mainframe-battles"
                fields.append(("loyalty", face["loyalty"] or ""))
            fields.append(("rule_text", rules(face["text"])))
        fields.append(("rarity", rarity))
        out.append((style, fields, styling))
    return out


def _value(key, value, indent="\t"):
    value = str(value or "")
    if "\n" not in value:
        return f"{indent}{key}: {value}\n"
    return f"{indent}{key}:\n" + "".join(f"{indent}\t{l}\n" for l in value.split("\n"))


def write_set(path, cards, lang):
    out = ["mse_version: 2.6.0\ngame: magic\ngame_version: 2026-11-09\n",
           f"stylesheet: m15\nstylesheet_version: {STYLES['m15']}\n",
           "set_info:\n\tsymbol: \n",
           f"\tcard_language: {'Español' if lang == 'es' else 'English'}\n"]
    for style, fields, styling in cards:
        out.append("card:\n")
        if style != "m15":
            out.append(f"\tstylesheet: {style}\n\tstylesheet_version: {STYLES[style]}\n")
        out.append(f"\thas_styling: {'true' if styling else 'false'}\n")
        if styling:
            out.append("\tstyling_data:\n")
            out += [_value(k, v, "\t\t") for k, v in styling.items()]
        out += [_value(k, v) for k, v in fields]
    out.append("version_control:\n\ttype: none\n")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("set", "﻿" + "".join(out))


def build(names, lang, path, progress=lambda s: None):
    """Crea el set. Devuelve (numero_de_cartas, problemas)."""
    cards, problems, seen = [], [], set()
    for i, name in enumerate(names, 1):
        progress(f"Buscando {i}/{len(names)}: {name}")
        try:
            card, es, note = fetch(name, lang)
        except Exception as e:
            card, es, note = None, None, f"Error: {e}"
        if note:
            problems.append(f"{name}: {note}")
        if card is None or card["name"] in seen:  # mismo nombre en dos idiomas
            continue
        seen.add(card["name"])
        if es and any(f["english_text"] for f in faces_of(card, es)):
            problems.append(f"{name}: parte del texto queda en inglés")
        cards += mse_cards(card, es)
    if cards:
        write_set(path, cards, lang)
    return len(cards), problems


# ---------------------------------------------------------------- ventana

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Mazo a MSE")
        self.geometry("620x720")
        self.minsize(460, 500)
        self.configure(bg=BG)

        head = tk.Frame(self, bg=BG)
        head.pack(fill="x", padx=20, pady=(16, 8))
        tk.Label(head, text="Mazo a MSE", font=FONT_H, bg=BG, fg=FG).pack(side="left")
        self.lang = tk.StringVar(value="es")
        Seg(head, [("Español", "es"), ("English", "en")], self.lang).pack(side="right")

        tk.Label(self, text="Pega tu mazo: una carta por línea, con o sin cantidad",
                 font=FONT, bg=BG, fg=MUTED).pack(anchor="w", padx=20)
        self.btn = Btn(self, "Crear set de MSE", self.start, primary=True)
        self.btn.pack(side="bottom", fill="x", padx=20, pady=(0, 14))
        self.log = tk.Label(self, text="", font=FONT, bg=BG, fg=MUTED, anchor="w",
                            justify="left", wraplength=580)
        self.log.pack(side="bottom", fill="x", padx=20, pady=8)
        self.inp = tk.Text(self, bg=CARD, fg=FG, insertbackground=FG, relief="flat",
                           font=("Segoe UI", 11), undo=True, padx=10, pady=10,
                           highlightthickness=0, selectbackground=ACCENT, height=10)
        self.inp.pack(fill="both", expand=True, padx=20, pady=(6, 0))

    def say(self, text, color=MUTED):
        self.after(0, lambda: self.log.config(text=text, fg=color))

    def start(self):
        names = deck_names(self.inp.get("1.0", "end"))
        if not names:
            self.say("Pega al menos una carta", WARN)
            return
        path = filedialog.asksaveasfilename(
            parent=self, title="Guardar set", initialfile="mazo.mse-set",
            defaultextension=".mse-set", filetypes=[("Set de MSE", "*.mse-set")])
        if not path:
            return
        self.btn.set_enabled(False)
        threading.Thread(target=self.work, args=(names, self.lang.get(), path),
                         daemon=True).start()

    def work(self, names, lang, path):
        try:
            count, problems = build(names, lang, path, self.say)
            text = f"✓ {count} cartas guardadas en {path}" if count else "No se encontró ninguna carta"
            if problems:
                extra = len(problems) - 12
                text += "\n\n" + "\n".join(problems[:12]) + (f"\n… y {extra} más" if extra > 0 else "")
            self.say(text, ERR if not count else (WARN if problems else OK))
        except Exception as e:
            self.say(f"Error: {e}", ERR)
        finally:
            self.after(0, lambda: self.btn.set_enabled(True))


if __name__ == "__main__":
    if len(sys.argv) >= 3:
        with open(sys.argv[1], encoding="utf-8-sig") as fh:
            deck = deck_names(fh.read())
        total, issues = build(deck, sys.argv[3] if len(sys.argv) > 3 else "es", sys.argv[2], print)
        print(f"{total} cartas en {sys.argv[2]}", *issues, sep="\n")
    else:
        _dpi_aware()
        App().mainloop()
