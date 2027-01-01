import base64
import datetime
import gzip
import hashlib
import http.server
import io
import json
import math
import os
import re
import secrets
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

# ==============================================================================
# CONFIGURATION & THÈME ODN DARK TELEMETRY
# ==============================================================================
CONFIG_FILE = "est_esi_config.json"
UI_CONFIG_FILE = "est_ui_config.json"
PROFILES_FILE = "est_fleet_profiles.json"
SESSIONS_FILE = "est_mining_sessions.json"
ESI_CHARS_FILE = "est_esi_characters.json"
ESI_CACHE_FILE = "est_esi_cache.json"
ESI_LEDGER_FILE = "est_esi_mining_ledger.json"
ESI_TYPE_NAMES_CACHE_FILE = "est_type_names_cache.json"
ESI_DEFAULT_CLIENT_ID = "9eb95e486cf84fa4bc2ba330efee514b"
ESI_DEFAULT_CALLBACK = "http://localhost:8080/callback"
ESI_MINING_SCOPES = (
    "esi-skills.read_skills.v1 "
    "esi-assets.read_assets.v1 "
    "esi-industry.read_character_mining.v1"
)

FLEET_PROFILES = {
    "Rorqual Core + Boost": {
        "hw_cycle": "1000",
        "lead_seconds": 300,
        "ov_sys": True,
        "ov_triage": True,
        "ov_hw": True,
        "ov_vol": False,
        "ov_val": True,
        "ov_rate": False,
        "ov_eta": False,
        "ov_alpha": 0.95,
    },
    "Moon R32/R64 Solo": {
        "hw_cycle": "750",
        "lead_seconds": 300,
        "ov_sys": True,
        "ov_triage": True,
        "ov_hw": True,
        "ov_vol": True,
        "ov_val": True,
        "ov_rate": False,
        "ov_eta": False,
        "ov_alpha": 0.92,
    },
    "Glace / Ice Fleet": {
        "hw_cycle": "600",
        "lead_seconds": 600,
        "ov_sys": True,
        "ov_triage": True,
        "ov_hw": True,
        "ov_vol": False,
        "ov_val": False,
        "ov_rate": True,
        "ov_eta": True,
        "ov_alpha": 0.90,
    },
    "Scout / Éclaireur": {
        "hw_cycle": "0",
        "lead_seconds": 300,
        "ov_sys": True,
        "ov_triage": False,
        "ov_hw": False,
        "ov_vol": True,
        "ov_val": True,
        "ov_rate": False,
        "ov_eta": False,
        "ov_alpha": 0.85,
    },
}
TYPES_DB_FILE = "eve_types_lookup.json"
ORE_YIELDS_FILE = "eve_ore_yields_per_m3.json"
ORE_XLSX_FILE = "eve_online_quantites_exactes_par_m3.xlsx"
SDE_BASE_URL = "https://sde.evetech.net/tranquility/latest"
TRIAGE_CYCLE_SECONDS = 300
ALERT_AMBER_SECONDS = 10 * 60   # Seuil jaune (10 min)
ALERT_RED_SECONDS = 5 * 60      # Seuil rouge (5 min)

# Catalogue extensible de thèmes (ajouter une entrée ici suffit pour un futur thème)
THEMES = {
    "Amarr Gold & Deep Obsidian": {
        "BG_MAIN": "#0D0B09",
        "BG_CARD": "#171411",
        "BG_SUB": "#241E17",
        "BG_SCAN": "#0A0806",
        "BORDER": "#5C4724",
        "TEXT_MAIN": "#F8F3E8",
        "TEXT_MUTED": "#B5A588",
        "ACCENT_CYAN": "#D4AF37",
        "ACCENT_GREEN": "#34D399",
        "ACCENT_AMBER": "#FBBF24",
        "ACCENT_RED": "#EF4444",
        "BTN_FG_DARK": "#0D0B09",
        "TREE_SEL": "#3D301A",
    },
    "ODN Dark Telemetry": {
        "BG_MAIN": "#0B1018",
        "BG_CARD": "#121A26",
        "BG_SUB": "#182333",
        "BG_SCAN": "#080C12",
        "BORDER": "#27374D",
        "TEXT_MAIN": "#F8FAFC",
        "TEXT_MUTED": "#94A3B8",
        "ACCENT_CYAN": "#38BDF8",
        "ACCENT_GREEN": "#22C55E",
        "ACCENT_AMBER": "#EAB308",
        "ACCENT_RED": "#EF4444",
        "BTN_FG_DARK": "#0B1018",
        "TREE_SEL": "#1E3A5F",
    },
    "Caldari Tactical Slate": {
        "BG_MAIN": "#0A0F14",
        "BG_CARD": "#111922",
        "BG_SUB": "#1A2532",
        "BG_SCAN": "#070B0F",
        "BORDER": "#3B526B",
        "TEXT_MAIN": "#EFF6FF",
        "TEXT_MUTED": "#9FB3C8",
        "ACCENT_CYAN": "#60A5FA",
        "ACCENT_GREEN": "#2DD4BF",
        "ACCENT_AMBER": "#F59E0B",
        "ACCENT_RED": "#EF4444",
        "BTN_FG_DARK": "#0A0F14",
        "TREE_SEL": "#23384E",
    },
    "Gallente Emerald": {
        "BG_MAIN": "#080E0B",
        "BG_CARD": "#0F1A14",
        "BG_SUB": "#17281F",
        "BG_SCAN": "#050A08",
        "BORDER": "#1F513B",
        "TEXT_MAIN": "#ECFDF5",
        "TEXT_MUTED": "#94B8A7",
        "ACCENT_CYAN": "#10B981",
        "ACCENT_GREEN": "#34D399",
        "ACCENT_AMBER": "#FBBF24",
        "ACCENT_RED": "#EF4444",
        "BTN_FG_DARK": "#080E0B",
        "TREE_SEL": "#1B4332",
    },
    "Minmatar Crimson": {
        "BG_MAIN": "#0F0A0A",
        "BG_CARD": "#1A1212",
        "BG_SUB": "#281B1A",
        "BG_SCAN": "#0A0707",
        "BORDER": "#6B2A26",
        "TEXT_MAIN": "#FEF2F2",
        "TEXT_MUTED": "#C49A96",
        "ACCENT_CYAN": "#EF4444",
        "ACCENT_GREEN": "#22C55E",
        "ACCENT_AMBER": "#F59E0B",
        "ACCENT_RED": "#DC2626",
        "BTN_FG_DARK": "#0F0A0A",
        "TREE_SEL": "#4A1D1B",
    },
    "Blood Raider / Bio-Hazard": {
        "BG_MAIN": "#0A080D",
        "BG_CARD": "#14101A",
        "BG_SUB": "#1F1826",
        "BG_SCAN": "#060508",
        "BORDER": "#7F1D1D",
        "TEXT_MAIN": "#F8FAFC",
        "TEXT_MUTED": "#A89BB5",
        "ACCENT_CYAN": "#10B981",
        "ACCENT_GREEN": "#34D399",
        "ACCENT_AMBER": "#F43F5E",
        "ACCENT_RED": "#EF4444",
        "BTN_FG_DARK": "#0A080D",
        "TREE_SEL": "#45131A",
    },
    "ODN Spécial": {
        "BG_MAIN": "#06080B",
        "BG_CARD": "#0D1218",
        "BG_SUB": "#121922",
        "BG_SCAN": "#040608",
        "BORDER": "#8E9AA8",
        "TEXT_MAIN": "#E6EEF8",
        "TEXT_MUTED": "#9FB0C4",
        "ACCENT_CYAN": "#38A3FF",
        "ACCENT_GREEN": "#34D399",
        "ACCENT_AMBER": "#F5B942",
        "ACCENT_RED": "#E05252",
        "BTN_FG_DARK": "#06080B",
        "TREE_SEL": "#1E334A",
    },
}

DEFAULT_THEME_NAME = "Amarr Gold & Deep Obsidian"

LANG_LABELS = {
    "Français": "fr-FR",
    "English": "en",
    "Québécois": "fr-QC",
}

TECHNICAL_TERMS = {
    "rorqual": "Rorqual",
    "heavy_water": "Heavy Water",
    "cic": "Capital Industrial Core",
    "survey_scanner": "Survey Scanner",
    "isk": "ISK",
}

I18N_MESSAGES = {
    "fr-FR": {
        "serious": {
            "tab_characters": "👥 Personnages",
            "low_cargo": "Soute presque vide : {term} requis.",
            "shutdown_in": "{term} : arrêt dans {sec} s.",
            "status_ok": "Opérationnel.",
            "tab_scanner": "📡 Scanner",
            "tab_options": "⚙ Options",
            "tab_report": "📊 Rapport",
            "lang_section": "Langue & Ton des alertes",
            "lang_label": "Langue :",
            "humor_label": "Mode humour (termes techniques inchangés si décoché)",
            "preview_prefix": "Aperçu",
        },
        "humor": {
            "tab_characters": "👥 Personnages",
            "low_cargo": "La soute sonne creux, sors le {term}.",
            "shutdown_in": "{term} coupe dans {sec} s — réveille-toi !",
            "status_ok": "Tout roule comme sur des rails.",
            "tab_scanner": "📡 Scanner",
            "tab_options": "⚙ Options",
            "tab_report": "📊 Rapport",
            "lang_section": "Langue & Ton des alertes",
            "lang_label": "Langue :",
            "humor_label": "Mode humour (termes techniques inchangés si décoché)",
            "preview_prefix": "Aperçu",
        },
    },
    "en": {
        "serious": {
            "tab_characters": "👥 Characters",
            "low_cargo": "Cargo nearly empty: {term} required.",
            "shutdown_in": "{term}: shutdown in {sec} s.",
            "status_ok": "Operational.",
            "tab_scanner": "📡 Scanner",
            "tab_options": "⚙ Options",
            "tab_report": "📊 Report",
            "lang_section": "Language & Alert Tone",
            "lang_label": "Language:",
            "humor_label": "Humor mode (technical terms unchanged when off)",
            "preview_prefix": "Preview",
        },
        "humor": {
            "tab_characters": "👥 Characters",
            "low_cargo": "Cargo hold is basically a tin can, feed the {term}.",
            "shutdown_in": "{term} drops in {sec} s — move it!",
            "status_ok": "Smooth sailing.",
            "tab_scanner": "📡 Scanner",
            "tab_options": "⚙ Options",
            "tab_report": "📊 Report",
            "lang_section": "Language & Alert Tone",
            "lang_label": "Language:",
            "humor_label": "Humor mode (technical terms unchanged when off)",
            "preview_prefix": "Preview",
        },
    },
    "fr-QC": {
        "serious": {
            "tab_characters": "👥 Personnages",
            "low_cargo": "Soute presque vide : {term} requis.",
            "shutdown_in": "{term} : arrêt dans {sec} s.",
            "status_ok": "Fonctionnel.",
            "tab_scanner": "📡 Scanner",
            "tab_options": "⚙ Options",
            "tab_report": "📊 Rapport",
            "lang_section": "Langue & Ton des alertes",
            "lang_label": "Langue :",
            "humor_label": "Mode humour (termes techniques inchangés si décoché)",
            "preview_prefix": "Aperçu",
        },
        "humor": {
            "low_cargo": "Il reste juste des peanuts dans la soute, amène du {term}.",
            "shutdown_in": "Le {term} ferme dans {sec} s — bouge-toi le popotin !",
            "status_ok": "C’est tiguidou.",
            "tab_scanner": "📡 Scanner",
            "tab_options": "⚙ Options",
            "tab_report": "📊 Rapport",
            "lang_section": "Langue & Ton des alertes",
            "lang_label": "Langue :",
            "humor_label": "Mode humour (termes techniques inchangés si décoché)",
            "preview_prefix": "Aperçu",
        },
    },
}

_ACTIVE_THEME = THEMES[DEFAULT_THEME_NAME]

BG_MAIN = _ACTIVE_THEME["BG_MAIN"]
BG_CARD = _ACTIVE_THEME["BG_CARD"]
BG_SUB = _ACTIVE_THEME["BG_SUB"]
BG_SCAN = _ACTIVE_THEME["BG_SCAN"]
BORDER = _ACTIVE_THEME["BORDER"]
TEXT_MAIN = _ACTIVE_THEME["TEXT_MAIN"]
TEXT_MUTED = _ACTIVE_THEME["TEXT_MUTED"]
ACCENT_CYAN = _ACTIVE_THEME["ACCENT_CYAN"]
ACCENT_GREEN = _ACTIVE_THEME["ACCENT_GREEN"]
ACCENT_AMBER = _ACTIVE_THEME["ACCENT_AMBER"]
ACCENT_RED = _ACTIVE_THEME["ACCENT_RED"]
BTN_FG_DARK = _ACTIVE_THEME["BTN_FG_DARK"]
TREE_SEL = _ACTIVE_THEME["TREE_SEL"]

DEFAULT_SCAN = ""

ORE_KEYWORDS = (
    "arkonor", "bezdnacine", "bistot", "crokite", "dark ochre", "ducinium",
    "eifyrium", "gneiss", "griemeer", "hedbergite", "hemorphite", "hezorime",
    "jaspet", "kernite", "kylixium", "mercoxit", "mordunium", "nocxite",
    "omber", "plagioclase", "prismaticite", "pyroxeres", "rakovene",
    "scordite", "spodumain", "talassonite", "ueganite", "veldspar", "ytirium",
    # Moon ores (R4 - R64)
    "zeolites", "sylvite", "bitumens", "coesite",
    "cobaltite", "euxenite", "titanite", "scheelite",
    "otavite", "sperrylite", "vanadinite", "chromite",
    "carnotite", "zircon", "pollucite", "cinnabar",
    "xenotime", "monazite", "loparite", "ytterbite",
    # Glace
    "icicle", "glacial mass", "white glaze", "blue ice",
    "dark glitter", "gelidus", "krystallos", "glare crust",
)

# type_id EVE Online (Tranquility) — repli si eve_types_lookup.json est absent
ORE_TYPE_IDS = {
    "arkonor": 450,
    "bistot": 1223,
    "crokite": 1229,
    "dark ochre": 1232,
    "gneiss": 1225,
    "griemeer": 46676,
    "griemeer ii-grade": 46677,
    "hedbergite": 21,
    "hemorphite": 1231,
    "jaspet": 1226,
    "kernite": 20,
    "mercoxit": 11396,
    "omber": 1227,
    "plagioclase": 18,
    "pyroxeres": 1224,
    "scordite": 1228,
    "veldspar": 1230,
}

MINERAL_TYPE_IDS = {
    "tritanium": 34,
    "pyerite": 35,
    "mexallon": 36,
    "isogen": 37,
    "nocxium": 38,
    "zydrine": 39,
    "megacyte": 40,
    "morphite": 11399,
    "heavy water": 16272,
    "liquid ozone": 16273,
    "strontium": 16275,
    "oxygen iso.": 17887,
    "helium iso.": 16274,
    "hydrogen iso.": 17889,
    "nitrogen iso.": 17888,
    # Moon materials (R4 - R64)
    "hydrocarbons": 16633,
    "atmospheric gases": 16634,
    "evaporite deposits": 16635,
    "silicates": 16636,
    "tungsten": 16637,
    "titanium": 16638,
    "scandium": 16639,
    "cobalt": 16640,
    "chromium": 16641,
    "vanadium": 16642,
    "cadmium": 16643,
    "platinum": 16644,
    "mercury": 16646,
    "caesium": 16647,
    "hafnium": 16648,
    "technetium": 16649,
    "dysprosium": 16650,
    "neodymium": 16651,
    "promethium": 16652,
    "thulium": 16653,
}

ICON_CACHE_DIR = "eve_mineral_icons"
PRICE_CACHE_FILE = "est_mineral_prices_cache.json"
PRICE_CACHE_TTL_SECONDS = 900  # 15 min
MARKET_HUBS = {
    "Jita": 60003760,
    "Amarr": 60008494,
    "Dodixie": 60011866,
    "Rens": 60004588,
    "Hek": 60005686,
}
MARKET_PRICE_MODES = {
    "Vente (Sell)": "sell",
    "Achat (Buy)": "buy",
}


# Volume unitaire m³ par minerai (181 entrées issues de la liste complète)
ORE_VOLUMES = {
    "arkonor": 16.0,
    "arkonor ii-grade": 16.0,
    "arkonor iii-grade": 16.0,
    "arkonor iv-grade": 16.0,
    "bezdnacine": 16.0,
    "bezdnacine ii-grade": 16.0,
    "bezdnacine iii-grade": 16.0,
    "bistot": 16.0,
    "bistot ii-grade": 16.0,
    "bistot iii-grade": 16.0,
    "bistot iv-grade": 16.0,
    "bitumens": 10.0,
    "carnotite": 10.0,
    "chromite": 10.0,
    "cinnabar": 10.0,
    "cobaltite": 10.0,
    "coesite": 10.0,
    "crokite": 16.0,
    "crokite ii-grade": 16.0,
    "crokite iii-grade": 16.0,
    "crokite iv-grade": 16.0,
    "dark ochre": 8.0,
    "dark ochre ii-grade": 8.0,
    "dark ochre iii-grade": 8.0,
    "dark ochre iv-grade": 8.0,
    "ducinium": 16.0,
    "ducinium ii-grade": 16.0,
    "ducinium iii-grade": 16.0,
    "ducinium iv-grade": 16.0,
    "eifyrium": 16.0,
    "eifyrium ii-grade": 16.0,
    "eifyrium iii-grade": 16.0,
    "eifyrium iv-grade": 16.0,
    "euxenite": 10.0,
    "gneiss": 5.0,
    "gneiss ii-grade": 5.0,
    "gneiss iii-grade": 5.0,
    "gneiss iv-grade": 5.0,
    "griemeer": 0.8,
    "griemeer ii-grade": 0.8,
    "griemeer iii-grade": 0.8,
    "hedbergite": 3.0,
    "hedbergite ii-grade": 3.0,
    "hedbergite iii-grade": 3.0,
    "hedbergite iv-grade": 3.0,
    "hemorphite": 3.0,
    "hemorphite ii-grade": 3.0,
    "hemorphite iii-grade": 3.0,
    "hemorphite iv-grade": 3.0,
    "hezorime": 5.0,
    "hezorime ii-grade": 5.0,
    "hezorime iii-grade": 5.0,
    "jaspet": 2.0,
    "jaspet ii-grade": 2.0,
    "jaspet iii-grade": 2.0,
    "jaspet iv-grade": 2.0,
    "kernite": 1.2,
    "kernite ii-grade": 1.2,
    "kernite iii-grade": 1.2,
    "kernite iv-grade": 1.2,
    "kylixium": 1.2,
    "kylixium ii-grade": 1.2,
    "kylixium iii-grade": 1.2,
    "loparite": 10.0,
    "mercoxit": 40.0,
    "mercoxit ii-grade": 40.0,
    "mercoxit iii-grade": 40.0,
    "monazite": 10.0,
    "mordunium": 0.1,
    "mordunium ii-grade": 0.1,
    "mordunium iii-grade": 0.1,
    "nocxite": 4.0,
    "nocxite ii-grade": 4.0,
    "nocxite iii-grade": 4.0,
    "omber": 0.6,
    "omber ii-grade": 0.6,
    "omber iii-grade": 0.6,
    "omber iv-grade": 0.6,
    "otavite": 10.0,
    "plagioclase": 0.35,
    "plagioclase ii-grade": 0.35,
    "plagioclase iii-grade": 0.35,
    "plagioclase iv-grade": 0.35,
    "pollucite": 10.0,
    "pyroxeres": 0.3,
    "pyroxeres ii-grade": 0.3,
    "pyroxeres iii-grade": 0.3,
    "pyroxeres iv-grade": 0.3,
    "rakovene": 16.0,
    "rakovene ii-grade": 16.0,
    "rakovene iii-grade": 16.0,
    "scheelite": 10.0,
    "scordite": 0.15,
    "scordite ii-grade": 0.15,
    "scordite iii-grade": 0.15,
    "scordite iv-grade": 0.15,
    "sperrylite": 10.0,
    "spodumain": 16.0,
    "spodumain ii-grade": 16.0,
    "spodumain iii-grade": 16.0,
    "spodumain iv-grade": 16.0,
    "sylvite": 10.0,
    "talassonite": 16.0,
    "talassonite ii-grade": 16.0,
    "talassonite iii-grade": 16.0,
    "titanite": 10.0,
    "ueganite": 5.0,
    "ueganite ii-grade": 5.0,
    "ueganite iii-grade": 5.0,
    "vanadinite": 10.0,
    "veldspar": 0.1,
    "veldspar ii-grade": 0.1,
    "veldspar iii-grade": 0.1,
    "veldspar iv-grade": 0.1,
    "xenotime": 10.0,
    "ytirium": 0.6,
    "ytirium ii-grade": 0.6,
    "ytirium iii-grade": 0.6,
    "ytirium iv-grade": 0.6,
    "ytterbite": 10.0,
    "zeolites": 10.0,
    "zircon": 10.0,
}
# Rendement minéral de secours (par lot de 100 unités) si JSON/XLSX absent
ORE_MINERALS = {
    "arkonor": {"Pyerite": 3200.0, "Mexallon": 1200.0, "Megacyte": 120.0},
    "arkonor ii-grade": {"Pyerite": 3360.0, "Mexallon": 1260.0, "Megacyte": 126.0},
    "arkonor iii-grade": {"Pyerite": 3520.0, "Mexallon": 1320.0, "Megacyte": 132.0},
    "arkonor iv-grade": {"Pyerite": 3680.0, "Mexallon": 1380.0, "Megacyte": 138.0},
    "bezdnacine": {"Tritanium": 40000.0, "Isogen": 4800.0, "Megacyte": 128.0},
    "bezdnacine ii-grade": {"Tritanium": 42000.0, "Isogen": 5040.0, "Megacyte": 134.0},
    "bezdnacine iii-grade": {"Tritanium": 44000.0, "Isogen": 5280.0, "Megacyte": 141.0},
    "bistot": {"Pyerite": 3200.0, "Mexallon": 1200.0, "Zydrine": 160.0},
    "bistot ii-grade": {"Pyerite": 3360.0, "Mexallon": 1260.0, "Zydrine": 168.0},
    "bistot iii-grade": {"Pyerite": 3520.0, "Mexallon": 1320.0, "Zydrine": 176.0},
    "bistot iv-grade": {"Pyerite": 3680.0, "Mexallon": 1380.0, "Zydrine": 184.0},
    "bitumens": {"Hydrocarbons": 65.0},
    "bitumens (lavish)": {"Hydrocarbons": 74.75},
    "bitumens (shimmering)": {"Hydrocarbons": 130.0},
    "carnotite": {"Atmospheric Gases": 15.0, "Cobalt": 10.0, "Technetium": 50.0},
    "carnotite (lavish)": {"Atmospheric Gases": 17.25, "Cobalt": 11.5, "Technetium": 57.5},
    "carnotite (shimmering)": {"Atmospheric Gases": 30.0, "Cobalt": 20.0, "Technetium": 100.0},
    "chromite": {"Hydrocarbons": 20.0, "Vanadium": 40.0},
    "chromite (lavish)": {"Hydrocarbons": 23.0, "Vanadium": 46.0},
    "chromite (shimmering)": {"Hydrocarbons": 40.0, "Vanadium": 80.0},
    "cinnabar": {"Hydrocarbons": 15.0, "Tungsten": 10.0, "Mercury": 50.0},
    "cinnabar (lavish)": {"Hydrocarbons": 17.25, "Tungsten": 11.5, "Mercury": 57.5},
    "cinnabar (shimmering)": {"Hydrocarbons": 30.0, "Tungsten": 20.0, "Mercury": 100.0},
    "cobaltite": {"Cobalt": 40.0},
    "cobaltite (lavish)": {"Cobalt": 46.0},
    "cobaltite (shimmering)": {"Cobalt": 80.0},
    "coesite": {"Silicates": 65.0},
    "coesite (lavish)": {"Silicates": 74.75},
    "coesite (shimmering)": {"Silicates": 130.0},
    "crokite": {"Pyerite": 800.0, "Mexallon": 2000.0, "Nocxium": 800.0},
    "crokite ii-grade": {"Pyerite": 840.0, "Mexallon": 2100.0, "Nocxium": 840.0},
    "crokite iii-grade": {"Pyerite": 880.0, "Mexallon": 2200.0, "Nocxium": 880.0},
    "crokite iv-grade": {"Pyerite": 920.0, "Mexallon": 2300.0, "Nocxium": 920.0},
    "dark ochre": {"Mexallon": 1360.0, "Isogen": 1200.0, "Nocxium": 320.0},
    "dark ochre ii-grade": {"Mexallon": 1428.0, "Isogen": 1260.0, "Nocxium": 336.0},
    "dark ochre iii-grade": {"Mexallon": 1496.0, "Isogen": 1320.0, "Nocxium": 352.0},
    "dark ochre iv-grade": {"Mexallon": 1564.0, "Isogen": 1380.0, "Nocxium": 368.0},
    "ducinium": {"Megacyte": 170.0},
    "ducinium ii-grade": {"Megacyte": 178.0},
    "ducinium iii-grade": {"Megacyte": 187.0},
    "ducinium iv-grade": {"Megacyte": 195.0},
    "eifyrium": {"Zydrine": 266.0},
    "eifyrium ii-grade": {"Zydrine": 279.0},
    "eifyrium iii-grade": {"Zydrine": 293.0},
    "eifyrium iv-grade": {"Zydrine": 306.0},
    "euxenite": {"Scandium": 40.0},
    "euxenite (lavish)": {"Scandium": 46.0},
    "euxenite (shimmering)": {"Scandium": 80.0},
    "gneiss": {"Pyerite": 2000.0, "Mexallon": 1500.0, "Isogen": 800.0},
    "gneiss ii-grade": {"Pyerite": 2100.0, "Mexallon": 1575.0, "Isogen": 840.0},
    "gneiss iii-grade": {"Pyerite": 2200.0, "Mexallon": 1650.0, "Isogen": 880.0},
    "gneiss iv-grade": {"Pyerite": 2300.0, "Mexallon": 1725.0, "Isogen": 920.0},
    "griemeer": {"Tritanium": 250.0, "Isogen": 80.0},
    "griemeer ii-grade": {"Tritanium": 262.0, "Isogen": 84.0},
    "griemeer iii-grade": {"Tritanium": 275.0, "Isogen": 88.0},
    "hedbergite": {"Pyerite": 450.0, "Nocxium": 120.0},
    "hedbergite ii-grade": {"Pyerite": 472.0, "Nocxium": 126.0},
    "hedbergite iii-grade": {"Pyerite": 495.0, "Nocxium": 132.0},
    "hedbergite iv-grade": {"Pyerite": 518.0, "Nocxium": 138.0},
    "hemorphite": {"Isogen": 240.0, "Nocxium": 90.0},
    "hemorphite ii-grade": {"Isogen": 252.0, "Nocxium": 94.0},
    "hemorphite iii-grade": {"Isogen": 264.0, "Nocxium": 99.0},
    "hemorphite iv-grade": {"Isogen": 276.0, "Nocxium": 103.0},
    "hezorime": {"Tritanium": 2000.0, "Isogen": 120.0, "Zydrine": 60.0},
    "hezorime ii-grade": {"Tritanium": 2100.0, "Isogen": 126.0, "Zydrine": 63.0},
    "hezorime iii-grade": {"Tritanium": 2200.0, "Isogen": 132.0, "Zydrine": 66.0},
    "jaspet": {"Mexallon": 150.0, "Nocxium": 50.0},
    "jaspet ii-grade": {"Mexallon": 158.0, "Nocxium": 52.0},
    "jaspet iii-grade": {"Mexallon": 165.0, "Nocxium": 55.0},
    "jaspet iv-grade": {"Mexallon": 172.0, "Nocxium": 57.0},
    "kernite": {"Mexallon": 60.0, "Isogen": 120.0},
    "kernite ii-grade": {"Mexallon": 63.0, "Isogen": 126.0},
    "kernite iii-grade": {"Mexallon": 66.0, "Isogen": 132.0},
    "kernite iv-grade": {"Mexallon": 69.0, "Isogen": 138.0},
    "kylixium": {"Tritanium": 300.0, "Pyerite": 200.0, "Mexallon": 550.0},
    "kylixium ii-grade": {"Tritanium": 315.0, "Pyerite": 210.0, "Mexallon": 578.0},
    "kylixium iii-grade": {"Tritanium": 330.0, "Pyerite": 220.0, "Mexallon": 605.0},
    "loparite": {"Scandium": 10.0, "Platinum": 20.0, "Promethium": 40.0},
    "loparite (lavish)": {"Scandium": 11.5, "Platinum": 23.0, "Promethium": 46.0},
    "loparite (shimmering)": {"Scandium": 20.0, "Platinum": 40.0, "Promethium": 80.0},
    "mercoxit": {"Morphite": 140.0},
    "mercoxit ii-grade": {"Morphite": 147.0},
    "mercoxit iii-grade": {"Morphite": 154.0},
    "monazite": {"Tungsten": 10.0, "Chromium": 20.0, "Neodymium": 40.0},
    "monazite (lavish)": {"Tungsten": 11.5, "Chromium": 23.0, "Neodymium": 46.0},
    "monazite (shimmering)": {"Tungsten": 20.0, "Chromium": 40.0, "Neodymium": 80.0},
    "mordunium": {"Pyerite": 97.0},
    "mordunium ii-grade": {"Pyerite": 102.0},
    "mordunium iii-grade": {"Pyerite": 107.0},
    "nocxite": {"Tritanium": 900.0, "Pyerite": 150.0, "Nocxium": 105.0},
    "nocxite ii-grade": {"Tritanium": 945.0, "Pyerite": 158.0, "Nocxium": 110.0},
    "nocxite iii-grade": {"Tritanium": 990.0, "Pyerite": 165.0, "Nocxium": 116.0},
    "omber": {"Pyerite": 90.0, "Isogen": 75.0},
    "omber ii-grade": {"Pyerite": 94.0, "Isogen": 79.0},
    "omber iii-grade": {"Pyerite": 99.0, "Isogen": 82.0},
    "omber iv-grade": {"Pyerite": 103.0, "Isogen": 86.0},
    "otavite": {"Atmospheric Gases": 20.0, "Cadmium": 40.0},
    "otavite (lavish)": {"Atmospheric Gases": 23.0, "Cadmium": 46.0},
    "otavite (shimmering)": {"Atmospheric Gases": 40.0, "Cadmium": 80.0},
    "plagioclase": {"Tritanium": 175.0, "Mexallon": 70.0},
    "plagioclase ii-grade": {"Tritanium": 184.0, "Mexallon": 74.0},
    "plagioclase iii-grade": {"Tritanium": 193.0, "Mexallon": 77.0},
    "plagioclase iv-grade": {"Tritanium": 201.0, "Mexallon": 80.0},
    "pollucite": {"Evaporite Deposits": 15.0, "Scandium": 10.0, "Caesium": 50.0},
    "pollucite (lavish)": {"Evaporite Deposits": 17.25, "Scandium": 11.5, "Caesium": 57.5},
    "pollucite (shimmering)": {"Evaporite Deposits": 30.0, "Scandium": 20.0, "Caesium": 100.0},
    "pyroxeres": {"Pyerite": 90.0, "Mexallon": 30.0},
    "pyroxeres ii-grade": {"Pyerite": 94.0, "Mexallon": 32.0},
    "pyroxeres iii-grade": {"Pyerite": 99.0, "Mexallon": 33.0},
    "pyroxeres iv-grade": {"Pyerite": 103.0, "Mexallon": 34.0},
    "rakovene": {"Tritanium": 40000.0, "Isogen": 3200.0, "Zydrine": 200.0},
    "rakovene ii-grade": {"Tritanium": 42000.0, "Isogen": 3360.0, "Zydrine": 210.0},
    "rakovene iii-grade": {"Tritanium": 44000.0, "Isogen": 3520.0, "Zydrine": 220.0},
    "scheelite": {"Tungsten": 40.0},
    "scheelite (lavish)": {"Tungsten": 46.0},
    "scheelite (shimmering)": {"Tungsten": 80.0},
    "scordite": {"Tritanium": 150.0, "Pyerite": 110.0},
    "scordite ii-grade": {"Tritanium": 158.0, "Pyerite": 116.0},
    "scordite iii-grade": {"Tritanium": 165.0, "Pyerite": 121.0},
    "scordite iv-grade": {"Tritanium": 172.0, "Pyerite": 126.0},
    "sperrylite": {"Evaporite Deposits": 20.0, "Chromium": 40.0},
    "sperrylite (lavish)": {"Evaporite Deposits": 23.0, "Chromium": 46.0},
    "sperrylite (shimmering)": {"Evaporite Deposits": 40.0, "Chromium": 80.0},
    "spodumain": {"Tritanium": 48000.0, "Isogen": 1000.0, "Nocxium": 160.0, "Zydrine": 80.0, "Megacyte": 40.0},
    "spodumain ii-grade": {"Tritanium": 50400.0, "Isogen": 1050.0, "Nocxium": 168.0, "Zydrine": 84.0, "Megacyte": 42.0},
    "spodumain iii-grade": {"Tritanium": 52800.0, "Isogen": 1100.0, "Nocxium": 176.0, "Zydrine": 88.0, "Megacyte": 44.0},
    "spodumain iv-grade": {"Tritanium": 55200.0, "Isogen": 1150.0, "Nocxium": 184.0, "Zydrine": 92.0, "Megacyte": 46.0},
    "sylvite": {"Evaporite Deposits": 65.0},
    "sylvite (lavish)": {"Evaporite Deposits": 74.75},
    "sylvite (shimmering)": {"Evaporite Deposits": 130.0},
    "talassonite": {"Tritanium": 40000.0, "Nocxium": 960.0, "Megacyte": 32.0},
    "talassonite ii-grade": {"Tritanium": 42000.0, "Nocxium": 1008.0, "Megacyte": 34.0},
    "talassonite iii-grade": {"Tritanium": 44000.0, "Nocxium": 1056.0, "Megacyte": 35.0},
    "titanite": {"Titanium": 40.0},
    "titanite (lavish)": {"Titanium": 46.0},
    "titanite (shimmering)": {"Titanium": 80.0},
    "ueganite": {"Tritanium": 800.0, "Megacyte": 40.0},
    "ueganite ii-grade": {"Tritanium": 840.0, "Megacyte": 42.0},
    "ueganite iii-grade": {"Tritanium": 880.0, "Megacyte": 44.0},
    "vanadinite": {"Silicates": 20.0, "Platinum": 40.0},
    "vanadinite (lavish)": {"Silicates": 23.0, "Platinum": 46.0},
    "vanadinite (shimmering)": {"Silicates": 40.0, "Platinum": 80.0},
    "veldspar": {"Tritanium": 400.0},
    "veldspar ii-grade": {"Tritanium": 420.0},
    "veldspar iii-grade": {"Tritanium": 440.0},
    "veldspar iv-grade": {"Tritanium": 460.0},
    "xenotime": {"Cobalt": 10.0, "Vanadium": 20.0, "Dysprosium": 40.0},
    "xenotime (lavish)": {"Cobalt": 11.5, "Vanadium": 23.0, "Dysprosium": 46.0},
    "xenotime (shimmering)": {"Cobalt": 20.0, "Vanadium": 40.0, "Dysprosium": 80.0},
    "ytirium": {"Isogen": 240.0},
    "ytirium ii-grade": {"Isogen": 252.0},
    "ytirium iii-grade": {"Isogen": 264.0},
    "ytirium iv-grade": {"Isogen": 276.0},
    "ytterbite": {"Titanium": 10.0, "Cadmium": 20.0, "Thulium": 40.0},
    "ytterbite (lavish)": {"Titanium": 11.5, "Cadmium": 23.0, "Thulium": 46.0},
    "ytterbite (shimmering)": {"Titanium": 20.0, "Cadmium": 40.0, "Thulium": 80.0},
    "zeolites": {"Atmospheric Gases": 65.0},
    "zeolites (lavish)": {"Atmospheric Gases": 74.75},
    "zeolites (shimmering)": {"Atmospheric Gases": 130.0},
    "zircon": {"Silicates": 15.0, "Titanium": 10.0, "Hafnium": 50.0},
    "zircon (lavish)": {"Silicates": 17.25, "Titanium": 11.5, "Hafnium": 57.5},
    "zircon (shimmering)": {"Silicates": 30.0, "Titanium": 20.0, "Hafnium": 100.0},
}

def fmt_int(val):
    return f"{int(round(val)):,}".replace(",", " ")


def fmt_float(val, decimals=2):
    return f"{val:,.{decimals}f}".replace(",", " ")


def fmt_isk_m3(val):
    return f"{val:,.2f}".replace(",", " ")


def fmt_signed_int(val):
    if val > 0:
        return f"+{int(round(val)):,}".replace(",", " ")
    if val < 0:
        return f"-{int(round(abs(val))):,}".replace(",", " ")
    return "0"


def fmt_signed_float(val, decimals=2):
    if val > 0:
        return f"+{val:,.{decimals}f}".replace(",", " ")
    if val < 0:
        return f"-{abs(val):,.{decimals}f}".replace(",", " ")
    return f"{0:.{decimals}f}"


def fmt_signed_duration(seconds):
    sign = "+" if seconds > 0 else "-"
    sec_abs = int(round(abs(seconds)))
    h, rem = divmod(sec_abs, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{sign}{h}h {m:02d}m {s:02d}s"
    return f"{sign}{m:02d}m {s:02d}s"



def fetch_fuzzwork_mineral_prices(type_ids, station_id=60003760, force_refresh=False):
    """Récupère les prix publics (sell/buy percentile & min/max) via Fuzzwork sans clé API."""
    now = time.time()
    clean_ids = sorted({int(t) for t in type_ids if t is not None and int(t) > 0})
    if not clean_ids:
        return {}

    cache_key = str(station_id)
    if not force_refresh and os.path.exists(PRICE_CACHE_FILE):
        try:
            with open(PRICE_CACHE_FILE, "r", encoding="utf-8") as f:
                cache_data = json.load(f)
            hub_entry = (cache_data.get("hubs") or {}).get(cache_key)
            if hub_entry and (now - float(hub_entry.get("ts", 0))) < PRICE_CACHE_TTL_SECONDS:
                prices = hub_entry.get("prices") or {}
                if all(str(t) in prices for t in clean_ids):
                    return {int(k): v for k, v in prices.items()}
        except Exception:
            pass

    ids_param = ",".join(str(t) for t in clean_ids)
    url = f"https://market.fuzzwork.co.uk/aggregates/?station={station_id}&types={ids_param}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "EST-Mining-Calc/v12_4",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    prices_out = {}
    for tid in clean_ids:
        row = payload.get(str(tid)) or {}
        sell_b = row.get("sell") or {}
        buy_b = row.get("buy") or {}
        sell_val = float(sell_b.get("percentile") or sell_b.get("min") or 0.0)
        buy_val = float(buy_b.get("percentile") or buy_b.get("max") or 0.0)
        prices_out[str(tid)] = {"sell": sell_val, "buy": buy_val}

    try:
        cache_data = {}
        if os.path.exists(PRICE_CACHE_FILE):
            with open(PRICE_CACHE_FILE, "r", encoding="utf-8") as f:
                cache_data = json.load(f)
        if not isinstance(cache_data, dict):
            cache_data = {}
        hubs = cache_data.setdefault("hubs", {})
        hubs[cache_key] = {"ts": now, "prices": prices_out}
        with open(PRICE_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache_data, f, indent=2)
    except Exception:
        pass

    return {int(k): v for k, v in prices_out.items()}

def normalize_ore_name(name):
    return re.sub(r"\s+", " ", str(name).strip().lower())


def _try_build_yields_from_xlsx(xlsx_path=ORE_XLSX_FILE, out_json=ORE_YIELDS_FILE):
    if not os.path.exists(xlsx_path):
        return {}, {}
    try:
        import pandas as pd

        df_raw = pd.read_excel(xlsx_path, sheet_name="Quantités par m3 (Exact)", header=1)
        df = df_raw[df_raw["Minerai (avec grade)"].notna()].copy()

        mineral_cols = [
            "Tritanium", "Pyerite", "Mexallon", "Isogen",
            "Nocxium", "Zydrine", "Megacyte", "Morphite",
        ]
        ice_cols = [
            "Heavy Water / m³", "Liquid Ozone / m³", "Strontium / m³",
            "Oxygen Iso. / m³", "Helium Iso. / m³", "Hydrogen Iso. / m³", "Nitrogen Iso. / m³",
        ]

        vols = {}
        yields = {}
        for _, row in df.iterrows():
            key = normalize_ore_name(row["Minerai (avec grade)"])
            vol = row.get("Vol. (m³/u)")
            if pd.notna(vol) and float(vol) > 0:
                vols[key] = float(vol)

            entry = {}
            for col in mineral_cols:
                val = row.get(col)
                if pd.notna(val) and float(val) != 0:
                    entry[col] = float(val)
            for col in ice_cols:
                val = row.get(col)
                if pd.notna(val) and float(val) != 0:
                    entry[col.replace(" / m³", "")] = float(val)
            if entry:
                yields[key] = entry

        if yields:
            with open(out_json, "w", encoding="utf-8") as f:
                json.dump(
                    {"unit": "per_m3", "ore_volumes_m3": vols, "ore_yields_per_m3": yields},
                    f,
                    indent=2,
                    ensure_ascii=False,
                )
        return vols, yields
    except Exception:
        return {}, {}


def load_ore_yields_db(path=ORE_YIELDS_FILE):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                vols = {
                    normalize_ore_name(k): float(v)
                    for k, v in (data.get("ore_volumes_m3") or {}).items()
                    if v is not None and float(v) > 0
                }
                yields = {
                    normalize_ore_name(k): v
                    for k, v in (data.get("ore_yields_per_m3") or {}).items()
                    if isinstance(v, dict)
                }
                return vols, yields
        except Exception:
            pass
    return _try_build_yields_from_xlsx(ORE_XLSX_FILE, path)


def load_types_lookup(path=TYPES_DB_FILE):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            return {}
        return {
            normalize_ore_name(k): v
            for k, v in raw.items()
            if isinstance(v, dict)
        }
    except Exception:
        return {}


def resolve_ore_name(name, lookup, fallback_ids, fallback_vols):
    key = normalize_ore_name(name)
    entry = lookup.get(key)
    if entry and entry.get("type_id") is not None:
        try:
            type_id = int(entry["type_id"])
            vol_raw = entry.get("volume_m3")
            vol_unit = (
                float(vol_raw)
                if vol_raw is not None and float(vol_raw) > 0
                else float(fallback_vols.get(key, ORE_VOLUMES.get(key, 10.0)))
            )
            return type_id, vol_unit
        except (TypeError, ValueError):
            pass

    fallback_id = fallback_ids.get(key)
    if isinstance(fallback_id, int) and fallback_id > 0:
        return fallback_id, float(fallback_vols.get(key, ORE_VOLUMES.get(key, 10.0)))

    return None, float(fallback_vols.get(key, ORE_VOLUMES.get(key, 10.0)))


def _extract_sde_name(obj):
    name = obj.get("name")
    if isinstance(name, dict):
        return name.get("en") or ""
    return str(name or "")


def _extract_sde_volume(obj):
    for key in ("volume", "packagedVolume"):
        val = obj.get(key)
        if isinstance(val, (int, float)) and val > 0:
            return float(val)
    return 10.0


def build_types_lookup_from_sde(out_path=TYPES_DB_FILE):
    url = f"{SDE_BASE_URL}/types.jsonl"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "EST-Mining-Calc/v12_4",
            "Accept-Encoding": "gzip",
        },
    )
    lookup = {}

    with urllib.request.urlopen(req, timeout=60) as resp:
        encoding = (resp.headers.get("Content-Encoding") or "").lower()
        magic = resp.peek(2) if hasattr(resp, "peek") else b""

        if "gzip" in encoding or magic.startswith(b"\x1f\x8b") or url.endswith(".gz"):
            stream = gzip.GzipFile(fileobj=resp)
        else:
            stream = resp

        text_stream = io.TextIOWrapper(stream, encoding="utf-8", errors="replace")
        for raw_line in text_stream:
            line = raw_line.strip()
            if not line:
                continue
            row = json.loads(line)
            if not row.get("published", True):
                continue
            key = normalize_ore_name(_extract_sde_name(row))
            if not key or not any(kw in key for kw in ORE_KEYWORDS):
                continue
            type_id = row.get("_key") or row.get("typeID") or row.get("id")
            if type_id is None:
                continue
            lookup[key] = {
                "type_id": int(type_id),
                "volume_m3": _extract_sde_volume(row),
                "group_id": row.get("groupID") or row.get("group_id"),
            }

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(lookup, f, indent=2, ensure_ascii=False)
    return lookup


# ==============================================================================
# CLIENT EVE SSO (OAuth 2.0 + PKCE) — CONSERVÉ POUR RÉACTIVATION ULTÉRIEURE
# ==============================================================================
class EveSsoClient:
    AUTH_URL = "https://login.eveonline.com/v2/oauth/authorize/"
    TOKEN_URL = "https://login.eveonline.com/v2/oauth/token"
    VERIFY_URL = "https://esi.evetech.net/verify/"
    SCOPES = (
        "esi-location.read_location.v1 "
        "esi-location.read_ship_type.v1 "
        "esi-universe.read_structures.v1"
    )

    def __init__(self):
        self.client_id = ""
        self.redirect_uri = "http://localhost:8080/callback"
        self.access_token = None
        self.refresh_token = None
        self.character_name = None
        self.character_id = None
        self.load_config()

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.client_id = data.get("client_id", "")
                    self.redirect_uri = data.get("redirect_uri", self.redirect_uri)
                    self.refresh_token = data.get("refresh_token")
                    self.character_name = data.get("character_name")
                    self.character_id = data.get("character_id")
            except Exception:
                pass

    def save_config(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "client_id": self.client_id,
                        "redirect_uri": self.redirect_uri,
                        "refresh_token": self.refresh_token,
                        "character_name": self.character_name,
                        "character_id": self.character_id,
                    },
                    f,
                    indent=2,
                )
        except Exception:
            pass

    def clear_session(self):
        self.access_token = None
        self.refresh_token = None
        self.character_name = None
        self.character_id = None
        self.save_config()

    def refresh_access_token(self):
        if not self.client_id or not self.refresh_token:
            return False
        try:
            data = urllib.parse.urlencode(
                {
                    "grant_type": "refresh_token",
                    "refresh_token": self.refresh_token,
                    "client_id": self.client_id,
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                self.TOKEN_URL,
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                tok = json.loads(resp.read().decode("utf-8"))
            self.access_token = tok["access_token"]
            if tok.get("refresh_token"):
                self.refresh_token = tok["refresh_token"]
                self.save_config()
            return True
        except Exception:
            return False

    def start_pkce_login(self, on_success, on_error):
        if not self.client_id:
            on_error("Veuillez renseigner votre Client ID EVE Developers.")
            return

        code_verifier = secrets.token_urlsafe(64)
        digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
        code_challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
        state = secrets.token_urlsafe(16)

        parsed_uri = urllib.parse.urlparse(self.redirect_uri)
        port = parsed_uri.port or 8080
        received = {"code": None, "error": None}

        class CallbackHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self_h):
                qs = urllib.parse.parse_qs(urllib.parse.urlparse(self_h.path).query)
                if "code" in qs:
                    received["code"] = qs["code"][0]
                    body = b"<h2>Connexion EVE SSO reussie. Vous pouvez fermer cet onglet.</h2>"
                else:
                    received["error"] = qs.get("error", ["Erreur inconnue"])[0]
                    body = b"<h2>Echec de la connexion EVE SSO.</h2>"
                self_h.send_response(200)
                self_h.send_header("Content-Type", "text/html; charset=utf-8")
                self_h.end_headers()
                self_h.wfile.write(body)

            def log_message(self_h, format, *args):
                return

        def worker():
            try:
                server = http.server.HTTPServer(("localhost", port), CallbackHandler)
                server.timeout = 120
                params = {
                    "response_type": "code",
                    "redirect_uri": self.redirect_uri,
                    "client_id": self.client_id,
                    "scope": self.SCOPES,
                    "state": state,
                    "code_challenge": code_challenge,
                    "code_challenge_method": "S256",
                }
                url = f"{self.AUTH_URL}?{urllib.parse.urlencode(params)}"
                webbrowser.open(url)
                server.handle_request()
                server.server_close()

                if received["error"] or not received["code"]:
                    on_error(received["error"] or "Timeout ou annulation.")
                    return

                data = urllib.parse.urlencode(
                    {
                        "grant_type": "authorization_code",
                        "code": received["code"],
                        "client_id": self.client_id,
                        "code_verifier": code_verifier,
                    }
                ).encode("utf-8")
                req = urllib.request.Request(
                    self.TOKEN_URL,
                    data=data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
                with urllib.request.urlopen(req, timeout=15) as resp:
                    tok = json.loads(resp.read().decode("utf-8"))
                self.access_token = tok["access_token"]
                self.refresh_token = tok.get("refresh_token")

                vreq = urllib.request.Request(
                    self.VERIFY_URL,
                    headers={"Authorization": f"Bearer {self.access_token}"},
                )
                with urllib.request.urlopen(vreq, timeout=15) as vresp:
                    vinfo = json.loads(vresp.read().decode("utf-8"))
                self.character_name = vinfo.get("CharacterName")
                self.character_id = vinfo.get("CharacterID")
                self.save_config()
                on_success(self.character_name)
            except Exception as exc:
                on_error(str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def fetch_current_system(self):
        if not self.character_id:
            return None
        if not self.access_token and not self.refresh_access_token():
            return None
        try:
            loc_url = (
                f"https://esi.evetech.net/latest/characters/{self.character_id}/location/"
                "?datasource=tranquility"
            )
            req = urllib.request.Request(
                loc_url, headers={"Authorization": f"Bearer {self.access_token}"}
            )
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    loc = json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as err:
                if err.code == 401 and self.refresh_access_token():
                    req = urllib.request.Request(
                        loc_url, headers={"Authorization": f"Bearer {self.access_token}"}
                    )
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        loc = json.loads(resp.read().decode("utf-8"))
                else:
                    raise

            sys_id = loc.get("solar_system_id")
            if not sys_id:
                return None
            sys_url = (
                f"https://esi.evetech.net/latest/universe/systems/{sys_id}/"
                "?datasource=tranquility"
            )
            with urllib.request.urlopen(sys_url, timeout=10) as sresp:
                sinfo = json.loads(sresp.read().decode("utf-8"))
            return sinfo.get("name")
        except Exception:
            return None


# ==============================================================================
# APPLICATION PRINCIPALE
# ==============================================================================

class EsiMultiCharManager:
    AUTH_URL = "https://login.eveonline.com/v2/oauth/authorize/"
    TOKEN_URL = "https://login.eveonline.com/v2/oauth/token"
    VERIFY_URL = "https://esi.evetech.net/verify/"
    ESI_BASE = "https://esi.evetech.net/latest"

    def __init__(self, client_id=ESI_DEFAULT_CLIENT_ID, redirect_uri=ESI_DEFAULT_CALLBACK):
        self.client_id = (client_id or ESI_DEFAULT_CLIENT_ID).strip()
        self.redirect_uri = (redirect_uri or ESI_DEFAULT_CALLBACK).strip()
        self.characters = {}
        self.active_char_id = None
        self.cache = {}
        self.ledger = {}        # {char_id_str: [row, ...]}
        self.type_names = {}    # {type_id_str: name}
        self.load_all()

    def load_all(self):
        if os.path.exists(ESI_CHARS_FILE):
            try:
                with open(ESI_CHARS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    self.client_id = data.get("client_id") or self.client_id
                    self.redirect_uri = data.get("redirect_uri") or self.redirect_uri
                    self.active_char_id = data.get("active_char_id")
                    chars = data.get("characters") or {}
                    if isinstance(chars, dict):
                        self.characters = {str(k): v for k, v in chars.items() if isinstance(v, dict)}
            except Exception:
                pass

        if not self.characters and os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    legacy = json.load(f)
                cid = legacy.get("character_id")
                rtok = legacy.get("refresh_token")
                if cid and rtok:
                    sid = str(cid)
                    self.characters[sid] = {
                        "character_id": int(cid),
                        "character_name": legacy.get("character_name") or f"Char {sid}",
                        "refresh_token": rtok,
                        "access_token": None,
                        "expires_at": 0.0,
                        "scopes": ESI_MINING_SCOPES,
                        "last_sync": "—",
                        "last_error": "",
                    }
                    self.active_char_id = sid
                    self.save_characters()
            except Exception:
                pass

        if os.path.exists(ESI_CACHE_FILE):
            try:
                with open(ESI_CACHE_FILE, "r", encoding="utf-8") as f:
                    c = json.load(f)
                if isinstance(c, dict):
                    self.cache = c
            except Exception:
                pass
        if os.path.exists(ESI_LEDGER_FILE):
            try:
                with open(ESI_LEDGER_FILE, "r", encoding="utf-8") as f:
                    lg = json.load(f)
                if isinstance(lg, dict):
                    self.ledger = {str(k): v for k, v in lg.items() if isinstance(v, list)}
            except Exception:
                pass
        if os.path.exists(ESI_TYPE_NAMES_CACHE_FILE):
            try:
                with open(ESI_TYPE_NAMES_CACHE_FILE, "r", encoding="utf-8") as f:
                    tn = json.load(f)
                if isinstance(tn, dict):
                    self.type_names = {str(k): str(v) for k, v in tn.items()}
            except Exception:
                pass

    def save_characters(self):
        try:
            with open(ESI_CHARS_FILE, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "client_id": self.client_id,
                        "redirect_uri": self.redirect_uri,
                        "active_char_id": self.active_char_id,
                        "characters": self.characters,
                    },
                    f,
                    indent=2,
                    ensure_ascii=False,
                )
        except Exception:
            pass

    def save_cache(self):
        try:
            with open(ESI_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(self.cache, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def save_ledger(self):
        try:
            with open(ESI_LEDGER_FILE, "w", encoding="utf-8") as f:
                json.dump(self.ledger, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def save_type_names(self):
        try:
            with open(ESI_TYPE_NAMES_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(self.type_names, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    @staticmethod
    def _ledger_row_key(row):
        return (
            str(row.get("date") or ""),
            int(row.get("type_id") or 0),
            int(row.get("solar_system_id") or 0),
            round(float(row.get("quantity") or 0.0), 4),
        )

    def merge_mining_rows(self, char_id, rows):
        sid = str(char_id)
        existing = list(self.ledger.get(sid) or [])
        seen = {self._ledger_row_key(r) for r in existing if isinstance(r, dict)}
        added = 0
        for r in (rows or []):
            if not isinstance(r, dict):
                continue
            norm = {
                "date": str(r.get("date") or "")[:10],
                "type_id": int(r.get("type_id") or 0),
                "solar_system_id": int(r.get("solar_system_id") or 0),
                "quantity": float(r.get("quantity") or 0.0),
            }
            k = self._ledger_row_key(norm)
            if k not in seen:
                seen.add(k)
                existing.append(norm)
                added += 1
        existing.sort(key=lambda x: (x.get("date", ""), x.get("type_id", 0)))
        self.ledger[sid] = existing
        self.save_ledger()
        return existing, added

    def resolve_type_names(self, type_ids, local_lookup=None):
        missing = []
        rev_local = {}
        if isinstance(local_lookup, dict):
            for name, meta in local_lookup.items():
                if isinstance(meta, dict) and meta.get("type_id"):
                    rev_local[int(meta["type_id"])] = str(name).title()
        for tid in sorted({int(t) for t in (type_ids or []) if t and int(t) > 0}):
            stid = str(tid)
            if stid in self.type_names:
                continue
            if tid in rev_local:
                self.type_names[stid] = rev_local[tid]
            else:
                missing.append(tid)
        if missing:
            for i in range(0, len(missing), 500):
                chunk = missing[i:i + 500]
                try:
                    req = urllib.request.Request(
                        f"{self.ESI_BASE}/universe/names/?datasource=tranquility",
                        data=json.dumps(chunk).encode("utf-8"),
                        headers={
                            "Content-Type": "application/json",
                            "User-Agent": "EST-Mining-Calc/v12_5",
                            "Accept": "application/json",
                        },
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=15) as resp:
                        items = json.loads(resp.read().decode("utf-8"))
                    if isinstance(items, list):
                        for it in items:
                            if isinstance(it, dict) and it.get("id") and it.get("name"):
                                self.type_names[str(int(it["id"]))] = str(it["name"])
                except Exception:
                    break
        self.save_type_names()
        return self.type_names

    def remove_character(self, char_id):
        sid = str(char_id)
        self.characters.pop(sid, None)
        self.cache.pop(sid, None)
        self.ledger.pop(sid, None)
        self.save_ledger()
        if self.active_char_id == sid:
            self.active_char_id = next(iter(self.characters.keys()), None)
        self.save_characters()
        self.save_cache()

    def set_active_character(self, char_id):
        sid = str(char_id)
        if sid in self.characters:
            self.active_char_id = sid
            self.save_characters()

    def add_character_pkce(self, on_success, on_error, scopes=ESI_MINING_SCOPES):
        client_id = (self.client_id or "").strip()
        if not client_id:
            on_error("Client ID EVE SSO manquant.")
            return

        code_verifier = secrets.token_urlsafe(64)
        digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
        code_challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
        state = secrets.token_urlsafe(16)

        parsed = urllib.parse.urlparse(self.redirect_uri)
        port = parsed.port or 8080
        received = {"code": None, "error": None}

        class CallbackHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self_h):
                qs = urllib.parse.parse_qs(urllib.parse.urlparse(self_h.path).query)
                if "code" in qs:
                    received["code"] = qs["code"][0]
                    body = b"<h2>Connexion EVE SSO reussie. Vous pouvez fermer cet onglet.</h2>"
                else:
                    received["error"] = qs.get("error", ["Erreur inconnue"])[0]
                    body = b"<h2>Echec de la connexion EVE SSO.</h2>"
                self_h.send_response(200)
                self_h.send_header("Content-Type", "text/html; charset=utf-8")
                self_h.end_headers()
                self_h.wfile.write(body)

            def log_message(self_h, format, *args):
                return

        def worker():
            try:
                server = http.server.HTTPServer(("127.0.0.1", port), CallbackHandler)
                server.timeout = 120
                params = {
                    "response_type": "code",
                    "redirect_uri": self.redirect_uri,
                    "client_id": client_id,
                    "scope": scopes,
                    "state": state,
                    "code_challenge": code_challenge,
                    "code_challenge_method": "S256",
                }
                webbrowser.open(f"{self.AUTH_URL}?{urllib.parse.urlencode(params)}")
                server.handle_request()
                server.server_close()

                if received["error"] or not received["code"]:
                    on_error(received["error"] or "Timeout ou annulation SSO.")
                    return

                token_data = urllib.parse.urlencode(
                    {
                        "grant_type": "authorization_code",
                        "code": received["code"],
                        "redirect_uri": self.redirect_uri,
                        "client_id": client_id,
                        "code_verifier": code_verifier,
                    }
                ).encode("utf-8")
                req = urllib.request.Request(
                    self.TOKEN_URL,
                    data=token_data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
                with urllib.request.urlopen(req, timeout=15) as resp:
                    tok = json.loads(resp.read().decode("utf-8"))

                access_token = tok["access_token"]
                refresh_token = tok.get("refresh_token", "")
                expires_in = float(tok.get("expires_in", 1199))

                char_id = None
                char_name = None
                # Décodage du payload JWT de access_token (recommandé EVE SSO v2)
                try:
                    parts = access_token.split(".")
                    if len(parts) >= 2:
                        padded = parts[1] + "=" * (-len(parts[1]) % 4)
                        payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
                        sub = str(payload.get("sub") or "")
                        if sub.startswith("CHARACTER:EVE:"):
                            char_id = int(sub.split(":")[-1])
                        char_name = payload.get("name")
                except Exception:
                    pass

                # Repli sur /oauth/userinfo si le jeton n'est pas un JWT exploitable
                if not char_id:
                    vreq = urllib.request.Request(
                        "https://login.eveonline.com/oauth/userinfo",
                        headers={"Authorization": f"Bearer {access_token}"},
                    )
                    with urllib.request.urlopen(vreq, timeout=15) as vresp:
                        vinfo = json.loads(vresp.read().decode("utf-8"))
                    sub = str(vinfo.get("sub") or "")
                    if sub.startswith("CHARACTER:EVE:"):
                        char_id = int(sub.split(":")[-1])
                    elif vinfo.get("CharacterID"):
                        char_id = int(vinfo["CharacterID"])
                    char_name = vinfo.get("name") or vinfo.get("CharacterName")

                if not char_id:
                    raise RuntimeError("Impossible d'extraire CharacterID depuis le jeton EVE SSO.")
                char_name = char_name or f"Char {char_id}"
                sid = str(char_id)

                existing = self.characters.get(sid, {})
                self.characters[sid] = {
                    "character_id": char_id,
                    "character_name": char_name,
                    "refresh_token": refresh_token or existing.get("refresh_token", ""),
                    "access_token": access_token,
                    "expires_at": time.time() + expires_in - 30,
                    "scopes": tok.get("scope") or scopes,
                    "last_sync": existing.get("last_sync", "—"),
                    "last_error": "",
                }
                if not self.active_char_id:
                    self.active_char_id = sid
                self.save_characters()
                on_success(char_id, char_name)
            except Exception as exc:
                on_error(str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def ensure_access_token(self, char_id, force_refresh=False):
        sid = str(char_id)
        entry = self.characters.get(sid)
        if not entry:
            return None

        now = time.time()
        tok = entry.get("access_token")
        exp = float(entry.get("expires_at") or 0.0)
        if tok and not force_refresh and now < exp:
            return tok

        rtok = entry.get("refresh_token")
        if not rtok:
            return None

        data = urllib.parse.urlencode(
            {
                "grant_type": "refresh_token",
                "refresh_token": rtok,
                "client_id": self.client_id,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            self.TOKEN_URL,
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read().decode("utf-8"))

        entry["access_token"] = payload["access_token"]
        if payload.get("refresh_token"):
            entry["refresh_token"] = payload["refresh_token"]
        entry["expires_at"] = now + float(payload.get("expires_in", 1199)) - 30
        entry["last_error"] = ""
        self.save_characters()
        return entry["access_token"]

    def _esi_get_json(self, path, token, params=None):
        query = ""
        if params:
            query = "?" + urllib.parse.urlencode(params)
        url = f"{self.ESI_BASE}{path}{query}"
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "User-Agent": "EST-Mining-Calc/v12_4",
                "Accept": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            pages = int(resp.headers.get("X-Pages", "1") or "1")
            data = json.loads(resp.read().decode("utf-8"))
        if pages > 1 and isinstance(data, list):
            for p in range(2, pages + 1):
                p_url = f"{self.ESI_BASE}{path}{'&' if query else '?'}" + urllib.parse.urlencode(
                    {**(params or {}), "page": p}
                )
                preq = urllib.request.Request(
                    p_url,
                    headers={
                        "Authorization": f"Bearer {token}",
                        "User-Agent": "EST-Mining-Calc/v12_4",
                        "Accept": "application/json",
                    },
                )
                with urllib.request.urlopen(preq, timeout=20) as presp:
                    pdata = json.loads(presp.read().decode("utf-8"))
                if isinstance(pdata, list):
                    data.extend(pdata)
        return data

    def fetch_character_snapshot(self, char_id):
        sid = str(char_id)
        entry = self.characters.get(sid)
        if not entry:
            raise RuntimeError("Personnage introuvable.")

        token = self.ensure_access_token(sid)
        if not token:
            raise RuntimeError("Token indisponible (reconnexion SSO requise).")

        warnings = []

        def _fetch_route(route_path, params, default_value, tolerate_404=False):
            try:
                return self._esi_get_json(route_path, token, params)
            except urllib.error.HTTPError as err:
                if err.code == 404 and tolerate_404:
                    warnings.append(f"404 ignoré sur {route_path}")
                    return default_value
                raise RuntimeError(f"HTTP {err.code} sur {route_path}: {err.reason}") from err
            except Exception as exc:
                raise RuntimeError(f"Erreur sur {route_path}: {exc}") from exc

        skills = _fetch_route(
            f"/characters/{sid}/skills/",
            {"datasource": "tranquility"},
            default_value={},
            tolerate_404=False,
        )
        assets = _fetch_route(
            f"/characters/{sid}/assets/",
            {"datasource": "tranquility", "page": 1},
            default_value=[],
            tolerate_404=True,
        )
        mining = _fetch_route(
            f"/characters/{sid}/mining/",
            {"datasource": "tranquility"},
            default_value=[],
            tolerate_404=True,
        )

        merged_mining, _added = self.merge_mining_rows(sid, mining if isinstance(mining, list) else [])
        now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        snapshot = {
            "fetched_utc": now_utc,
            "skills_count": len(skills.get("skills") or []) if isinstance(skills, dict) else 0,
            "total_sp": skills.get("total_sp", 0) if isinstance(skills, dict) else 0,
            "assets_count": len(assets) if isinstance(assets, list) else 0,
            "mining_entries": len(merged_mining),
            "mining_total_qty": sum(float(r.get("quantity", 0)) for r in merged_mining),
            "skills_sample": (skills.get("skills") or [])[:25] if isinstance(skills, dict) else [],
            "mining_sample": merged_mining[-50:],
            "warnings": warnings,
        }
        self.cache[sid] = snapshot
        entry["last_sync"] = now_utc
        entry["last_error"] = ""
        entry["last_warning"] = " | ".join(warnings) if warnings else ""
        self.save_characters()
        self.save_cache()
        return snapshot

class EstMiningApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("EST — Mining Survey Calculator")
        self.geometry("1240x880")
        self.minsize(720, 520)
        self.configure(bg=BG_MAIN)

        self.sso = EveSsoClient()
        self.types_lookup = load_types_lookup()
        self.xlsx_vols, self.xlsx_yields = {}, {}
        self.esi_price_status = "Prix : Scan"
        self.market_prices = {}          # {type_id: {"sell": float, "buy": float}}
        self.market_price_source = "scan" # "scan" | "market"
        self._price_fetch_in_progress = False
        self.var_market_hub = tk.StringVar(value="Jita")
        self.var_market_mode = tk.StringVar(value="Vente (Sell)")
        self.var_asteroid_price_source = tk.StringVar(value="Prix scanner")
        self.var_auto_price_refresh = tk.BooleanVar(value=True)
        self.var_price_ttl_min = tk.StringVar(value="15")
        self._last_price_refresh_ts = 0.0
        self._active_main_tab = "scanner"
        self.items = []
        self.sort_col = "vol"
        self.sort_desc = True

        # Fenêtre glissante à 2 scans (le plus ancien est supprimé à chaque nouveau scan)
        self.scan_history = []
        self.initial_scan_vol = None
        self.initial_scan_val = None
        self.initial_asteroid_count = None
        self.has_delta_metrics = False
        self.mining_rate = None
        self.eta_seconds = None
        self.core_shutdown_lead_seconds = ALERT_RED_SECONDS
        self.core_countdown_remaining = None
        self.hw_needed_value = None
        self.hw_shortage_value = None
        self.hw_status_text = "—"
        self.hw_status_color = TEXT_MUTED
        self.last_scan_snapshot = None
        self.prev_scan_metrics = None
        self.kpi_deltas = {"vol": "", "val": "", "rate": "", "eta": ""}
        self.last_scan_time_str = "--:--:--"
        self.eta_label_text = "Fin estimée à --:--:--"
        self._last_auto_grow_rows = 6
        self.session_recording = False
        self.esi_mgr = EsiMultiCharManager()
        self._esi_test_in_progress = False
        self._selected_esi_char_id = self.esi_mgr.active_char_id
        self.session_data = None
        self.saved_sessions = self._load_saved_sessions()
        self.var_session_name = tk.StringVar(value="")
        self.var_report_format = tk.StringVar(value="Discord / Mumble")
        self.var_chart_view = tk.StringVar(value="Valeur des minerais (ISK)")
        self.var_ledger_scope = tk.StringVar(value="Tous les personnages (consolidé)")
        self.var_ledger_period = tk.StringVar(value="30 jours")
        self.var_ledger_date_from = tk.StringVar(value="")
        self.var_ledger_date_to = tk.StringVar(value="")
        self.var_ledger_ore = tk.StringVar(value="Tous")
        self._last_ledger_report = None
        self.var_session_status = tk.StringVar(value="Session : inactive")
        self._sde_sync_in_progress = False
        self._mineral_icons = {}
        self._mineral_icon_loading = set()
        os.makedirs(ICON_CACHE_DIR, exist_ok=True)

        self.var_auto_paste = tk.BooleanVar(value=True)
        self._last_clipboard_hash = ""

        self.blink_state = False
        self.overlay_win = None
        self.ov_rows = {}
        self.ov_canvas = None
        self.initial_scan_vol = None
        self.initial_scan_val = None
        self._last_loc_sync = 0.0

        self.var_system = tk.StringVar(value="")
        self.var_site = tk.StringVar(value="")
        self.var_rorq = tk.StringVar(value="")
        self.var_cyno = tk.StringVar(value="")
        self.var_hw_cycle = tk.StringVar(value="1000")
        self.var_hw_cargo = tk.StringVar(value="")
        self.var_hw_cycle.trace_add("write", lambda *_: self._recompute_triage_metrics())
        self.var_hw_cargo.trace_add("write", lambda *_: self._recompute_triage_metrics())

        self.ov_sys = tk.BooleanVar(value=True)
        self.ov_triage = tk.BooleanVar(value=True)
        self.ov_hw = tk.BooleanVar(value=True)
        self.ov_vol = tk.BooleanVar(value=False)
        self.ov_val = tk.BooleanVar(value=True)
        self.ov_rate = tk.BooleanVar(value=False)
        self.ov_eta = tk.BooleanVar(value=False)
        self.ov_alpha = tk.DoubleVar(value=0.95)
        self.overlay_geometry = None
        self.custom_profiles = self._load_custom_profiles()
        self.var_profile = tk.StringVar(value="Rorqual Core + Boost")
        self.var_auto_paste_status = tk.StringVar(value="Auto-coller : actif")

        self.current_theme_name = self._load_saved_theme_name()
        self._apply_theme_palette(self.current_theme_name)
        self.var_theme = tk.StringVar(value=self.current_theme_name)
        self._setup_styles()
        self._build_scroll_container()
        self._build_ui()
        self._refresh_911_state(highlight_missing=False)
        self._seed_clipboard_baseline()
        self.analyze_scan(record_snapshot=False)
        self._start_loops()
        if not self.types_lookup:
            self.after(800, lambda: self.sync_sde_lookup(manual=False))
        self.after(1200, lambda: self.refresh_market_prices(force=False))

    def _parse_positive_float(self, raw_str):
        cleaned = raw_str.strip().replace(" ", "").replace(",", ".")
        if not cleaned:
            return None
        try:
            val = float(cleaned)
            return val if val >= 0 else None
        except ValueError:
            return None

    def _get_hw_per_cycle(self):
        val = self._parse_positive_float(self.var_hw_cycle.get())
        return val if (val is not None and val > 0) else 0.0

    def _recompute_triage_metrics(self):
        if not self.has_delta_metrics or self.eta_seconds is None or self.eta_seconds <= 0:
            self.hw_needed_value = None
            self.hw_shortage_value = None
            self.hw_status_text = "—"
            self.hw_status_color = TEXT_MUTED
            if hasattr(self, "lbl_hw_needed"):
                self.lbl_hw_needed.config(text="—", fg=TEXT_MAIN)
            if hasattr(self, "lbl_hw_status"):
                self.lbl_hw_status.config(text="—", fg=TEXT_MUTED)
            self._update_overlay()
            if hasattr(self, "txt_report_preview") and self._active_main_tab == "report":
                self._refresh_report_tab()
            return

        eta_for_hw = self.eta_seconds if self.eta_seconds is not None else 0.0
        cycles_needed = max(1, math.ceil(eta_for_hw / TRIAGE_CYCLE_SECONDS))
        hw_per_cycle = self._get_hw_per_cycle()
        self.hw_needed_value = cycles_needed * hw_per_cycle

        if hasattr(self, "lbl_hw_needed"):
            if hw_per_cycle > 0:
                txt = (
                    fmt_int(self.hw_needed_value)
                    if self.hw_needed_value >= 10
                    else fmt_float(self.hw_needed_value, 1)
                )
                cycle_lbl = "cycle" if cycles_needed == 1 else "cycles"
                self.lbl_hw_needed.config(text=f"{txt} ({cycles_needed} {cycle_lbl})", fg=TEXT_MAIN)
            else:
                self.lbl_hw_needed.config(text="—", fg=TEXT_MUTED)

        cargo = self._parse_positive_float(self.var_hw_cargo.get())
        if cargo is None or hw_per_cycle <= 0:
            self.hw_shortage_value = None
            self.hw_status_text = "—"
            self.hw_status_color = TEXT_MUTED
        else:
            deficit = self.hw_needed_value - cargo
            if deficit > 0:
                self.hw_shortage_value = deficit
                d_txt = fmt_int(deficit) if deficit >= 10 else fmt_float(deficit, 1)
                self.hw_status_text = f"MANQUE {d_txt}"
                self.hw_status_color = ACCENT_RED
            else:
                self.hw_shortage_value = 0.0
                surplus = abs(deficit)
                s_txt = fmt_int(surplus) if surplus >= 10 else fmt_float(surplus, 1)
                self.hw_status_text = f"OK (+{s_txt})"
                self.hw_status_color = ACCENT_GREEN

        if hasattr(self, "lbl_hw_status"):
            self.lbl_hw_status.config(text=self.hw_status_text, fg=self.hw_status_color)

        self._update_overlay()

    def _get_eta_alert_color(self):
        """Retourne la couleur d'alerte du Core (00:00 = rouge, <= 5 min avant coupure = ambre)."""
        if not self.has_delta_metrics or self.core_countdown_remaining is None:
            return None
        if self.core_countdown_remaining <= 0:
            return ACCENT_RED
        if self.core_countdown_remaining <= ALERT_RED_SECONDS:
            return ACCENT_AMBER
        return None

    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background=BG_CARD,
            foreground=TEXT_MAIN,
            fieldbackground=BG_CARD,
            borderwidth=0,
            rowheight=28,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Treeview.Heading",
            background=BG_SUB,
            foreground=TEXT_MUTED,
            borderwidth=0,
            font=("Segoe UI", 10, "bold"),
        )
        style.map("Treeview", background=[("selected", TREE_SEL)])
        style.configure(
            "ODN.Horizontal.TScale",
            background=BG_CARD,
            troughcolor=BG_SUB,
            bordercolor=BORDER,
            lightcolor=ACCENT_CYAN,
            darkcolor=ACCENT_CYAN,
        )

    def _build_scroll_container(self):
        outer = tk.Frame(self, bg=BG_MAIN)
        outer.pack(fill="both", expand=True)
        outer.rowconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(outer, bg=BG_MAIN, highlightthickness=0, bd=0)
        v_scroll = ttk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        h_scroll = ttk.Scrollbar(outer, orient="horizontal", command=self.canvas.xview)

        self.canvas.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        self.canvas.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        self.scroll_content = tk.Frame(self.canvas, bg=BG_MAIN)
        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.scroll_content, anchor="nw"
        )

        self.scroll_content.bind("<Configure>", self._on_content_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Shift-MouseWheel>", self._on_shift_mousewheel)

    def _on_content_configure(self, _event):
        bbox = self.canvas.bbox("all")
        if bbox:
            self.canvas.configure(scrollregion=bbox)

    def _on_canvas_configure(self, event):
        req_w = self.scroll_content.winfo_reqwidth()
        target_w = max(event.width, min(req_w, 1020)) if req_w else event.width
        if event.width >= 1020:
            self.canvas.itemconfigure(self.canvas_window, width=event.width)
        else:
            self.canvas.itemconfigure(self.canvas_window, width=max(event.width, target_w))

    def _on_mousewheel(self, event):
        if self.canvas.winfo_exists():
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _on_shift_mousewheel(self, event):
        if self.canvas.winfo_exists():
            self.canvas.xview_scroll(int(-1 * (event.delta / 120)), "units")

    def _card(self, parent, **kwargs):
        return tk.Frame(
            parent,
            bg=BG_CARD,
            highlightbackground=BORDER,
            highlightthickness=1,
            **kwargs,
        )

    def _card_header(self, parent, icon, title, bg=BG_CARD):
        hdr = tk.Frame(parent, bg=bg)
        tk.Label(
            hdr,
            text=icon,
            fg=ACCENT_CYAN,
            bg=bg,
            font=("Segoe UI", 12, "bold"),
        ).pack(side="left", padx=(0, 6))
        tk.Label(
            hdr,
            text=title,
            fg=TEXT_MAIN,
            bg=bg,
            font=("Segoe UI", 12, "bold"),
        ).pack(side="left")
        return hdr

    def _build_ui(self):
        root = self.scroll_content

        # Barre supérieure dédiée (menus futurs + contrôles déplacés)
        top_bar = self._card(root, padx=12, pady=8)
        top_bar.pack(fill="x", padx=16, pady=(12, 0))

        top_inner = tk.Frame(top_bar, bg=BG_CARD)
        top_inner.pack(fill="x")

        left_menu = tk.Frame(top_inner, bg=BG_CARD)
        left_menu.pack(side="left")

        self.btn_tab_scanner = tk.Button(
            left_menu,
            text="📡 Scanner",
            bg=ACCENT_CYAN,
            fg=BTN_FG_DARK,
            activebackground=ACCENT_CYAN,
            activeforeground=BTN_FG_DARK,
            relief="flat",
            padx=10,
            pady=4,
            font=("Segoe UI", 9, "bold"),
            command=lambda: self._switch_main_tab("scanner"),
        )
        self.btn_tab_scanner.pack(side="left", padx=(0, 6))

        self.btn_tab_options = tk.Button(
            left_menu,
            text="⚙ Options",
            bg=BG_SUB,
            fg=TEXT_MAIN,
            activebackground=BG_SUB,
            activeforeground=ACCENT_CYAN,
            relief="flat",
            padx=10,
            pady=4,
            font=("Segoe UI", 9, "bold"),
            command=lambda: self._switch_main_tab("options"),
        )
        self.btn_tab_options.pack(side="left", padx=(0, 6))

        self.btn_tab_report = tk.Button(
            left_menu,
            text="📊 Rapport",
            bg=BG_SUB,
            fg=TEXT_MAIN,
            activebackground=BG_SUB,
            activeforeground=ACCENT_CYAN,
            relief="flat",
            padx=10,
            pady=4,
            font=("Segoe UI", 9, "bold"),
            command=lambda: self._switch_main_tab("report"),
        )
        self.btn_tab_report.pack(side="left", padx=(0, 6))
        self.btn_tab_characters = tk.Button(
            left_menu,
            text="👥 Personnages",
            bg=BG_SUB,
            fg=TEXT_MAIN,
            activebackground=BG_SUB,
            activeforeground=ACCENT_CYAN,
            relief="flat",
            padx=10,
            pady=4,
            font=("Segoe UI", 9, "bold"),
            command=lambda: self._switch_main_tab("characters"),
        )
        self.btn_tab_characters.pack(side="left", padx=(0, 6))

        for label, tip in (
            ("ℹ Informations", "Informations et aide (à venir)"),
            ("🛠 Outils", "Outils complémentaires (à venir)"),
        ):
            btn = tk.Menubutton(
                left_menu,
                text=label,
                bg=BG_SUB,
                fg=TEXT_MAIN,
                activebackground=BG_SUB,
                activeforeground=ACCENT_CYAN,
                relief="flat",
                padx=10,
                pady=4,
                font=("Segoe UI", 9, "bold"),
            )
            menu = tk.Menu(btn, tearoff=0, bg=BG_CARD, fg=TEXT_MAIN)
            menu.add_command(label=tip, state="disabled")
            btn["menu"] = menu
            btn.pack(side="left", padx=(0, 6))

        right_top = tk.Frame(top_inner, bg=BG_CARD)
        right_top.pack(side="right")

        self.lbl_scan_badge = tk.Label(
            right_top,
            text="Scan : --:--:--Z",
            fg=ACCENT_CYAN,
            bg=BG_SUB,
            padx=8,
            pady=3,
            font=("Consolas", 9, "bold"),
        )
        self.lbl_scan_badge.pack(side="left", padx=(0, 8))

        self.lbl_utc = tk.Label(
            right_top,
            text="UTC : --:--:-- EVE Time",
            fg=TEXT_MAIN,
            bg=BG_SUB,
            padx=8,
            pady=3,
            font=("Consolas", 10),
        )
        self.lbl_utc.pack(side="left")

        style_nb = ttk.Style(self)
        style_nb.configure("ODN.TNotebook", background=BG_MAIN, borderwidth=0)
        style_nb.layout("ODN.TNotebook.Tab", [])

        self.main_notebook = ttk.Notebook(root, style="ODN.TNotebook")
        self.main_notebook.pack(fill="both", expand=True, padx=16, pady=(6, 12))

        self.tab_scanner = tk.Frame(self.main_notebook, bg=BG_MAIN)
        self.tab_options = tk.Frame(self.main_notebook, bg=BG_MAIN)
        self.tab_report = tk.Frame(self.main_notebook, bg=BG_MAIN)
        self.main_notebook.add(self.tab_scanner, text="📡 Scanner & Fleet")
        self.main_notebook.add(self.tab_options, text="⚙ Options")
        self.main_notebook.add(self.tab_report, text="📊 Rapport de minage")
        self.tab_characters = tk.Frame(self.main_notebook, bg=BG_MAIN)
        self.main_notebook.add(self.tab_characters, text="👥 Personnages")
        self.main_notebook.bind("<<NotebookTabChanged>>", self._on_notebook_tab_changed)

        self._build_options_tab(self.tab_options)
        self._build_report_tab(self.tab_report)
        self._build_characters_tab(self.tab_characters)
        self._apply_i18n_ui()

        scanner_root = self.tab_scanner

        pos_card = self._card(scanner_root, padx=14, pady=12)
        pos_card.pack(fill="x", padx=0, pady=(4, 10))

        pos_hdr = tk.Frame(pos_card, bg=BG_CARD)
        pos_hdr.pack(fill="x", pady=(0, 8))

        pos_title_box = tk.Frame(pos_hdr, bg=BG_CARD)
        pos_title_box.pack(side="left")

        self._card_header(pos_title_box, "🚨", "Message Delve 911").pack(side="left")

        self.lbl_911_status = tk.Label(
            pos_title_box,
            text="informations manquantes",
            fg=ACCENT_AMBER,
            bg=BG_CARD,
            font=("Segoe UI", 10, "bold"),
        )
        self.lbl_911_status.pack(side="left", padx=(10, 0))

        pos_body = tk.Frame(pos_card, bg=BG_CARD)
        pos_body.pack(fill="both", expand=True)

        pos_left = tk.Frame(pos_body, bg=BG_CARD)
        pos_left.pack(side="left", fill="both", expand=True, padx=(0, 10))

        grid = tk.Frame(pos_left, bg=BG_CARD)
        grid.pack(fill="x")
        fields = [
            ("Système", self.var_system),
            ("Emplacement (Anomalie ou Lune)", self.var_site),
            ("Nom du Rorqual", self.var_rorq),
            ("Nom du Cyno (Perch, 300km) :", self.var_cyno),
        ]
        self.pos_entries = []
        for i, (label, var) in enumerate(fields):
            grid.columnconfigure(i, weight=1, uniform="pos")
            col = tk.Frame(grid, bg=BG_CARD)
            col.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))
            tk.Label(col, text=label, fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 10)).pack(
                anchor="w"
            )
            ent = tk.Entry(
                col,
                textvariable=var,
                bg=BG_SUB,
                fg=TEXT_MAIN,
                insertbackground=TEXT_MAIN,
                relief="flat",
                highlightbackground=BORDER,
                highlightthickness=1,
                font=("Segoe UI", 10),
            )
            ent.pack(fill="x", ipady=5, pady=(3, 0))
            self.pos_entries.append((var, ent))
            var.trace_add("write", lambda *_args, e=ent, v=var: self._on_pos_field_change(v, e))

        btns = tk.Frame(pos_left, bg=BG_CARD)
        btns.pack(fill="x", pady=(10, 0))

        tk.Button(
            btns,
            text="Réinitialiser",
            bg=BG_SUB,
            fg=TEXT_MUTED,
            relief="flat",
            padx=10,
            pady=4,
            command=self._reset_fields,
        ).pack(side="left")





        delve_emergency = tk.Frame(
            pos_body,
            bg=BG_SUB,
            highlightbackground=BORDER,
            highlightthickness=2,
            padx=2,
            pady=2,
        )
        delve_emergency.pack(side="right", fill="y")
        self.btn_delve_911 = tk.Button(
            delve_emergency,
            text="🚨\nDELVE 911",
            bg="#4B1D24",
            fg="#CBD5E1",
            disabledforeground="#94A3B8",
            activebackground="#DC2626",
            activeforeground="#FFFFFF",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            padx=12,
            justify="center",
            cursor="arrow",
            command=self._open_delve_911_modal,
        )
        self.btn_delve_911.pack(fill="both", expand=True)

        kpi_row = tk.Frame(scanner_root, bg=BG_MAIN)
        kpi_row.pack(fill="x", padx=0, pady=(0, 10))
        self.kpi_labels = {}
        self.kpi_cards = {}
        kpis = [
            ("vol", "VOLUME RESTANT", "0 m³", TEXT_MAIN),
            ("val", "VALEUR RESTANTE ESTIMÉE", "0 ISK", ACCENT_CYAN),
            ("rate", "RENDEMENT RÉEL", "—", ACCENT_GREEN),
            ("eta", "TEMPS AVANT FIN DE BELT", "—", ACCENT_AMBER),
        ]
        for i, (key, title, val, color) in enumerate(kpis):
            kpi_row.columnconfigure(i, weight=1, uniform="kpi")
            c = self._card(kpi_row, padx=12, pady=10)
            c.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))
            self.kpi_cards[key] = c
            if key == "val":
                hdr = tk.Frame(c, bg=BG_CARD)
                hdr.pack(fill="x")
                tk.Label(hdr, text=title, fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 10, "bold")).pack(
                    side="left"
                )
                self.lbl_prices_badge = tk.Label(
                    hdr,
                    text="Prix : Scan",
                    fg=ACCENT_CYAN,
                    bg=BG_SUB,
                    padx=6,
                    pady=1,
                    font=("Segoe UI", 8, "bold"),
                )
                self.lbl_prices_badge.pack(side="right")
            else:
                tk.Label(c, text=title, fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 10, "bold")).pack(
                    anchor="w"
                )
            lbl = tk.Label(c, text=val, fg=color, bg=BG_CARD, font=("Segoe UI", 13, "bold"))
            lbl.pack(anchor="w", pady=(2, 0))
            self.kpi_labels[key] = lbl

        mid = tk.Frame(scanner_root, bg=BG_MAIN)
        mid.pack(fill="x", padx=0, pady=(0, 10))
        mid.columnconfigure(0, weight=1, uniform="mid")
        mid.columnconfigure(1, weight=1, uniform="mid")

        scan_card = self._card(mid, padx=12, pady=10)
        scan_card.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        scan_hdr = tk.Frame(scan_card, bg=BG_CARD)
        scan_hdr.pack(fill="x", pady=(0, 6))
        self._card_header(scan_hdr, "📡", "Survey Scanner (copier-coller)").pack(side="left")
        tk.Checkbutton(
            scan_hdr,
            text="Auto-coller Ctrl+C",
            variable=self.var_auto_paste,
            bg=BG_CARD,
            fg=ACCENT_CYAN,
            selectcolor=BG_SUB,
            activebackground=BG_CARD,
            activeforeground=ACCENT_CYAN,
            font=("Segoe UI", 9),
            command=self._on_auto_paste_toggled,
        ).pack(side="right")

        self.lbl_auto_paste_state = tk.Label(
            scan_hdr,
            textvariable=self.var_auto_paste_status,
            fg=TEXT_MUTED,
            bg=BG_CARD,
            font=("Consolas", 8),
        )
        self.lbl_auto_paste_state.pack(side="right", padx=(0, 8))

        scan_wrap = tk.Frame(
            scan_card, bg=BG_SCAN, highlightbackground=BORDER, highlightthickness=1
        )
        scan_wrap.pack(fill="both", expand=True)
        scan_scroll = ttk.Scrollbar(scan_wrap, orient="vertical")
        self.txt_scan = tk.Text(
            scan_wrap,
            height=11,
            bg=BG_SCAN,
            fg=TEXT_MAIN,
            insertbackground=TEXT_MAIN,
            relief="flat",
            bd=0,
            font=("Consolas", 9),
            yscrollcommand=scan_scroll.set,
        )
        scan_scroll.configure(command=self.txt_scan.yview)
        self.txt_scan.pack(side="left", fill="both", expand=True)
        scan_scroll.pack(side="right", fill="y")
        if DEFAULT_SCAN:
            self.txt_scan.insert("1.0", DEFAULT_SCAN)

        self.lbl_last_scan = tk.Label(
            scan_card,
            text="Dernier scan : --:--:-- UTC",
            fg=TEXT_MUTED,
            bg=BG_CARD,
            font=("Consolas", 9),
            anchor="w",
        )
        self.lbl_last_scan.pack(fill="x", pady=(6, 0))

        sbtns = tk.Frame(scan_card, bg=BG_CARD)
        sbtns.pack(fill="x", pady=(6, 0))
        tk.Button(
            sbtns,
            text="📋 Coller les données scanner",
            bg=BG_SUB,
            fg=ACCENT_CYAN,
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=9,
            pady=4,
            command=self.paste_scanner_data,
        ).pack(side="left", padx=(0, 5))
        tk.Button(
            sbtns,
            text="Analyser le scan",
            bg=ACCENT_CYAN,
            fg=BTN_FG_DARK,
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=4,
            command=self.analyze_scan,
        ).pack(side="left", padx=(0, 5))
        tk.Button(
            sbtns,
            text="🔄 Reset des données",
            bg=BG_SUB,
            fg=ACCENT_AMBER,
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=8,
            pady=4,
            command=self.reset_scan_data,
        ).pack(side="left", padx=(0, 5))
        tk.Button(
            sbtns,
            text="⛏ Simuler (-10%)",
            bg=BG_SUB,
            fg=TEXT_MAIN,
            relief="flat",
            padx=8,
            pady=4,
            command=self._simulate_mining,
        ).pack(side="left", padx=(0, 5))
        tk.Button(
            sbtns,
            text="⏱ 8m",
            bg=BG_SUB,
            fg=ACCENT_AMBER,
            relief="flat",
            padx=6,
            pady=4,
            command=lambda: self._set_triage_test(480),
        ).pack(side="left", padx=(0, 4))
        tk.Button(
            sbtns,
            text="⏱ 4m",
            bg=BG_SUB,
            fg=ACCENT_RED,
            relief="flat",
            padx=6,
            pady=4,
            command=lambda: self._set_triage_test(240),
        ).pack(side="left")
        self.btn_session_toggle = tk.Button(
            sbtns,
            text="⏺ Début session minage",
            bg=BG_SUB,
            fg=ACCENT_GREEN,
            relief="flat",
            padx=9,
            pady=4,
            font=("Segoe UI", 9, "bold"),
            command=self.toggle_mining_session,
        )
        self.btn_session_toggle.pack(side="right", padx=(6, 0))

        tk.Button(
            sbtns,
            text="📤 Copie des données de minage",
            bg=BG_SUB,
            fg=ACCENT_GREEN,
            relief="flat",
            padx=8,
            pady=4,
            font=("Segoe UI", 9, "bold"),
            command=self._copy_fleet_summary,
        ).pack(side="right")

        right_col = tk.Frame(mid, bg=BG_MAIN)
        right_col.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        rorq_card = self._card(right_col, padx=12, pady=10)
        rorq_card.pack(fill="both", expand=True)
        rorq_hdr = tk.Frame(rorq_card, bg=BG_CARD)
        rorq_hdr.pack(fill="x", pady=(0, 6))
        self._card_header(rorq_hdr, "⬢", "Tableau de bord Rorqual").pack(side="left")

        self.btn_overlay = tk.Button(
            rorq_hdr,
            text="Activer l'overlay",
            bg=BG_SUB,
            fg=ACCENT_CYAN,
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=3,
            command=self._toggle_overlay,
        )
        self.btn_overlay.pack(side="right")

        rk = tk.Frame(rorq_card, bg=BG_CARD)
        rk.pack(fill="x")
        for i in range(2):
            rk.columnconfigure(i, weight=1, uniform="rk")

        b1 = tk.Frame(rk, bg=BG_SUB, padx=8, pady=6)
        b1.grid(row=0, column=0, sticky="ew", padx=(0, 4), pady=(0, 6))
        tk.Label(
            b1, text="Consommation / cycle", fg=TEXT_MUTED, bg=BG_SUB, font=("Segoe UI", 9)
        ).pack(anchor="w")
        tk.Entry(
            b1, textvariable=self.var_hw_cycle, bg=BG_CARD, fg=TEXT_MAIN, relief="flat", width=10
        ).pack(anchor="w", pady=(2, 0))

        b_cargo = tk.Frame(rk, bg=BG_SUB, padx=8, pady=6)
        b_cargo.grid(row=0, column=1, sticky="ew", padx=(4, 0), pady=(0, 6))
        tk.Label(
            b_cargo, text="Heavy Water en soute :", fg=TEXT_MUTED, bg=BG_SUB, font=("Segoe UI", 9)
        ).pack(anchor="w")
        tk.Entry(
            b_cargo, textvariable=self.var_hw_cargo, bg=BG_CARD, fg=TEXT_MAIN, relief="flat", width=10
        ).pack(anchor="w", pady=(2, 0))

        self.box_hw = tk.Frame(
            rk,
            bg=BG_SUB,
            highlightbackground=BORDER,
            highlightcolor=BORDER,
            highlightthickness=2,
            padx=8,
            pady=6,
        )
        self.box_hw.grid(row=1, column=0, sticky="nsew", padx=(0, 4))
        tk.Label(
            self.box_hw, text="Heavy Water nécessaire :", fg=TEXT_MUTED, bg=BG_SUB, font=("Segoe UI", 9)
        ).pack(anchor="w")
        self.lbl_hw_needed = tk.Label(
            self.box_hw, text="—", fg=TEXT_MAIN, bg=BG_SUB, font=("Segoe UI", 11, "bold")
        )
        self.lbl_hw_needed.pack(anchor="w")
        self.lbl_hw_status = tk.Label(
            self.box_hw, text="—", fg=TEXT_MUTED, bg=BG_SUB, font=("Consolas", 9, "bold")
        )
        self.lbl_hw_status.pack(anchor="w")

        self.box_triage = tk.Frame(
            rk,
            bg=BG_SUB,
            highlightbackground=BORDER,
            highlightcolor=BORDER,
            highlightthickness=2,
            padx=8,
            pady=6,
        )
        self.box_triage.grid(row=1, column=1, sticky="nsew", padx=(4, 0))
        tk.Label(
            self.box_triage,
            text="Temps avant coupure Industrial Core :",
            fg=TEXT_MUTED,
            bg=BG_SUB,
            font=("Segoe UI", 9),
            wraplength=180,
            justify="left",
        ).pack(anchor="w")
        self.lbl_triage = tk.Label(
            self.box_triage, text="—", fg=TEXT_MAIN, bg=BG_SUB, font=("Segoe UI", 12, "bold")
        )
        self.lbl_triage.pack(anchor="w")
        tk.Label(
            self.box_triage, text="", fg=TEXT_MUTED, bg=BG_SUB, font=("Consolas", 9, "bold")
        ).pack(anchor="w")

        tbl_card = self._card(scanner_root, padx=12, pady=10)
        tbl_card.pack(fill="both", expand=True, padx=0, pady=(0, 10))
        tbl_hdr = tk.Frame(tbl_card, bg=BG_CARD)
        tbl_hdr.pack(fill="x", pady=(0, 6))
        self._card_header(tbl_hdr, "📝", "Détail par type d'astéroïde").pack(side="left")
        tbl_src_box = tk.Frame(tbl_hdr, bg=BG_CARD)
        tbl_src_box.pack(side="right")

        self.lbl_tbl_price_source = tk.Label(
            tbl_src_box,
            text="Source :",
            fg=TEXT_MUTED,
            bg=BG_CARD,
            font=("Segoe UI", 9),
        )
        self.lbl_tbl_price_source.pack(side="left", padx=(0, 6))

        self.cmb_asteroid_price_source = ttk.Combobox(
            tbl_src_box,
            textvariable=self.var_asteroid_price_source,
            values=["Prix scanner", "Prix Jita sell", "Prix Jita buy"],
            state="readonly",
            width=16,
            font=("Segoe UI", 9),
        )
        self.cmb_asteroid_price_source.pack(side="left")
        self.cmb_asteroid_price_source.bind(
            "<<ComboboxSelected>>", self._on_asteroid_price_source_changed
        )

        cols = ("name", "qty", "vol", "pct", "val", "val_m3")
        self.tree = ttk.Treeview(tbl_card, columns=cols, show="headings", height=6)
        headings = [
            ("name", "Type d'astéroïde", 220, "w"),
            ("qty", "Quantité", 130, "e"),
            ("vol", "Volume (m³)", 150, "e"),
            ("pct", "% Vol", 90, "e"),
            ("val", "Valeur estimée (ISK)", 170, "e"),
            ("val_m3", "ISK / m³", 130, "e"),
        ]
        for col, text, w, anchor in headings:
            self.tree.heading(col, text=text, command=lambda c=col: self._sort_by(c))
            self.tree.column(col, width=w, anchor=anchor)
        self.tree.pack(fill="both", expand=True)

        min_card = self._card(scanner_root, padx=12, pady=10)
        min_card.pack(fill="x", padx=0, pady=(0, 4))
        mh = tk.Frame(min_card, bg=BG_CARD)
        mh.pack(fill="x", pady=(0, 6))
        self._card_header(mh, "💎", "Estimation des minerais restants").pack(side="left")

        mh_prices = tk.Frame(mh, bg=BG_CARD)
        mh_prices.pack(side="right")

        self.scanner_cmb_market_hub = ttk.Combobox(
            mh_prices,
            textvariable=self.var_market_hub,
            values=list(MARKET_HUBS.keys()),
            state="readonly",
            width=8,
            font=("Segoe UI", 9),
        )
        self.scanner_cmb_market_hub.pack(side="left", padx=(0, 4))
        self.scanner_cmb_market_hub.bind("<<ComboboxSelected>>", self._on_market_hub_changed)

        self.scanner_cmb_market_mode = ttk.Combobox(
            mh_prices,
            textvariable=self.var_market_mode,
            values=list(MARKET_PRICE_MODES.keys()),
            state="readonly",
            width=12,
            font=("Segoe UI", 9),
        )
        self.scanner_cmb_market_mode.pack(side="left", padx=(0, 4))
        self.scanner_cmb_market_mode.bind("<<ComboboxSelected>>", self._on_market_mode_changed)

        self.btn_refresh_prices = tk.Button(
            mh_prices,
            text="💱 Prix",
            bg=BG_SUB,
            fg=ACCENT_CYAN,
            relief="flat",
            padx=8,
            pady=3,
            font=("Segoe UI", 9, "bold"),
            command=lambda: self.refresh_market_prices(force=True),
        )
        self.btn_refresh_prices.pack(side="left")

        self.lbl_minerals_total = tk.Label(
            mh,
            text="Total estimé : —",
            fg=ACCENT_GREEN,
            bg=BG_SUB,
            padx=10,
            pady=3,
            font=("Segoe UI", 10, "bold"),
        )
        self.lbl_minerals_total.pack(side="right", padx=(0, 12))

        self.min_grid = tk.Frame(min_card, bg=BG_CARD)
        self.min_grid.pack(fill="x")

    def _set_top_tab_buttons(self, tab_key):
        for key, btn in (
            ("scanner", getattr(self, "btn_tab_scanner", None)),
            ("options", getattr(self, "btn_tab_options", None)),
            ("report", getattr(self, "btn_tab_report", None)),
            ("characters", getattr(self, "btn_tab_characters", None)),
        ):
            if btn and btn.winfo_exists():
                if key == tab_key:
                    btn.config(bg=ACCENT_CYAN, fg=BTN_FG_DARK)
                else:
                    btn.config(bg=BG_SUB, fg=TEXT_MAIN)

    def _switch_main_tab(self, tab_key):
        self._active_main_tab = tab_key
        if hasattr(self, "main_notebook") and self.main_notebook.winfo_exists():
            if tab_key == "options":
                target = self.tab_options
            elif tab_key == "report":
                target = self.tab_report
            elif tab_key == "characters":
                target = self.tab_characters
            else:
                target = self.tab_scanner
            self.main_notebook.select(target)
        self._set_top_tab_buttons(tab_key)
        if tab_key == "report":
            self._refresh_report_tab()
        elif tab_key == "characters":
            self._refresh_characters_tab()

    def _on_notebook_tab_changed(self, _event=None):
        if not hasattr(self, "main_notebook"):
            return
        sel = self.main_notebook.select()
        if sel == str(self.tab_options):
            tab_key = "options"
        elif sel == str(self.tab_report):
            tab_key = "report"
        elif sel == str(self.tab_characters):
            tab_key = "characters"
        else:
            tab_key = "scanner"
        self._active_main_tab = tab_key
        self._set_top_tab_buttons(tab_key)
        if tab_key == "report":
            self._refresh_report_tab()

    def _t(self, key, term_key=None, **kwargs):
        lang = self.lang_var.get() if hasattr(self, "lang_var") else getattr(self, "saved_ui_lang", "fr-FR")
        humor = bool(self.humor_var.get()) if hasattr(self, "humor_var") else bool(getattr(self, "saved_ui_humor", False))
        mode = "humor" if humor else "serious"
        pack = I18N_MESSAGES.get(lang, I18N_MESSAGES["fr-FR"])
        tpl = pack.get(mode, {}).get(key) or I18N_MESSAGES["fr-FR"]["serious"].get(key, key)
        if term_key and "term" not in kwargs:
            kwargs["term"] = TECHNICAL_TERMS.get(term_key, term_key)
        return tpl.format(**kwargs)

    def _on_lang_changed(self, _event=None):
        code = LANG_LABELS.get(self.lang_label_var.get(), "fr-FR")
        self.lang_var.set(code)
        self._save_ui_prefs()
        self._apply_i18n_ui()

    def _update_lang_preview(self):
        if not hasattr(self, "lbl_lang_preview"):
            return
        sample = self._t("shutdown_in", term_key="cic", sec=45)
        self.lbl_lang_preview.config(text=f"{self._t('preview_prefix')} : {sample}")

    def _apply_i18n_ui(self):
        if hasattr(self, "lbl_lang_title"):
            self.lbl_lang_title.config(text=self._t("lang_label"))
        if hasattr(self, "chk_humor"):
            self.chk_humor.config(text=self._t("humor_label"))
        char_label = self._t("tab_characters")
        if hasattr(self, "main_notebook"):
            try:
                self.main_notebook.tab(self.tab_scanner, text=self._t("tab_scanner"))
                self.main_notebook.tab(self.tab_options, text=self._t("tab_options"))
                self.main_notebook.tab(self.tab_report, text=self._t("tab_report"))
                if hasattr(self, "tab_characters"):
                    self.main_notebook.tab(self.tab_characters, text=char_label)
            except Exception:
                pass
        if hasattr(self, "btn_tab_scanner"):
            self.btn_tab_scanner.config(text=self._t("tab_scanner"))
        if hasattr(self, "btn_tab_options"):
            self.btn_tab_options.config(text=self._t("tab_options"))
        if hasattr(self, "btn_tab_report"):
            self.btn_tab_report.config(text=self._t("tab_report"))
        if hasattr(self, "btn_tab_characters") and self.btn_tab_characters.winfo_exists():
            self.btn_tab_characters.config(text=char_label)
        self._update_lang_preview()

    def _build_options_tab(self, parent):
        wrap = tk.Frame(parent, bg=BG_MAIN)
        wrap.pack(fill="both", expand=True, pady=(4, 8))

        # 0. Langue & Ton des alertes (termes techniques intacts sans Mode humour)
        card_lang = self._card(wrap, padx=14, pady=12)
        card_lang.pack(fill="x", pady=(0, 10))
        self.lbl_lang_section_hdr = self._card_header(card_lang, "🌐", self._t("lang_section"))
        self.lbl_lang_section_hdr.pack(anchor="w", pady=(0, 8))

        row_lang = tk.Frame(card_lang, bg=BG_CARD)
        row_lang.pack(fill="x")

        self.lbl_lang_title = tk.Label(
            row_lang, text=self._t("lang_label"), fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 10)
        )
        self.lbl_lang_title.pack(side="left", padx=(0, 8))

        init_lang = getattr(self, "saved_ui_lang", "fr-FR")
        if init_lang not in LANG_LABELS.values():
            init_lang = "fr-FR"
        init_humor = bool(getattr(self, "saved_ui_humor", False))
        rev_labels = {v: k for k, v in LANG_LABELS.items()}

        self.lang_var = tk.StringVar(value=init_lang)
        self.humor_var = tk.BooleanVar(value=init_humor)
        self.lang_label_var = tk.StringVar(value=rev_labels.get(init_lang, "Français"))

        self.cmb_lang = ttk.Combobox(
            row_lang,
            textvariable=self.lang_label_var,
            values=list(LANG_LABELS.keys()),
            state="readonly",
            width=16,
            font=("Segoe UI", 10),
        )
        self.cmb_lang.pack(side="left", padx=(0, 16))
        self.cmb_lang.bind("<<ComboboxSelected>>", self._on_lang_changed)

        self.chk_humor = tk.Checkbutton(
            row_lang,
            text=self._t("humor_label"),
            variable=self.humor_var,
            command=self._on_lang_changed,
            bg=BG_CARD,
            fg=TEXT_MAIN,
            selectcolor=BG_SUB,
            activebackground=BG_CARD,
            activeforeground=TEXT_MAIN,
            font=("Segoe UI", 10),
        )
        self.chk_humor.pack(side="left")

        self.lbl_lang_preview = tk.Label(
            card_lang,
            text="",
            bg=BG_SUB,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9, "italic"),
            anchor="w",
            padx=10,
            pady=6,
        )
        self.lbl_lang_preview.pack(fill="x", pady=(8, 0))
        self._update_lang_preview()

        # 1. Apparence & SDE
        card_app = self._card(wrap, padx=14, pady=12)
        card_app.pack(fill="x", pady=(0, 10))
        self._card_header(card_app, "🎨", "Apparence & Données SDE").pack(anchor="w", pady=(0, 8))

        row_app = tk.Frame(card_app, bg=BG_CARD)
        row_app.pack(fill="x")
        tk.Label(row_app, text="Thème :", fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 10)).pack(
            side="left", padx=(0, 8)
        )
        self.cmb_theme = ttk.Combobox(
            row_app,
            textvariable=self.var_theme,
            values=list(THEMES.keys()),
            state="readonly",
            width=28,
            font=("Segoe UI", 10),
        )
        self.cmb_theme.pack(side="left", padx=(0, 14))
        self.cmb_theme.bind("<<ComboboxSelected>>", self._on_theme_selected)

        self.btn_sync_sde = tk.Button(
            row_app,
            text="📚 Sync SDE",
            bg=BG_SUB,
            fg=TEXT_MAIN,
            relief="flat",
            padx=12,
            pady=5,
            font=("Segoe UI", 9, "bold"),
            command=lambda: self.sync_sde_lookup(manual=True),
        )
        self.btn_sync_sde.pack(side="left", padx=(0, 12))

        self.lbl_sde_status = tk.Label(
            row_app,
            text=f"Lookup : {len(self.types_lookup)} types",
            fg=TEXT_MUTED,
            bg=BG_CARD,
            font=("Consolas", 9),
        )
        self.lbl_sde_status.pack(side="left")

        # 2. Marché & Rafraîchissement des prix
        card_mkt = self._card(wrap, padx=14, pady=12)
        card_mkt.pack(fill="x", pady=(0, 10))
        self._card_header(card_mkt, "💱", "Marché & Rafraîchissement des prix").pack(
            anchor="w", pady=(0, 8)
        )

        row_mkt = tk.Frame(card_mkt, bg=BG_CARD)
        row_mkt.pack(fill="x")

        tk.Label(row_mkt, text="Hub :", fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 10)).pack(
            side="left", padx=(0, 6)
        )
        self.options_cmb_market_hub = ttk.Combobox(
            row_mkt,
            textvariable=self.var_market_hub,
            values=list(MARKET_HUBS.keys()),
            state="readonly",
            width=12,
            font=("Segoe UI", 10),
        )
        self.options_cmb_market_hub.pack(side="left", padx=(0, 12))
        self.options_cmb_market_hub.bind(
            "<<ComboboxSelected>>", self._on_market_hub_changed
        )

        tk.Label(row_mkt, text="Mode :", fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 10)).pack(
            side="left", padx=(0, 6)
        )
        self.options_cmb_market_mode = ttk.Combobox(
            row_mkt,
            textvariable=self.var_market_mode,
            values=list(MARKET_PRICE_MODES.keys()),
            state="readonly",
            width=14,
            font=("Segoe UI", 10),
        )
        self.options_cmb_market_mode.pack(side="left", padx=(0, 12))
        self.options_cmb_market_mode.bind("<<ComboboxSelected>>", self._on_market_mode_changed)

        self._market_hub_combos = [
            w for w in (getattr(self, "scanner_cmb_market_hub", None), self.options_cmb_market_hub)
            if w is not None
        ]
        self._market_mode_combos = [
            w for w in (getattr(self, "scanner_cmb_market_mode", None), self.options_cmb_market_mode)
            if w is not None
        ]

        self.btn_options_refresh_prices = tk.Button(
            row_mkt,
            text="💱 Rafraîchir maintenant",
            bg=ACCENT_CYAN,
            fg=BTN_FG_DARK,
            relief="flat",
            padx=12,
            pady=5,
            font=("Segoe UI", 9, "bold"),
            command=lambda: self.refresh_market_prices(force=True),
        )
        self.btn_options_refresh_prices.pack(side="left")

        row_auto = tk.Frame(card_mkt, bg=BG_CARD)
        row_auto.pack(fill="x", pady=(10, 0))
        tk.Checkbutton(
            row_auto,
            text="Rafraîchissement automatique des prix",
            variable=self.var_auto_price_refresh,
            bg=BG_CARD,
            fg=TEXT_MAIN,
            selectcolor=BG_SUB,
            activebackground=BG_CARD,
            activeforeground=TEXT_MAIN,
            font=("Segoe UI", 10),
            command=self._save_ui_prefs,
        ).pack(side="left", padx=(0, 12))

        tk.Label(
            row_auto, text="Intervalle (min) :", fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 10)
        ).pack(side="left", padx=(0, 6))
        ent_ttl = tk.Entry(
            row_auto,
            textvariable=self.var_price_ttl_min,
            bg=BG_SUB,
            fg=TEXT_MAIN,
            relief="flat",
            width=6,
            font=("Consolas", 10),
        )
        ent_ttl.pack(side="left")
        ent_ttl.bind("<FocusOut>", lambda _e: self._save_ui_prefs())
        ent_ttl.bind("<Return>", lambda _e: self._save_ui_prefs())

        # 3. Profils de flotte & Comportement
        card_prof = self._card(wrap, padx=14, pady=12)
        card_prof.pack(fill="x")
        self._card_header(card_prof, "⬢", "Profils de flotte & Presse-papiers").pack(
            anchor="w", pady=(0, 8)
        )

        row_prof = tk.Frame(card_prof, bg=BG_CARD)
        row_prof.pack(fill="x")
        tk.Label(row_prof, text="Profil :", fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 10)).pack(
            side="left", padx=(0, 6)
        )
        self.cmb_profile = ttk.Combobox(
            row_prof,
            textvariable=self.var_profile,
            values=self._all_profile_names(),
            state="readonly",
            width=24,
            font=("Segoe UI", 10),
        )
        self.cmb_profile.pack(side="left", padx=(0, 8))
        self.cmb_profile.bind("<<ComboboxSelected>>", self._on_profile_selected)

        tk.Button(
            row_prof,
            text="💾 Sauvegarder profil",
            bg=BG_SUB,
            fg=ACCENT_CYAN,
            relief="flat",
            padx=10,
            pady=4,
            font=("Segoe UI", 9, "bold"),
            command=self._save_current_profile_dialog,
        ).pack(side="left", padx=(0, 12))

        tk.Checkbutton(
            row_prof,
            text="Auto-coller Survey Scanner (Ctrl+C)",
            variable=self.var_auto_paste,
            bg=BG_CARD,
            fg=TEXT_MAIN,
            selectcolor=BG_SUB,
            activebackground=BG_CARD,
            activeforeground=TEXT_MAIN,
            font=("Segoe UI", 10),
            command=self._on_auto_paste_toggled,
        ).pack(side="left")

        # 4. Options overlay
        ov_card = self._card(wrap, padx=14, pady=12)
        ov_card.pack(fill="x", pady=(10, 0))
        self._card_header(ov_card, "🗗", "Options overlay").pack(anchor="w", pady=(0, 8))

        cfg_grid = tk.Frame(ov_card, bg=BG_CARD)
        cfg_grid.pack(fill="x")
        overlay_options = [
            ("Système / Site", self.ov_sys),
            ("Temps avant coupure Industrial Core", self.ov_triage),
            ("Heavy Water", self.ov_hw),
            ("Volume (m³)", self.ov_vol),
            ("Valeur (ISK)", self.ov_val),
            ("Rendement réel", self.ov_rate),
            ("Temps avant fin de belt", self.ov_eta),
        ]
        for idx, (txt, var) in enumerate(overlay_options):
            r, c = divmod(idx, 4)
            cfg_grid.columnconfigure(c, weight=1)
            tk.Checkbutton(
                cfg_grid,
                text=txt,
                variable=var,
                bg=BG_CARD,
                fg=TEXT_MAIN,
                selectcolor=BG_SUB,
                activebackground=BG_CARD,
                activeforeground=TEXT_MAIN,
                font=("Segoe UI", 10),
                command=self._update_overlay,
            ).grid(row=r, column=c, sticky="w", padx=(0, 10), pady=2)

        alpha_row = tk.Frame(ov_card, bg=BG_CARD)
        alpha_row.pack(fill="x", pady=(10, 0))
        tk.Label(
            alpha_row,
            text="Opacité :",
            fg=TEXT_MUTED,
            bg=BG_CARD,
            font=("Segoe UI", 10),
        ).pack(side="left", padx=(0, 8))
        self.lbl_alpha_val = tk.Label(
            alpha_row,
            text="95%",
            fg=ACCENT_CYAN,
            bg=BG_CARD,
            font=("Consolas", 10, "bold"),
            width=4,
            anchor="e",
        )
        self.lbl_alpha_val.pack(side="right")
        ttk.Scale(
            alpha_row,
            from_=0.35,
            to=1.0,
            variable=self.ov_alpha,
            orient="horizontal",
            style="ODN.Horizontal.TScale",
            command=self._on_overlay_alpha_change,
        ).pack(side="left", fill="x", expand=True)

        row_back = tk.Frame(wrap, bg=BG_MAIN)
        row_back.pack(fill="x", pady=(14, 0))
        tk.Button(
            row_back,
            text="← Retour au scanner",
            bg=ACCENT_CYAN,
            fg=BTN_FG_DARK,
            activebackground=ACCENT_CYAN,
            activeforeground=BTN_FG_DARK,
            relief="flat",
            padx=16,
            pady=7,
            font=("Segoe UI", 10, "bold"),
            command=lambda: self._switch_main_tab("scanner"),
        ).pack(side="right")

    # ==========================================================================
    # PRESSE-PAPIERS, RESET, PARSING & REGROUPEMENT
    # ==========================================================================
    def _read_clipboard_safe(self):
        try:
            text = self.clipboard_get()
            return text if isinstance(text, str) else ""
        except tk.TclError:
            return ""

    def _seed_clipboard_baseline(self):
        raw = self._read_clipboard_safe().strip()
        if raw:
            self._last_clipboard_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _looks_like_survey_scan(self, raw):
        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        if not lines:
            return False
        matches = 0
        for line in lines:
            parts = re.split(r"\t+|\s{2,}", line)
            if len(parts) >= 2 and re.sub(r"[^\d]", "", parts[1]):
                matches += 1
        return matches >= 1

    def paste_scanner_data(self, silent=False):
        raw = self._read_clipboard_safe().strip()
        if not raw:
            if not silent:
                messagebox.showwarning("Presse-papiers vide", "Aucune donnée copiée.")
            return
        if silent and not self._looks_like_survey_scan(raw):
            return
        self._last_clipboard_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        self.txt_scan.delete("1.0", "end")
        self.txt_scan.insert("1.0", raw)
        self.analyze_scan()

    def _on_auto_paste_toggled(self):
        if self.var_auto_paste.get():
            self.var_auto_paste_status.set("Auto-coller : actif")
        else:
            self.var_auto_paste_status.set("Auto-coller : pause")

    def _poll_clipboard_auto_paste(self):
        if not self.var_auto_paste.get():
            self.var_auto_paste_status.set("Auto-coller : pause")
            return
        raw = self._read_clipboard_safe().strip()
        if not raw:
            return
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        if digest != self._last_clipboard_hash:
            self._last_clipboard_hash = digest
            if self._looks_like_survey_scan(raw):
                self.var_auto_paste_status.set("Auto-coller : scan détecté")
                self.paste_scanner_data(silent=True)
            else:
                self.var_auto_paste_status.set("Auto-coller : ignoré (non-scan)")

    def reset_scan_data(self):
        """Remet toutes les données de scan, deltas, rendements et comptes à rebours à 0."""
        self.txt_scan.delete("1.0", "end")
        self.items = []
        self.scan_history = []
        self.initial_scan_vol = None
        self.initial_scan_val = None
        self.initial_asteroid_count = None
        self.has_delta_metrics = False
        self.mining_rate = None
        self.eta_seconds = None
        self.core_shutdown_lead_seconds = ALERT_RED_SECONDS
        self.core_countdown_remaining = None
        self.hw_needed_value = None
        self.hw_shortage_value = None
        self.hw_status_text = "—"
        self.hw_status_color = TEXT_MUTED
        self.last_scan_snapshot = None
        self.prev_scan_metrics = None
        self.kpi_deltas = {"vol": "", "val": "", "rate": "", "eta": ""}
        self.last_scan_time_str = "--:--:--"
        self.eta_label_text = "Fin estimée à --:--:--"

        self.lbl_scan_badge.config(text="Scan : --:--:--Z", fg=ACCENT_CYAN)
        self.lbl_last_scan.config(text="Dernier scan : --:--:-- UTC")
        self.lbl_triage.config(text="—", bg=BG_SUB, fg=TEXT_MUTED)
        self.kpi_labels["eta"].config(text="—", fg=ACCENT_AMBER)
        self.lbl_hw_needed.config(text="—", fg=TEXT_MAIN)
        self.lbl_hw_status.config(text="—", fg=TEXT_MUTED)
        self.box_triage.config(bg=BG_SUB, highlightbackground=BORDER, highlightthickness=2)
        self.box_hw.config(bg=BG_SUB, highlightbackground=BORDER, highlightthickness=2)

        self._seed_clipboard_baseline()
        self._render_data()

    # ==========================================================================
    # SYNC SDE INTÉGRÉE
    # ==========================================================================
    def sync_sde_lookup(self, manual=True):
        if self._sde_sync_in_progress:
            return
        self._sde_sync_in_progress = True
        self.btn_sync_sde.config(state="disabled", text="⏳ SDE...")

        def worker():
            try:
                lookup = build_types_lookup_from_sde(TYPES_DB_FILE)

                def apply_ok():
                    self.types_lookup = lookup
                    if hasattr(self, "lbl_sde_status"):
                        self.lbl_sde_status.config(text=f"Lookup : {len(lookup)} types")
                    self.analyze_scan(record_snapshot=False)
                    if manual:
                        messagebox.showinfo(
                            "Sync SDE",
                            f"{len(lookup)} types enregistrés dans {TYPES_DB_FILE}.",
                        )

                self.after(0, apply_ok)
            except Exception as exc:
                if manual:
                    self.after(
                        0,
                        lambda err=str(exc): messagebox.showerror(
                            "Erreur Sync SDE", f"Impossible de lire le SDE : {err}"
                        ),
                    )
            finally:
                self.after(
                    0,
                    lambda: (
                        setattr(self, "_sde_sync_in_progress", False),
                        self.btn_sync_sde.config(state="normal", text="📚 Sync SDE"),
                    ),
                )

        threading.Thread(target=worker, daemon=True).start()

    def _refresh_esi_location(self):
        if not self.sso.character_id and not self.sso.refresh_token:
            return

        def worker():
            sys_name = self.sso.fetch_current_system()
            if sys_name:
                self.after(0, lambda: self.var_system.set(sys_name))

        threading.Thread(target=worker, daemon=True).start()

    def _grow_window_for_table(self, row_count):
        visible_rows = max(6, min(row_count, 24))
        self.tree.configure(height=visible_rows)
        if row_count > 6 and row_count != self._last_auto_grow_rows:
            self._last_auto_grow_rows = row_count
            self.update_idletasks()
            req_h = self.scroll_content.winfo_reqheight() + 36
            screen_h = self.winfo_screenheight() - 60
            target_h = min(max(self.winfo_height(), req_h), max(600, screen_h))
            if target_h > self.winfo_height():
                self.geometry(f"{self.winfo_width()}x{target_h}")

    @staticmethod
    def _parse_number_token(raw_str):
        cleaned = (
            str(raw_str or "")
            .replace("\u00a0", " ")
            .replace("\u202f", " ")
            .strip()
        )
        num_str = re.sub(r"[^\d.,]", "", cleaned)
        if not num_str:
            return None
        if "," in num_str and "." in num_str:
            num_str = num_str.replace(",", "")
        elif num_str.count(",") == 1 and len(num_str.split(",")[1]) <= 2:
            num_str = num_str.replace(",", ".")
        else:
            num_str = num_str.replace(",", "")
        try:
            return float(num_str)
        except ValueError:
            return None

    def _parse_scan_volume_m3(self, parts):
        """Extrait uniquement le nombre situé juste avant m3 / m³."""
        if len(parts) >= 3:
            for col in parts[2:]:
                col_clean = (
                    col.replace("\u00a0", " ")
                    .replace("\u202f", " ")
                    .strip()
                )
                match = re.search(r"([0-9][0-9\s.,]*?)\s*m[3³]\b", col_clean, re.IGNORECASE)
                if match:
                    val = self._parse_number_token(match.group(1))
                    if val is not None and val > 0:
                        return val
        return None

    def _parse_scan_value_isk(self, parts):
        """Extrait la valeur totale en ISK affichée dans une ligne de Survey Scanner."""
        if len(parts) >= 3:
            for col in parts[2:]:
                col_str = col.strip()
                if "isk" in col_str.lower():
                    val = self._parse_number_token(col_str)
                    if val is not None:
                        return val
            cand = parts[2].strip()
            if not re.search(r"[a-zA-Z]", cand):
                val = self._parse_number_token(cand)
                if val is not None:
                    return val
        return 0.0

    def analyze_scan(self, record_snapshot=True):
        self.types_lookup = load_types_lookup()
        self.xlsx_vols, self.xlsx_yields = {}, {}
        raw = self.txt_scan.get("1.0", "end").strip()
        grouped = {}
        unresolved = []

        for line in raw.splitlines():
            line = line.replace("\u00a0", " ").replace("\u202f", " ").strip()
            if not line:
                continue
            parts = re.split(r"\t+|\s{2,}", line)
            if len(parts) >= 2:
                name = parts[0].strip()
                qty_str = re.sub(r"[^\d]", "", parts[1])
                if not qty_str:
                    continue
                qty = int(qty_str)
                key = normalize_ore_name(name)

                fallback_vols = {**ORE_VOLUMES, **self.xlsx_vols}
                type_id, vol_unit = resolve_ore_name(
                    name, self.types_lookup, ORE_TYPE_IDS, fallback_vols
                )
                if type_id is None:
                    unresolved.append(name)

                scan_vol = self._parse_scan_volume_m3(parts)
                vol = scan_vol if scan_vol is not None else (qty * vol_unit)
                val = self._parse_scan_value_isk(parts)

                if key in grouped:
                    grouped[key]["qty"] += qty
                    grouped[key]["vol"] += vol
                    grouped[key]["val"] += val
                    grouped[key]["asteroids"] += 1
                    if grouped[key]["type_id"] is None and type_id is not None:
                        grouped[key]["type_id"] = type_id
                else:
                    grouped[key] = {
                        "name": name,
                        "key": key,
                        "type_id": type_id,
                        "qty": qty,
                        "vol": vol,
                        "val": val,
                        "asteroids": 1,
                    }

        items = []
        for entry in grouped.values():
            entry["val_m3"] = (entry["val"] / entry["vol"]) if entry["vol"] > 0 else 0.0
            items.append(entry)

        self.items = items

        now_dt = datetime.datetime.now(datetime.timezone.utc)
        now_ts = now_dt.timestamp()
        total_vol = sum(i["vol"] for i in self.items)
        total_val = sum(i["val"] for i in self.items)

        if record_snapshot and total_vol > 0:
            current_snap = {"ts": now_ts, "vol": total_vol, "val": total_val}
            if self.initial_scan_vol is None or total_vol > self.initial_scan_vol:
                self.initial_scan_vol = total_vol
                self.initial_scan_val = total_val

            if len(self.scan_history) >= 1:
                prev_snap = self.scan_history[-1]
                prev_vol = prev_snap["vol"]
                prev_val = prev_snap["val"]
                dt = max(now_ts - prev_snap["ts"], 1e-6)
                delta_vol = prev_vol - total_vol

                self.kpi_deltas["vol"] = f"({fmt_signed_int(total_vol - prev_vol)} m³)"
                self.kpi_deltas["val"] = f"({fmt_signed_int(total_val - prev_val)} ISK)"

                if delta_vol > 0:
                    new_rate = round(delta_vol / dt, 2)
                    new_eta = total_vol / new_rate
                    self.mining_rate = new_rate
                elif self.mining_rate and self.mining_rate > 0:
                    new_rate = self.mining_rate
                    new_eta = total_vol / new_rate
                else:
                    new_rate = None
                    new_eta = None

                if new_eta is not None and new_rate:
                    prev_m = self.prev_scan_metrics or {}
                    prev_rate = prev_m.get("rate")
                    prev_eta = prev_m.get("eta")

                    self.kpi_deltas["rate"] = (
                        f"({fmt_signed_float(new_rate - prev_rate)} m³/s)"
                        if prev_rate is not None
                        else ""
                    )
                    self.kpi_deltas["eta"] = (
                        f"({fmt_signed_duration(new_eta - prev_eta)})"
                        if prev_eta is not None
                        else ""
                    )

                    self.has_delta_metrics = True
                    self.eta_seconds = new_eta
                    self.core_countdown_remaining = max(
                        0, int(round(new_eta - self.core_shutdown_lead_seconds))
                    )
                    self.prev_scan_metrics = {
                        "vol": total_vol,
                        "val": total_val,
                        "rate": new_rate,
                        "eta": new_eta,
                    }

            # Fenêtre glissante : efface le scan le plus ancien pour ne garder que les 2 derniers
            self.scan_history.append(current_snap)
            if len(self.scan_history) > 2:
                self.scan_history.pop(0)

            self.last_scan_snapshot = (now_ts, total_vol)
            self.last_scan_time_str = now_dt.strftime("%H:%M:%S")
            if self.session_recording:
                self._record_session_scan(now_dt, total_vol, total_val)
            self.lbl_scan_badge.config(
                text=f"Scan : {self.last_scan_time_str}Z", fg=ACCENT_CYAN
            )
            self.lbl_last_scan.config(
                text=f"Dernier scan : {self.last_scan_time_str} UTC"
            )

        if unresolved:
            uniq = sorted(set(unresolved))
            self.lbl_prices_badge.config(
                text=f"Lookup : {len(uniq)} inconnu(s)", fg=ACCENT_AMBER
            )
        else:
            self.lbl_prices_badge.config(text="Prix : Scan", fg=ACCENT_CYAN)
        self._render_data()

    def _get_mineral_icon_photo(self, mineral_name):
        key = normalize_ore_name(mineral_name)
        if key in self._mineral_icons:
            return self._mineral_icons[key]

        type_id = MINERAL_TYPE_IDS.get(key)
        if not type_id:
            return None

        cache_path = os.path.join(ICON_CACHE_DIR, f"{type_id}.png")
        if os.path.exists(cache_path):
            try:
                photo = tk.PhotoImage(file=cache_path)
                # Redimensionner proprement vers ~32px si besoin
                if photo.width() > 36:
                    factor = max(1, round(photo.width() / 32))
                    photo = photo.subsample(factor, factor)
                self._mineral_icons[key] = photo
                return photo
            except Exception:
                pass

        if key not in self._mineral_icon_loading:
            self._mineral_icon_loading.add(key)
            url = f"https://images.evetech.net/types/{type_id}/icon?size=64"

            def worker():
                try:
                    req = urllib.request.Request(
                        url, headers={"User-Agent": "ODN-Mining-Calc/delta-v3"}
                    )
                    with urllib.request.urlopen(req, timeout=12) as resp:
                        data = resp.read()
                    if data:
                        with open(cache_path, "wb") as f:
                            f.write(data)
                        self.after(0, lambda: self._on_icon_downloaded(key, cache_path))
                except Exception:
                    pass
                finally:
                    self.after(0, lambda: self._mineral_icon_loading.discard(key))

            threading.Thread(target=worker, daemon=True).start()
        return None

    def _on_icon_downloaded(self, key, cache_path):
        try:
            photo = tk.PhotoImage(file=cache_path)
            if photo.width() > 36:
                factor = max(1, round(photo.width() / 32))
                photo = photo.subsample(factor, factor)
            self._mineral_icons[key] = photo
            self._render_data()
        except Exception:
            pass

    def _get_selected_price_mode(self):
        return MARKET_PRICE_MODES.get(self.var_market_mode.get(), "sell")

    def _sync_market_combos(self, event=None):
        widget = event.widget if event is not None else None
        hub_val = self.var_market_hub.get()
        mode_val = self.var_market_mode.get()
        for cmb in getattr(self, "_market_hub_combos", []):
            if cmb is not widget and cmb.winfo_exists() and cmb.get() != hub_val:
                cmb.set(hub_val)
        for cmb in getattr(self, "_market_mode_combos", []):
            if cmb is not widget and cmb.winfo_exists() and cmb.get() != mode_val:
                cmb.set(mode_val)

    def _on_market_hub_changed(self, event=None):
        self._sync_market_combos(event)
        self.refresh_market_prices(force=False)

    def _on_market_mode_changed(self, event=None):
        self._sync_market_combos(event)
        if self.market_prices:
            self.market_price_source = "market"
            self._render_data()
        else:
            self.refresh_market_prices(force=False)

    def refresh_market_prices(self, force=False):
        if self._price_fetch_in_progress:
            return
        hub_name = self.var_market_hub.get() or "Jita"
        station_id = MARKET_HUBS.get(hub_name, 60003760)
        type_ids = list(MINERAL_TYPE_IDS.values())

        self._price_fetch_in_progress = True
        if hasattr(self, "btn_refresh_prices") and self.btn_refresh_prices.winfo_exists():
            self.btn_refresh_prices.config(state="disabled", text="⏳ Prix...")
        if hasattr(self, "btn_options_refresh_prices") and self.btn_options_refresh_prices.winfo_exists():
            self.btn_options_refresh_prices.config(state="disabled", text="⏳ Prix...")

        def worker():
            try:
                prices = fetch_fuzzwork_mineral_prices(type_ids, station_id=station_id, force_refresh=force)

                def apply_ok():
                    self.market_prices = prices
                    self._last_price_refresh_ts = time.time()
                    self.market_price_source = "market" if prices else "scan"
                    self._render_data()

                self.after(0, apply_ok)
            except Exception:
                def apply_fallback():
                    if not self.market_prices:
                        self.market_price_source = "scan"
                    self.lbl_prices_badge.config(
                        text=f"Prix : Scan (repli {hub_name})", fg=ACCENT_AMBER
                    )

                self.after(0, apply_fallback)
            finally:
                self.after(
                    0,
                    lambda: (
                        setattr(self, "_price_fetch_in_progress", False),
                        self.btn_refresh_prices.config(state="normal", text="💱 Prix") if hasattr(self, "btn_refresh_prices") and self.btn_refresh_prices.winfo_exists() else None,
                        self.btn_options_refresh_prices.config(state="normal", text="💱 Rafraîchir maintenant") if hasattr(self, "btn_options_refresh_prices") and self.btn_options_refresh_prices.winfo_exists() else None,
                    ),
                )

        threading.Thread(target=worker, daemon=True).start()

    def _on_asteroid_price_source_changed(self, _event=None):
        src_choice = self.var_asteroid_price_source.get()
        if src_choice in ("Prix Jita sell", "Prix Jita buy") and not self.market_prices:
            self.refresh_market_prices(force=False)
        else:
            self._render_data()

    def _render_data(self):
        total_vol = sum(i["vol"] for i in self.items)
        mode_key = self._get_selected_price_mode()
        hub_name = self.var_market_hub.get() or "Jita"
        mode_label = "Sell" if mode_key == "sell" else "Buy"
        use_market = bool(self.market_prices) and self.market_price_source == "market"

        ast_src = self.var_asteroid_price_source.get() if hasattr(self, "var_asteroid_price_source") else "Prix scanner"
        ast_use_jita = ast_src in ("Prix Jita sell", "Prix Jita buy") and bool(self.market_prices)
        ast_mode_key = "sell" if ast_src == "Prix Jita sell" else "buy"

        total_val = 0.0
        market_hits = 0
        for i in self.items:
            base_val = float(i.get("val", 0.0) or 0.0)
            key = i.get("key") or normalize_ore_name(i["name"])
            if ast_use_jita and i["vol"] > 0:
                recipe = ORE_MINERALS.get(key, {})
                if recipe:
                    ore_isk = 0.0
                    batches = i["qty"] / 100.0
                    for m_name, m_qty in recipe.items():
                        m_tid = MINERAL_TYPE_IDS.get(normalize_ore_name(m_name))
                        m_p = float((self.market_prices.get(m_tid) or {}).get(ast_mode_key, 0.0) or 0.0) if m_tid else 0.0
                        ore_isk += batches * float(m_qty) * m_p
                    if ore_isk > 0:
                        i["display_val"] = ore_isk
                        market_hits += 1
                    else:
                        i["display_val"] = base_val
                else:
                    i["display_val"] = base_val
            else:
                i["display_val"] = base_val
            i["val_m3"] = (i["display_val"] / i["vol"]) if i["vol"] > 0 else 0.0
            total_val += i["display_val"]

        if ast_use_jita and market_hits > 0:
            self.lbl_prices_badge.config(text=f"Prix : {ast_src}", fg=ACCENT_GREEN)
        else:
            self.lbl_prices_badge.config(text="Prix : Scan", fg=ACCENT_CYAN)

        vol_txt = f"{fmt_int(total_vol)} m³"
        if self.kpi_deltas["vol"]:
            vol_txt = f"{vol_txt} {self.kpi_deltas['vol']}"
        val_txt = f"{fmt_int(total_val)} ISK"
        if self.kpi_deltas["val"]:
            val_txt = f"{val_txt} {self.kpi_deltas['val']}"

        self.kpi_labels["vol"].config(text=vol_txt)
        self.kpi_labels["val"].config(text=val_txt)

        if self.has_delta_metrics and self.mining_rate and self.mining_rate > 0 and total_vol > 0:
            if self.eta_seconds is None:
                self.eta_seconds = total_vol / self.mining_rate
            secs = int(max(0, self.eta_seconds))
            h, rem = divmod(secs, 3600)
            m, s = divmod(rem, 60)
            rate_txt = f"{self.mining_rate} m³/s"
            if self.kpi_deltas["rate"]:
                rate_txt = f"{rate_txt} {self.kpi_deltas['rate']}"
            end_dt = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=secs)
            end_utc_str = end_dt.strftime("%H:%M:%S UTC")
            eta_txt = f"{h}h {m:02d}m {s:02d}s ({end_utc_str})"
            if self.kpi_deltas["eta"]:
                eta_txt = f"{eta_txt} {self.kpi_deltas['eta']}"
            self.kpi_labels["rate"].config(text=rate_txt)
            self.kpi_labels["eta"].config(text=eta_txt, fg=ACCENT_AMBER)
            self.eta_label_text = f"Fin estimée à {end_utc_str}"
        else:
            self.eta_seconds = None
            self.kpi_labels["rate"].config(text="—")
            self.kpi_labels["eta"].config(text="—", fg=ACCENT_AMBER)
            self.eta_label_text = "Fin estimée à --:--:--"

        self._recompute_triage_metrics()

        for _it in self.items:
            _it["pct"] = (_it["vol"] / total_vol * 100.0) if total_vol > 0 else 0.0
        self.items.sort(key=lambda x: x.get("display_val", x["val"]) if self.sort_col == "val" else x.get(self.sort_col, 0), reverse=self.sort_desc)
        for row in self.tree.get_children():
            self.tree.delete(row)
        for i in self.items:
            pct = (i["vol"] / total_vol * 100) if total_vol > 0 else 0.0
            self.tree.insert(
                "",
                "end",
                values=(
                    i["name"],
                    fmt_int(i["qty"]),
                    fmt_int(i["vol"]),
                    f"{pct:.1f}%",
                    fmt_int(i.get("display_val", i["val"])),
                    fmt_isk_m3(i["val_m3"]),
                ),
            )

        self._grow_window_for_table(len(self.items))

        totals = {}
        for i in self.items:
            key = i.get("key") or normalize_ore_name(i["name"])
            recipe = ORE_MINERALS.get(key, {})
            for m_name, m_qty in recipe.items():
                totals[m_name] = totals.get(m_name, 0.0) + (i["qty"] // 100) * float(m_qty)

        for w in self.min_grid.winfo_children():
            w.destroy()

        cols_per_row = 3
        for col_idx in range(cols_per_row):
            self.min_grid.columnconfigure(col_idx, weight=0, uniform="")

        mineral_entries = sorted(totals.items(), key=lambda x: x[0].lower())
        active_cols = min(cols_per_row, max(1, len(mineral_entries)))
        for col_idx in range(active_cols):
            self.min_grid.columnconfigure(col_idx, weight=1, uniform="min")

        minerals_total_isk = 0.0
        has_any_mineral_price = False
        for idx, (m_name, m_qty) in enumerate(mineral_entries):
            row_idx, col_idx = divmod(idx, cols_per_row)
            padx = (0, 6) if col_idx < active_cols - 1 else (0, 0)
            pady = (0, 6) if idx + cols_per_row < len(mineral_entries) else (0, 0)

            card = tk.Frame(self.min_grid, bg=BG_SUB, padx=10, pady=6)
            card.grid(row=row_idx, column=col_idx, sticky="ew", padx=padx, pady=pady)

            icon_photo = self._get_mineral_icon_photo(m_name)
            if icon_photo is not None:
                tk.Label(card, image=icon_photo, bg=BG_SUB).pack(side="left", padx=(0, 8))
            else:
                tk.Label(
                    card, text="◆", fg=ACCENT_CYAN, bg=BG_SUB, font=("Segoe UI", 12, "bold")
                ).pack(side="left", padx=(0, 8))

            text_box = tk.Frame(card, bg=BG_SUB)
            text_box.pack(side="left", fill="both", expand=True)
            tk.Label(text_box, text=m_name, fg=TEXT_MUTED, bg=BG_SUB, font=("Segoe UI", 9)).pack(
                anchor="w"
            )
            m_txt = fmt_int(m_qty) if m_qty >= 10 else fmt_float(m_qty, 2)
            tk.Label(
                text_box, text=m_txt, fg=TEXT_MAIN, bg=BG_SUB, font=("Segoe UI", 11, "bold")
            ).pack(anchor="w")

            m_tid = MINERAL_TYPE_IDS.get(normalize_ore_name(m_name))
            m_val_txt = "—"
            m_val_fg = TEXT_MUTED
            if use_market and m_tid and m_tid in self.market_prices:
                unit_p = float(self.market_prices[m_tid].get(mode_key, 0.0))
                if unit_p > 0:
                    m_val = m_qty * unit_p
                    minerals_total_isk += m_val
                    has_any_mineral_price = True
                    m_val_txt = f"{fmt_int(m_val)} ISK"
                    m_val_fg = ACCENT_GREEN
            tk.Label(
                card,
                text=m_val_txt,
                fg=m_val_fg,
                bg=BG_SUB,
                font=("Consolas", 9, "bold"),
            ).pack(side="right", padx=(8, 0))

        if hasattr(self, "lbl_minerals_total"):
            if has_any_mineral_price:
                self.lbl_minerals_total.config(
                    text=f"Total estimé ({hub_name} {mode_label}) : {fmt_int(minerals_total_isk)} ISK",
                    fg=ACCENT_GREEN,
                )
            else:
                self.lbl_minerals_total.config(
                    text="Total estimé : —",
                    fg=TEXT_MUTED,
                )

        self._update_overlay()

    def _sort_by(self, col):
        if self.sort_col == col:
            self.sort_desc = not self.sort_desc
        else:
            self.sort_col = col
            self.sort_desc = True
        self._render_data()

    def _simulate_mining(self):
        if not self.items:
            return
        for i in self.items:
            i["qty"] = int(i["qty"] * 0.9)
            key = i.get("key") or normalize_ore_name(i["name"])
            vol_unit = (
                (i["vol"] / (i["qty"] / 0.9))
                if i["qty"] > 0
                else self.xlsx_vols.get(key, ORE_VOLUMES.get(key, 10.0))
            )
            i["vol"] = i["qty"] * vol_unit
            i["val"] = i["val"] * 0.9
            i["val_m3"] = (i["val"] / i["vol"]) if i["vol"] > 0 else 0.0
        self.analyze_scan(record_snapshot=True)

    def _set_triage_test(self, secs):
        self.has_delta_metrics = True
        self.eta_seconds = float(secs)
        self.core_countdown_remaining = max(
            0, int(round(self.eta_seconds - self.core_shutdown_lead_seconds))
        )
        self._recompute_triage_metrics()

    def _missing_911_fields(self):
        return [
            (var, ent)
            for var, ent in getattr(self, "pos_entries", [])
            if not var.get().strip()
        ]

    def _on_pos_field_change(self, var, entry):
        if var.get().strip():
            entry.config(highlightbackground=BORDER, highlightthickness=1)
        self._refresh_911_state(highlight_missing=False)

    def _refresh_911_state(self, highlight_missing=False):
        missing = self._missing_911_fields()
        ready = len(missing) == 0

        if highlight_missing:
            for var, ent in getattr(self, "pos_entries", []):
                if not var.get().strip():
                    ent.config(highlightbackground=ACCENT_RED, highlightthickness=2)
                else:
                    ent.config(highlightbackground=BORDER, highlightthickness=1)

        if hasattr(self, "lbl_911_status"):
            if ready:
                self.lbl_911_status.config(text="prêt", fg=ACCENT_GREEN)
            else:
                self.lbl_911_status.config(
                    text="informations manquantes", fg=ACCENT_AMBER
                )

        if hasattr(self, "btn_delve_911") and self.btn_delve_911.winfo_exists():
            frame = self.btn_delve_911.master
            if ready:
                self.btn_delve_911.config(
                    state="normal",
                    bg="#B91C1C",
                    fg="#FFFFFF",
                    cursor="hand2",
                )
                frame.config(bg="#FCA5A5", highlightbackground="#EF4444")
            else:
                self.btn_delve_911.config(
                    state="disabled",
                    bg="#4B1D24",
                    fg="#94A3B8",
                    cursor="arrow",
                )
                frame.config(bg=BG_SUB, highlightbackground=BORDER)

    def _reset_fields(self):
        self.var_system.set("")
        self.var_site.set("")
        self.var_rorq.set("")
        self.var_cyno.set("")
        for _var, ent in getattr(self, "pos_entries", []):
            ent.config(highlightbackground=BORDER, highlightthickness=1)
        self._refresh_911_state(highlight_missing=False)

    def _open_delve_911_modal(self):
        if self._missing_911_fields():
            self._refresh_911_state(highlight_missing=True)
            return
        msg = (
            f"!bping all Rorqual Tackled\n"
            f"Rorqual Name: {self.var_rorq.get().strip()}\n"
            f"System : {self.var_system.get().strip()}\n"
            f"Location In System (Anomaly or Moon): {self.var_site.get().strip()}\n"
            f"Name of Cyno (On perch, 300km away): {self.var_cyno.get().strip()}"
        )
        win = tk.Toplevel(self)
        win.title("Delve 911")
        w, h = 500, 250
        win.overrideredirect(True)
        win.configure(bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1)
        x = self.winfo_rootx() + max(0, (self.winfo_width() - w) // 2)
        y = self.winfo_rooty() + max(0, (self.winfo_height() - h) // 2)
        win.geometry(f"{w}x{h}+{x}+{y}")
        win.attributes("-topmost", True)
        win.bind("<Escape>", lambda _e: win.destroy())

        # Barre d'accent gauche rouge (style overlay)
        accent_bar = tk.Frame(win, bg=ACCENT_RED, width=4)
        accent_bar.pack(side="left", fill="y")

        body = tk.Frame(win, bg=BG_CARD)
        body.pack(side="left", fill="both", expand=True)

        hdr = tk.Frame(body, bg=BG_CARD)
        hdr.pack(fill="x", padx=14, pady=(12, 6))
        tk.Label(
            hdr,
            text="Message Delve 911 prêt à copier :",
            fg=ACCENT_RED,
            bg=BG_CARD,
            font=("Segoe UI", 11, "bold"),
        ).pack(side="left")

        btn_x = tk.Label(
            hdr,
            text="×",
            fg=TEXT_MUTED,
            bg=BG_CARD,
            font=("Segoe UI", 13, "bold"),
            cursor="hand2",
            padx=4,
        )
        btn_x.pack(side="right")
        btn_x.bind("<Button-1>", lambda _e: win.destroy())

        t = tk.Text(
            body,
            height=7,
            bg=BG_SUB,
            fg=TEXT_MAIN,
            relief="flat",
            highlightbackground=BORDER,
            highlightthickness=1,
            font=("Consolas", 10),
        )
        t.pack(fill="both", expand=True, padx=14)
        t.insert("1.0", msg)
        t.config(state="disabled")

        btn_row = tk.Frame(body, bg=BG_CARD)
        btn_row.pack(fill="x", padx=14, pady=12)

        def do_copy():
            self.clipboard_clear()
            self.clipboard_append(msg)
            btn_copy.config(text="✅ Copié !", bg=ACCENT_GREEN, fg=BTN_FG_DARK)

        btn_copy = tk.Button(
            btn_row,
            text="📋 Copier dans le presse-papiers",
            bg=ACCENT_CYAN,
            fg=BTN_FG_DARK,
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            pady=6,
            command=do_copy,
        )
        btn_copy.pack(side="left", fill="x", expand=True, padx=(0, 8))

        btn_close = tk.Button(
            btn_row,
            text="Fermer",
            bg=BG_SUB,
            fg=TEXT_MAIN,
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=18,
            pady=6,
            command=win.destroy,
        )
        btn_close.pack(side="right")

        win.bind("<Escape>", lambda _e: win.destroy())

    # ==========================================================================
    # OVERLAY FLOTTANT & BOUCLE TEMPS RÉEL
    # ==========================================================================
    def _set_overlay_button_state(self, active):
        if active:
            self.btn_overlay.config(text="Overlay actif", bg=ACCENT_CYAN, fg=BTN_FG_DARK)
        else:
            self.btn_overlay.config(text="Activer l'overlay", bg=BG_SUB, fg=ACCENT_CYAN)

    def _apply_overlay_alpha(self):
        alpha = max(0.35, min(1.0, float(self.ov_alpha.get())))
        self.lbl_alpha_val.config(text=f"{int(round(alpha * 100))}%")
        if self.overlay_win and self.overlay_win.winfo_exists():
            try:
                self.overlay_win.attributes("-alpha", alpha)
            except Exception:
                pass

    def _on_overlay_alpha_change(self, _value):
        self._apply_overlay_alpha()

    @staticmethod
    def _fmt_compact_isk(val):
        abs_v = abs(float(val or 0.0))
        if abs_v >= 1e9:
            return f"{val / 1e9:.2f}B ISK"
        if abs_v >= 1e6:
            return f"{val / 1e6:.2f}M ISK"
        if abs_v >= 1e3:
            return f"{val / 1e3:.1f}K ISK"
        return f"{int(round(val)):,} ISK".replace(",", " ")

    @staticmethod
    def _fmt_compact_m3(val):
        abs_v = abs(float(val or 0.0))
        if abs_v >= 1e6:
            return f"{val / 1e6:.2f}M m³"
        if abs_v >= 1e3:
            return f"{val / 1e3:.1f}K m³"
        return f"{int(round(val)):,} m³".replace(",", " ")

    def _toggle_overlay(self):
        if self.overlay_win and self.overlay_win.winfo_exists():
            try:
                self.overlay_geometry = self.overlay_win.geometry()
                self._save_ui_prefs()
            except Exception:
                pass
            self.overlay_win.destroy()
            self.overlay_win = None
            self.ov_rows = {}
            self.ov_canvas = None
            self._set_overlay_button_state(False)
            return

        win = tk.Toplevel(self)
        win.title("EST - Mining survey Overlay")
        win.geometry(self.overlay_geometry or "440x186+40+40")
        win.minsize(300, 118)
        win.overrideredirect(True)
        win.configure(bg=BG_CARD)
        win.attributes("-topmost", True)
        win.protocol("WM_DELETE_WINDOW", self._toggle_overlay)
        self.overlay_win = win

        canvas = tk.Canvas(
            win,
            bg=BG_CARD,
            highlightthickness=0,
            bd=0,
        )
        canvas.pack(fill="both", expand=True)
        self.ov_canvas = canvas

        drag_state = {"x": 0, "y": 0}
        resize_state = {"active": False, "x": 0, "y": 0, "w": 0, "h": 0}

        def start_drag(event):
            if resize_state["active"]:
                return
            drag_state["x"] = event.x_root - win.winfo_x()
            drag_state["y"] = event.y_root - win.winfo_y()

        def do_drag(event):
            if resize_state["active"]:
                return
            win.geometry(f"+{event.x_root - drag_state['x']}+{event.y_root - drag_state['y']}")

        def start_resize(event):
            resize_state["active"] = True
            resize_state["x"] = event.x_root
            resize_state["y"] = event.y_root
            resize_state["w"] = max(300, win.winfo_width())
            resize_state["h"] = max(118, win.winfo_height())
            return "break"

        def do_resize(event):
            if not resize_state["active"]:
                return
            new_w = max(300, resize_state["w"] + (event.x_root - resize_state["x"]))
            new_h = max(118, resize_state["h"] + (event.y_root - resize_state["y"]))
            win.geometry(f"{new_w}x{new_h}")
            self._draw_compact_overlay_frame()
            return "break"

        def stop_resize(_event):
            if resize_state["active"]:
                resize_state["active"] = False
                self.overlay_geometry = win.geometry()
                self._save_ui_prefs()
            return "break"

        canvas.bind("<ButtonPress-1>", start_drag)
        canvas.bind("<B1-Motion>", do_drag)
        canvas.bind("<Configure>", lambda _e: self._draw_compact_overlay_frame())

        btn_close = tk.Label(
            canvas,
            text="×",
            fg=TEXT_MUTED,
            bg=BG_CARD,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2",
        )
        btn_close.place(relx=1.0, x=-8, y=5, anchor="ne")
        btn_close.bind("<Button-1>", lambda _e: self._toggle_overlay())

        grip = tk.Label(
            canvas,
            text="◢",
            fg=TEXT_MUTED,
            bg=BG_CARD,
            font=("Segoe UI", 9),
            cursor="size_nw_se",
        )
        grip.place(relx=1.0, rely=1.0, x=-4, y=-2, anchor="se")
        grip.bind("<ButtonPress-1>", start_resize)
        grip.bind("<B1-Motion>", do_resize)
        grip.bind("<ButtonRelease-1>", stop_resize)

        # Bloc supérieur (fidèle à la disposition d'origine)
        lbl_top_title = tk.Label(
            canvas,
            text="VALEUR RESTANTE ESTIMÉE",
            fg=TEXT_MUTED,
            bg=BG_CARD,
            font=("Segoe UI", 8, "bold"),
        )
        lbl_top_scan = tk.Label(
            canvas,
            text="scanné à l'instant",
            fg=TEXT_MUTED,
            bg=BG_CARD,
            font=("Segoe UI", 8),
        )
        lbl_big_val = tk.Label(
            canvas,
            text="0 ISK",
            fg=TEXT_MAIN,
            bg=BG_CARD,
            font=("Segoe UI", 22, "bold"),
            anchor="w",
        )
        lbl_big_vol = tk.Label(
            canvas,
            text="—",
            fg=ACCENT_CYAN,
            bg=BG_CARD,
            font=("Segoe UI", 15, "bold"),
            anchor="e",
        )
        lbl_vol_sub = tk.Label(
            canvas,
            text="VOLUME RESTANT",
            fg=TEXT_MUTED,
            bg=BG_CARD,
            font=("Segoe UI", 7, "bold"),
            anchor="e",
        )
        lbl_meta = tk.Label(
            canvas,
            text="0 / 0 astéroïde restant - sur 0 astéroïde scanné",
            fg=TEXT_MUTED,
            bg=BG_CARD,
            font=("Consolas", 8),
            anchor="w",
        )

        # Zone des options supplémentaires sous la barre de progression (même ergonomie)
        extras_frame = tk.Frame(canvas, bg=BG_CARD, highlightthickness=0, bd=0)
        extras_frame.bind("<ButtonPress-1>", start_drag)
        extras_frame.bind("<B1-Motion>", do_drag)

        extra_specs = {
            "sys": ("SYSTÈME / SITE", TEXT_MAIN),
            "triage": ("TEMPS AVANT COUPURE INDUSTRIAL CORE", TEXT_MAIN),
            "hw": ("HEAVY WATER", TEXT_MAIN),
            "rate": ("RENDEMENT RÉEL", ACCENT_GREEN),
            "eta": ("TEMPS AVANT FIN DE BELT", ACCENT_AMBER),
        }
        extra_tiles = {}
        for key, (label_txt, fg_color) in extra_specs.items():
            box = tk.Frame(extras_frame, bg=BG_CARD, highlightthickness=0, bd=0)
            lbl_k = tk.Label(
                box,
                text=label_txt,
                fg=TEXT_MUTED,
                bg=BG_CARD,
                font=("Segoe UI", 7, "bold"),
                anchor="w",
            )
            lbl_v = tk.Label(
                box,
                text="—",
                fg=fg_color,
                bg=BG_CARD,
                font=("Segoe UI", 11, "bold"),
                anchor="w",
            )
            lbl_k.pack(anchor="w")
            lbl_v.pack(anchor="w")
            for w in (box, lbl_k, lbl_v):
                w.bind("<ButtonPress-1>", start_drag)
                w.bind("<B1-Motion>", do_drag)
            extra_tiles[key] = {"frame": box, "title": lbl_k, "value": lbl_v}

        self.ov_rows = {
            "top_title": lbl_top_title,
            "top_scan": lbl_top_scan,
            "big_val": lbl_big_val,
            "big_vol": lbl_big_vol,
            "vol_sub": lbl_vol_sub,
            "meta": lbl_meta,
            "extras_frame": extras_frame,
            "extra_tiles": extra_tiles,
            "grip": grip,
        }

        for key in ("top_title", "top_scan", "big_val", "big_vol", "vol_sub", "meta"):
            self.ov_rows[key].bind("<ButtonPress-1>", start_drag)
            self.ov_rows[key].bind("<B1-Motion>", do_drag)

        self._draw_compact_overlay_frame()
        self._apply_overlay_alpha()
        self._set_overlay_button_state(True)
        self._update_overlay()

    def _draw_compact_overlay_frame(self):
        canvas = getattr(self, "ov_canvas", None)
        if not (canvas and canvas.winfo_exists()):
            return
        w = max(300, canvas.winfo_width())
        h = max(118, canvas.winfo_height())
        canvas.configure(bg=BG_CARD)
        canvas.delete("hud_frame")

        # Barre d'accent gauche + cadre fin discret (ergonomie d'origine)
        ov_accent = getattr(self, "_overlay_border_color", ACCENT_CYAN)
        canvas.create_rectangle(0, 0, 4, h, fill=ov_accent, outline="", tags="hud_frame")
        canvas.create_rectangle(4, 0, w - 1, h - 1, fill="", outline=BORDER if ov_accent == ACCENT_CYAN else ov_accent, width=1, tags="hud_frame")

        if "top_title" not in self.ov_rows:
            return

        active_extras = self.ov_rows.get("_active_extras", [])
        show_val = bool(self.ov_val.get())
        show_vol = bool(self.ov_vol.get())

        scale_x = max(0.82, min(1.25, w / 440.0))
        title_sz = max(8, int(round(8 * scale_x)))
        val_sz = max(18, int(round(22 * scale_x)))
        vol_sz = max(13, int(round(15 * scale_x)))
        sub_sz = max(7, int(round(7 * scale_x)))
        meta_sz = max(8, int(round(8 * scale_x)))

        self.ov_rows["top_title"].configure(font=("Segoe UI", title_sz, "bold"))
        self.ov_rows["top_scan"].configure(font=("Segoe UI", title_sz))
        self.ov_rows["big_val"].configure(font=("Segoe UI", val_sz, "bold"))
        self.ov_rows["big_vol"].configure(font=("Segoe UI", vol_sz, "bold"))
        self.ov_rows["vol_sub"].configure(font=("Segoe UI", sub_sz, "bold"))
        self.ov_rows["meta"].configure(font=("Consolas", meta_sz))

        left_x = 16
        right_x = w - 16

        # Ligne du haut
        self.ov_rows["top_title"].place(x=left_x, y=10, anchor="nw")
        self.ov_rows["top_scan"].place(x=w - 28, y=10, anchor="ne")

        # Ligne principale : Valeur restante à gauche, Volume restant à droite
        if show_val:
            self.ov_rows["big_val"].place(x=left_x, y=30, anchor="nw")
        else:
            self.ov_rows["big_val"].place_forget()

        if show_vol:
            self.ov_rows["big_vol"].place(x=right_x, y=32, anchor="ne")
            self.ov_rows["vol_sub"].place(x=right_x, y=58, anchor="ne")
        else:
            self.ov_rows["big_vol"].place_forget()
            self.ov_rows["vol_sub"].place_forget()

        # Ligne astéroïdes restants (sans chevauchement avec "VOLUME RESTANT")
        meta_y = 74 if (show_val or show_vol) else 34
        self.ov_rows["meta"].place(x=left_x, y=meta_y, anchor="nw")

        # Barre de progression sous la ligne d'astéroïdes
        bar_y = meta_y + 22
        bar_x0 = left_x
        bar_x1 = max(bar_x0 + 60, right_x)
        canvas.create_rectangle(
            bar_x0, bar_y, bar_x1, bar_y + 3, fill=BG_SUB, outline="", tags="hud_frame"
        )
        pct = max(0.0, min(1.0, float(getattr(self, "_overlay_pct_remaining", 1.0))))
        fill_w = (bar_x1 - bar_x0) * pct
        if fill_w > 0:
            canvas.create_rectangle(
                bar_x0, bar_y, bar_x0 + fill_w, bar_y + 3, fill=ACCENT_CYAN, outline="", tags="hud_frame"
            )

        # Zone des options supplémentaires sous la barre de progression
        extras_frame = self.ov_rows["extras_frame"]
        extra_tiles = self.ov_rows["extra_tiles"]
        for t in extra_tiles.values():
            t["frame"].grid_forget()

        if active_extras:
            extras_y = bar_y + 12
            extras_w = max(240, right_x - left_x)
            extras_h = max(36, h - extras_y - 10)
            extras_frame.place(x=left_x, y=extras_y, width=extras_w, height=extras_h)

            cols = 3 if (w >= 430 and len(active_extras) >= 3) else (2 if len(active_extras) >= 2 else 1)
            for c in range(3):
                extras_frame.columnconfigure(c, weight=0, uniform="")
            for c in range(cols):
                extras_frame.columnconfigure(c, weight=1, uniform="ov_extras")

            for idx, key in enumerate(active_extras):
                r, c = divmod(idx, cols)
                t = extra_tiles[key]
                t["frame"].grid(row=r, column=c, sticky="nw", padx=(0, 10), pady=(0, 6))
        else:
            extras_frame.place_forget()

    def _update_overlay(self):
        if not (self.overlay_win and self.overlay_win.winfo_exists() and self.ov_rows):
            return

        total_vol = sum(i["vol"] for i in self.items)
        total_val = sum(i.get("display_val", i["val"]) for i in self.items)
        asteroid_count = sum(i.get("asteroids", 1) for i in self.items)
        if asteroid_count > 0 and (self.initial_asteroid_count is None or asteroid_count > self.initial_asteroid_count):
            self.initial_asteroid_count = asteroid_count
        base_vol = self.initial_scan_vol if (self.initial_scan_vol and self.initial_scan_vol > 0) else total_vol
        self._overlay_pct_remaining = (total_vol / base_vol) if base_vol > 0 else 0.0

        if self.last_scan_snapshot:
            age_s = max(0, int(time.time() - self.last_scan_snapshot[0]))
            if age_s < 90:
                scan_txt = "scanné à l'instant"
            else:
                m, s = divmod(age_s, 60)
                if m < 60:
                    scan_txt = f"scanné il y a {m} min {s:02d}s"
                else:
                    h, m = divmod(m, 60)
                    scan_txt = f"scanné il y a {h}h {m:02d}m {s:02d}s"
        else:
            scan_txt = "aucun scan"

        base_ast = self.initial_asteroid_count if (self.initial_asteroid_count and self.initial_asteroid_count > 0) else asteroid_count
        rem_label = "astéroïde restant" if asteroid_count <= 1 else "astéroïdes restants"
        scan_label = "astéroïde scanné" if base_ast <= 1 else "astéroïdes scannés"
        meta_txt = f"{asteroid_count} / {base_ast} {rem_label} - sur {base_ast} {scan_label}".replace(",", " ")

        self.ov_rows["top_title"].config(text="VALEUR RESTANTE ESTIMÉE", bg=BG_CARD, fg=TEXT_MUTED)
        self.ov_rows["top_scan"].config(text=scan_txt, bg=BG_CARD, fg=TEXT_MUTED)
        self.ov_rows["big_val"].config(text=self._fmt_compact_isk(total_val), bg=BG_CARD, fg=TEXT_MAIN)
        self.ov_rows["big_vol"].config(text=self._fmt_compact_m3(total_vol) if total_vol > 0 else "—", bg=BG_CARD, fg=ACCENT_CYAN)
        self.ov_rows["vol_sub"].config(text="VOLUME RESTANT", bg=BG_CARD, fg=TEXT_MUTED)
        self.ov_rows["meta"].config(text=meta_txt, bg=BG_CARD, fg=TEXT_MUTED)

        extra_tiles = self.ov_rows["extra_tiles"]
        active_extras = []

        if self.ov_sys.get():
            sys_txt = self.var_system.get().strip() or "—"
            site_txt = self.var_site.get().strip()
            loc_txt = f"{sys_txt} · {site_txt}" if site_txt else sys_txt
            extra_tiles["sys"]["value"].config(text=loc_txt, bg=BG_CARD, fg=TEXT_MAIN)
            active_extras.append("sys")

        if self.ov_triage.get():
            eta_alert = self._get_eta_alert_color()
            if self.has_delta_metrics and self.core_countdown_remaining is not None:
                rem = max(0, self.core_countdown_remaining)
                ch, cr = divmod(rem, 3600)
                cm, cs = divmod(cr, 60)
                c_str = f"{ch}:{cm:02d}:{cs:02d}" if ch > 0 else f"{cm:02d}:{cs:02d}"
            else:
                c_str = "—"
            extra_tiles["triage"]["value"].config(
                text=c_str,
                bg=BG_CARD,
                fg=eta_alert if eta_alert is not None else TEXT_MAIN,
            )
            active_extras.append("triage")

        if self.ov_hw.get():
            extra_tiles["hw"]["value"].config(
                text=self.hw_status_text if self.hw_status_text != "—" else "—",
                bg=BG_CARD,
                fg=self.hw_status_color,
            )
            active_extras.append("hw")

        if self.ov_rate.get():
            extra_tiles["rate"]["value"].config(
                text=f"{self.mining_rate} m³/s" if self.mining_rate else "—",
                bg=BG_CARD,
                fg=ACCENT_GREEN,
            )
            active_extras.append("rate")

        if self.ov_eta.get():
            if self.eta_seconds is not None:
                eh, er = divmod(int(max(0, self.eta_seconds)), 3600)
                em, es = divmod(er, 60)
                eta_str = f"{eh}h {em:02d}m {es:02d}s"
            else:
                eta_str = "—"
            extra_tiles["eta"]["value"].config(
                text=eta_str,
                bg=BG_CARD,
                fg=ACCENT_AMBER,
            )
            active_extras.append("eta")

        for t in extra_tiles.values():
            t["frame"].config(bg=BG_CARD)
            t["title"].config(bg=BG_CARD, fg=TEXT_MUTED)

        self.ov_rows["_active_extras"] = active_extras
        self.ov_rows["extras_frame"].config(bg=BG_CARD)

        for child in self.ov_canvas.winfo_children():
            if isinstance(child, tk.Label) and child.cget("text") in ("×", "◢"):
                child.config(bg=BG_CARD, fg=TEXT_MUTED)

        self._draw_compact_overlay_frame()

    def _start_loops(self):
        now_dt = datetime.datetime.now(datetime.timezone.utc)
        now = now_dt.strftime("%H:%M:%S")
        self.lbl_utc.config(text=f"UTC : {now} EVE Time")

        self._poll_clipboard_auto_paste()

        now_ts = now_dt.timestamp()
        self.blink_state = not self.blink_state
        eta_alert = self._get_eta_alert_color()

        if self.has_delta_metrics and self.eta_seconds is not None:
            if self.eta_seconds > 0:
                self.eta_seconds = max(0.0, self.eta_seconds - 1.0)
            eta_rem = int(max(0, round(self.eta_seconds)))
            core_rem = max(0, eta_rem - self.core_shutdown_lead_seconds)
            self.core_countdown_remaining = core_rem

            eh, er = divmod(eta_rem, 3600)
            em, es = divmod(er, 60)
            ch, cr = divmod(core_rem, 3600)
            cm, cs = divmod(cr, 60)

            # Compte à rebours live pour la carte "Capital Industrial Core" (00:00 à 5 min avant 0 m³)
            core_txt = f"{ch}:{cm:02d}:{cs:02d}" if ch > 0 else f"{cm:02d}:{cs:02d}"
            self.lbl_triage.config(
                text=core_txt,
                bg=BG_SUB,
                fg=eta_alert if eta_alert is not None else TEXT_MAIN,
            )

            # Heure de fin estimée synchronisée
            end_dt = now_dt + datetime.timedelta(seconds=eta_rem)
            end_utc_str = end_dt.strftime("%H:%M:%S UTC")
            self.eta_label_text = f"Fin estimée à {end_utc_str}"

            # Compte à rebours live pour la carte "Temps avant fin de belt" (couleur fixe, sans alerte)
            eta_live = f"{eh}h {em:02d}m {es:02d}s ({end_utc_str})"
            if self.kpi_deltas["eta"]:
                eta_live = f"{eta_live} {self.kpi_deltas['eta']}"
            self.kpi_labels["eta"].config(
                text=eta_live,
                fg=ACCENT_AMBER,
            )

            triage_border = eta_alert if (eta_alert is not None and self.blink_state) else BORDER
        else:
            self.lbl_triage.config(text="—", bg=BG_SUB, fg=TEXT_MUTED)
            self.kpi_labels["eta"].config(text="—", fg=ACCENT_AMBER)
            triage_border = BORDER

        self.box_triage.config(
            bg=BG_SUB, highlightbackground=triage_border, highlightthickness=2
        )

        hw_shortage = (
            self.has_delta_metrics
            and self.hw_shortage_value is not None
            and self.hw_shortage_value > 0
        )
        hw_border = ACCENT_RED if (hw_shortage and self.blink_state) else BORDER
        self.box_hw.config(bg=BG_SUB, highlightbackground=hw_border, highlightthickness=2)

        if self.overlay_win and self.overlay_win.winfo_exists():
            if self.ov_triage.get() and eta_alert is not None:
                ov_border = triage_border
            elif self.ov_hw.get() and hw_shortage:
                ov_border = hw_border
            else:
                ov_border = ACCENT_CYAN
            self._overlay_border_color = ov_border
            self.overlay_win.config(bg=BG_CARD, highlightthickness=0)
            self._apply_overlay_alpha()
            self._update_overlay()
        else:
            self._set_overlay_button_state(False)

        if self.var_auto_price_refresh.get() and not self._price_fetch_in_progress:
            ttl_val = self._parse_positive_float(self.var_price_ttl_min.get())
            ttl_sec = max(60.0, (ttl_val if ttl_val and ttl_val > 0 else 15.0) * 60.0)
            if (now_ts - self._last_price_refresh_ts) >= ttl_sec:
                self._last_price_refresh_ts = now_ts
                self.refresh_market_prices(force=True)

        if (self.sso.character_id or self.sso.refresh_token) and (
            now_ts - self._last_loc_sync >= 30
        ):
            self._last_loc_sync = now_ts
            self._refresh_esi_location()



        self.after(1000, self._start_loops)



    # ==========================================================================
    # GESTION DES THÈMES (EXTENSIBLE)
    # ==========================================================================
    def _load_saved_theme_name(self):
        if os.path.exists(UI_CONFIG_FILE):
            try:
                with open(UI_CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.overlay_geometry = data.get("overlay_geometry")
                if "auto_price_refresh" in data:
                    self.var_auto_price_refresh.set(bool(data.get("auto_price_refresh")))
                if "price_ttl_min" in data:
                    ttl_saved = str(data.get("price_ttl_min")).strip()
                    if ttl_saved:
                        self.var_price_ttl_min.set(ttl_saved)
                self.saved_ui_lang = data.get("ui_lang", "fr-FR")
                self.saved_ui_humor = bool(data.get("ui_humor", False))
                name = data.get("theme")
                if name in THEMES:
                    return name
            except Exception:
                pass
        return DEFAULT_THEME_NAME

    def _save_theme_name(self, name):
        self._save_ui_prefs(theme_name=name)

    def _save_ui_prefs(self, theme_name=None):
        try:
            data = {}
            if os.path.exists(UI_CONFIG_FILE):
                with open(UI_CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
            if not isinstance(data, dict):
                data = {}
            data["theme"] = theme_name or getattr(self, "current_theme_name", DEFAULT_THEME_NAME)
            if self.overlay_geometry:
                data["overlay_geometry"] = self.overlay_geometry
            data["auto_price_refresh"] = bool(self.var_auto_price_refresh.get())
            data["price_ttl_min"] = self.var_price_ttl_min.get().strip() or "15"
            if hasattr(self, "lang_var"):
                data["ui_lang"] = self.lang_var.get()
            if hasattr(self, "humor_var"):
                data["ui_humor"] = bool(self.humor_var.get())
            with open(UI_CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    @staticmethod
    def _load_custom_profiles():
        if os.path.exists(PROFILES_FILE):
            try:
                with open(PROFILES_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return data if isinstance(data, dict) else {}
            except Exception:
                pass
        return {}

    def _all_profile_names(self):
        merged = list(FLEET_PROFILES.keys())
        for k in sorted(getattr(self, "custom_profiles", {}).keys()):
            if k not in merged:
                merged.append(k)
        return merged

    def _on_profile_selected(self, _event=None):
        name = self.var_profile.get()
        prof = self.custom_profiles.get(name) or FLEET_PROFILES.get(name)
        if not prof:
            return
        self.var_hw_cycle.set(str(prof.get("hw_cycle", "1000")))
        self.core_shutdown_lead_seconds = int(prof.get("lead_seconds", ALERT_RED_SECONDS))
        self.ov_sys.set(bool(prof.get("ov_sys", True)))
        self.ov_triage.set(bool(prof.get("ov_triage", True)))
        self.ov_hw.set(bool(prof.get("ov_hw", True)))
        self.ov_vol.set(bool(prof.get("ov_vol", False)))
        self.ov_val.set(bool(prof.get("ov_val", True)))
        self.ov_rate.set(bool(prof.get("ov_rate", False)))
        self.ov_eta.set(bool(prof.get("ov_eta", False)))
        self.ov_alpha.set(float(prof.get("ov_alpha", 0.95)))
        self._apply_overlay_alpha()
        self._recompute_triage_metrics()

    def _save_current_profile_dialog(self):
        win = tk.Toplevel(self)
        win.title("Sauvegarder un profil de flotte")
        win.geometry("360x140")
        win.configure(bg=BG_CARD)
        win.transient(self)
        win.grab_set()

        tk.Label(
            win,
            text="Nom du profil :",
            fg=TEXT_MAIN,
            bg=BG_CARD,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w", padx=14, pady=(14, 4))

        ent = tk.Entry(win, bg=BG_SUB, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 10))
        ent.pack(fill="x", padx=14, ipady=4)
        ent.insert(0, self.var_profile.get())
        ent.focus_set()

        def do_save():
            name = ent.get().strip()
            if not name:
                return
            self.custom_profiles[name] = {
                "hw_cycle": self.var_hw_cycle.get().strip() or "0",
                "lead_seconds": self.core_shutdown_lead_seconds,
                "ov_sys": self.ov_sys.get(),
                "ov_triage": self.ov_triage.get(),
                "ov_hw": self.ov_hw.get(),
                "ov_vol": self.ov_vol.get(),
                "ov_val": self.ov_val.get(),
                "ov_rate": self.ov_rate.get(),
                "ov_eta": self.ov_eta.get(),
                "ov_alpha": float(self.ov_alpha.get()),
            }
            try:
                with open(PROFILES_FILE, "w", encoding="utf-8") as f:
                    json.dump(self.custom_profiles, f, indent=2, ensure_ascii=False)
            except Exception:
                pass
            self.cmb_profile["values"] = self._all_profile_names()
            self.var_profile.set(name)
            win.destroy()

        tk.Button(
            win,
            text="Enregistrer",
            bg=ACCENT_CYAN,
            fg=BTN_FG_DARK,
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            pady=5,
            command=do_save,
        ).pack(fill="x", padx=14, pady=12)

    def _copy_fleet_summary(self):
        sys_txt = self.var_system.get().strip() or "—"
        site_txt = self.var_site.get().strip() or "—"
        vol_txt = self.kpi_labels["vol"].cget("text")
        val_txt = self.kpi_labels["val"].cget("text")
        rate_txt = self.kpi_labels["rate"].cget("text")
        eta_txt = self.kpi_labels["eta"].cget("text")
        hub_txt = f"{self.var_market_hub.get()} ({self.var_market_mode.get()})"
        summary = (
            f"[EST Mining] {sys_txt} — {site_txt}\n"
            f"Vol: {vol_txt} | Est: {val_txt} [{hub_txt}]\n"
            f"Rendement: {rate_txt} | ETA: {eta_txt} | HW: {self.hw_status_text}"
        )
        self.clipboard_clear()
        self.clipboard_append(summary)
        self.var_auto_paste_status.set("Résumé copié")

    @staticmethod
    def _apply_theme_palette(name):
        global BG_MAIN, BG_CARD, BG_SUB, BG_SCAN, BORDER
        global TEXT_MAIN, TEXT_MUTED, ACCENT_CYAN, ACCENT_GREEN, ACCENT_AMBER, ACCENT_RED
        global BTN_FG_DARK, TREE_SEL
        pal = THEMES.get(name) or THEMES[DEFAULT_THEME_NAME]
        BG_MAIN = pal["BG_MAIN"]
        BG_CARD = pal["BG_CARD"]
        BG_SUB = pal["BG_SUB"]
        BG_SCAN = pal["BG_SCAN"]
        BORDER = pal["BORDER"]
        TEXT_MAIN = pal["TEXT_MAIN"]
        TEXT_MUTED = pal["TEXT_MUTED"]
        ACCENT_CYAN = pal["ACCENT_CYAN"]
        ACCENT_GREEN = pal["ACCENT_GREEN"]
        ACCENT_AMBER = pal["ACCENT_AMBER"]
        ACCENT_RED = pal["ACCENT_RED"]
        BTN_FG_DARK = pal["BTN_FG_DARK"]
        TREE_SEL = pal["TREE_SEL"]

    def _on_theme_selected(self, _event=None):
        chosen = self.var_theme.get()
        if chosen in THEMES:
            self.apply_theme(chosen, persist=True)

    def apply_theme(self, name, persist=True):
        if name not in THEMES:
            return
        self.current_theme_name = name
        self.var_theme.set(name)
        self._apply_theme_palette(name)
        if persist:
            self._save_theme_name(name)

        self.configure(bg=BG_MAIN)
        self._setup_styles()
        if hasattr(self, "canvas") and self.canvas.winfo_exists():
            self.canvas.configure(bg=BG_MAIN)
        if hasattr(self, "scroll_content") and self.scroll_content.winfo_exists():
            self.scroll_content.configure(bg=BG_MAIN)
            self._recolor_widget_tree(self.scroll_content)

        if hasattr(self, "txt_scan") and self.txt_scan.winfo_exists():
            self.txt_scan.configure(bg=BG_SCAN, fg=TEXT_MAIN, insertbackground=TEXT_MAIN)
            if self.txt_scan.master and self.txt_scan.master.winfo_exists():
                self.txt_scan.master.configure(bg=BG_SCAN, highlightbackground=BORDER)

        self._refresh_911_state(highlight_missing=False)
        self._set_overlay_button_state(bool(self.overlay_win and self.overlay_win.winfo_exists()))
        self._render_data()

        if self.overlay_win and self.overlay_win.winfo_exists():
            self.overlay_win.configure(bg=BG_CARD, highlightthickness=0)
            self._recolor_widget_tree(self.overlay_win)
            self._update_overlay()

    def _recolor_widget_tree(self, widget):
        try:
            wclass = widget.winfo_class()
            if wclass == "Frame":
                cur_bg = widget.cget("bg")
                if cur_bg in ("#0D0B09", "#0B1018", "#0A0F14", "#080E0B", "#0F0A0A", "#0A080D", "#06080B"):
                    widget.configure(bg=BG_MAIN)
                elif cur_bg in ("#171411", "#121A26", "#111922", "#0F1A14", "#1A1212", "#14101A", "#0D1218"):
                    widget.configure(bg=BG_CARD)
                elif cur_bg in ("#241E17", "#182333", "#1A2532", "#17281F", "#281B1A", "#1F1826", "#121922"):
                    widget.configure(bg=BG_SUB)
                if int(widget.cget("highlightthickness") or 0) > 0:
                    widget.configure(highlightbackground=BORDER, highlightcolor=BORDER)
            elif wclass == "Label" and widget.master is not getattr(self, "ov_canvas", None):
                cur_fg = widget.cget("fg")
                cur_bg = widget.cget("bg")
                if cur_bg in ("#0D0B09", "#0B1018", "#0A0F14", "#080E0B", "#0F0A0A", "#0A080D", "#06080B"):
                    widget.configure(bg=BG_MAIN)
                elif cur_bg in ("#171411", "#121A26", "#111922", "#0F1A14", "#1A1212", "#14101A", "#0D1218"):
                    widget.configure(bg=BG_CARD)
                elif cur_bg in ("#241E17", "#182333", "#1A2532", "#17281F", "#281B1A", "#1F1826", "#121922"):
                    widget.configure(bg=BG_SUB)
                if cur_fg in ("#94A3B8", "#B5A588", "#9FB3C8", "#94B8A7", "#C49A96", "#A89BB5", "#9FB0C4"):
                    widget.configure(fg=TEXT_MUTED)
                elif cur_fg in ("#F8FAFC", "#F8F3E8", "#EFF6FF", "#ECFDF5", "#FEF2F2", "#E6EEF8"):
                    widget.configure(fg=TEXT_MAIN)
                elif cur_fg in ("#38BDF8", "#D4AF37", "#60A5FA", "#10B981", "#EF4444", "#38A3FF"):
                    widget.configure(fg=ACCENT_CYAN)
                elif cur_fg in ("#22C55E", "#34D399", "#2DD4BF"):
                    widget.configure(fg=ACCENT_GREEN)
                elif cur_fg in ("#EAB308", "#FBBF24", "#F59E0B", "#F43F5E", "#F5B942"):
                    widget.configure(fg=ACCENT_AMBER)
                elif cur_fg in ("#DC2626", "#E05252"):
                    widget.configure(fg=ACCENT_RED)    
            elif wclass == "Entry":
                cur_bg = widget.cget("bg")
                target_bg = BG_CARD if cur_bg in ("#171411", "#121A26", "#111922", "#0F1A14", "#1A1212", "#14101A", "#0D1218") else BG_SUB
                widget.configure(bg=target_bg, fg=TEXT_MAIN, insertbackground=TEXT_MAIN)
                if int(widget.cget("highlightthickness") or 0) > 0:
                    widget.configure(highlightbackground=BORDER, highlightcolor=BORDER)
            elif wclass == "Checkbutton":
                cur_fg = widget.cget("fg")
                fg_target = ACCENT_CYAN if cur_fg in ("#38BDF8", "#D4AF37", "#60A5FA", "#10B981", "#EF4444", "#38A3FF") else TEXT_MAIN
                widget.configure(
                    bg=BG_CARD,
                    fg=fg_target,
                    selectcolor=BG_SUB,
                    activebackground=BG_CARD,
                    activeforeground=fg_target,
                )
            elif wclass == "Menubutton":
                widget.configure(
                    bg=BG_SUB,
                    fg=TEXT_MAIN,
                    activebackground=BG_SUB,
                    activeforeground=ACCENT_CYAN,
                )
                menu_name = widget.cget("menu")
                if menu_name:
                    try:
                        m = widget.nametowidget(menu_name)
                        m.configure(bg=BG_CARD, fg=TEXT_MAIN)
                    except Exception:
                        pass
            elif wclass == "Button" and widget is not getattr(self, "btn_delve_911", None):
                cur_fg = widget.cget("fg")
                cur_bg = widget.cget("bg")
                if cur_bg in ("#38BDF8", "#D4AF37", "#60A5FA", "#10B981", "#EF4444", "#38A3FF"):
                    widget.configure(bg=ACCENT_CYAN, fg=BTN_FG_DARK)
                else:
                    fg_target = cur_fg
                    if cur_fg in ("#38BDF8", "#D4AF37", "#60A5FA", "#10B981", "#EF4444", "#38A3FF"):
                        fg_target = ACCENT_CYAN
                    elif cur_fg in ("#EAB308", "#FBBF24", "#F59E0B", "#F43F5E", "#F5B942"):
                        fg_target = ACCENT_AMBER
                    elif cur_fg in ("#94A3B8", "#B5A588", "#9FB3C8", "#94B8A7", "#C49A96", "#A89BB5", "#9FB0C4"):
                        fg_target = TEXT_MUTED
                    elif cur_fg in ("#F8FAFC", "#F8F3E8", "#EFF6FF", "#ECFDF5", "#FEF2F2", "#E6EEF8"):
                        fg_target = TEXT_MAIN
                    widget.configure(bg=BG_SUB, fg=fg_target)
        except Exception:
            pass

        for child in widget.winfo_children():
            self._recolor_widget_tree(child)



    # ==========================================================================
    # SESSION DE MINAGE & RAPPORT INTÉGRÉ
    # ==========================================================================
    @staticmethod
    def _load_saved_sessions():
        if os.path.exists(SESSIONS_FILE):
            try:
                with open(SESSIONS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return data if isinstance(data, list) else []
            except Exception:
                pass
        return []

    def _save_sessions_to_disk(self):
        try:
            with open(SESSIONS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.saved_sessions[-30:], f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def toggle_mining_session(self):
        if not self.session_recording:
            now_dt = datetime.datetime.now(datetime.timezone.utc)
            proj_name = self.var_session_name.get().strip() or "Opération / Projet"
            total_vol = sum(i["vol"] for i in self.items)
            total_val = sum(i.get("display_val", i["val"]) for i in self.items)
            self.session_recording = True
            self.session_data = {
                "name": proj_name,
                "started_utc": now_dt.strftime("%Y-%m-%d %H:%M:%S UTC"),
                "started_ts": now_dt.timestamp(),
                "ended_utc": None,
                "system": self.var_system.get().strip() or "—",
                "site": self.var_site.get().strip() or "—",
                "hub": self.var_market_hub.get() or "Jita",
                "mode": self.var_market_mode.get() or "Vente (Sell)",
                "start_vol": total_vol,
                "last_vol": total_vol,
                "extracted_vol": 0.0,
                "extracted_val": 0.0,
                "scans": [],
                "minerals_estimated": {},
            }
            if total_vol > 0:
                self._record_session_scan(now_dt, total_vol, total_val)
            self.var_session_status.set(f"Session : EN COURS ({proj_name})")
        else:
            now_dt = datetime.datetime.now(datetime.timezone.utc)
            self.session_recording = False
            if self.session_data:
                self.session_data["ended_utc"] = now_dt.strftime("%Y-%m-%d %H:%M:%S UTC")
                self.session_data["minerals_estimated"] = self._compute_mineral_totals()
                self.saved_sessions.append(self.session_data)
                self._save_sessions_to_disk()
            self.var_session_status.set("Session : clôturée & enregistrée")

        self._update_session_button_ui()
        self._refresh_report_tab()

    def _record_session_scan(self, now_dt, total_vol, total_val):
        if not self.session_data:
            return
        prev_vol = self.session_data.get("last_vol")
        delta_extracted = max(0.0, float(prev_vol) - float(total_vol)) if (prev_vol is not None and prev_vol > 0) else 0.0
        self.session_data["extracted_vol"] = float(self.session_data.get("extracted_vol", 0.0)) + delta_extracted
        self.session_data["last_vol"] = float(total_vol)
        self.session_data["last_val"] = float(total_val)
        self.session_data["system"] = self.var_system.get().strip() or self.session_data.get("system", "—")
        self.session_data["site"] = self.var_site.get().strip() or self.session_data.get("site", "—")
        self.session_data["scans"].append({
            "utc": now_dt.strftime("%H:%M:%S UTC"),
            "vol": total_vol,
            "val": total_val,
            "extracted_delta": delta_extracted,
            "asteroids": sum(i.get("asteroids", 1) for i in self.items),
        })

    def _update_session_button_ui(self):
        if hasattr(self, "btn_session_toggle") and self.btn_session_toggle.winfo_exists():
            if self.session_recording:
                self.btn_session_toggle.config(
                    text="⏹ Fin session minage",
                    bg="#B91C1C",
                    fg="#FFFFFF",
                )
            else:
                self.btn_session_toggle.config(
                    text="⏺ Début session minage",
                    bg=BG_SUB,
                    fg=ACCENT_GREEN,
                )
        if hasattr(self, "btn_report_session_toggle") and self.btn_report_session_toggle.winfo_exists():
            if self.session_recording:
                self.btn_report_session_toggle.config(
                    text="⏹ Arrêter & enregistrer la session",
                    bg="#B91C1C",
                    fg="#FFFFFF",
                )
            else:
                self.btn_report_session_toggle.config(
                    text="⏺ Début session minage",
                    bg=ACCENT_GREEN,
                    fg=BTN_FG_DARK,
                )

    def _compute_mineral_totals(self):
        totals = {}
        for i in self.items:
            key = i.get("key") or normalize_ore_name(i["name"])
            recipe = ORE_MINERALS.get(key, {})
            for m_name, m_qty in recipe.items():
                totals[m_name] = totals.get(m_name, 0.0) + (i["qty"] // 100) * float(m_qty)
        return dict(sorted(totals.items(), key=lambda x: x[0].lower()))

    def _build_report_tab(self, parent):
        wrap = tk.Frame(parent, bg=BG_MAIN)
        wrap.pack(fill="both", expand=True, pady=(4, 8))

        # Barre de filtres Ledger ESI (par personnage ou consolidé, période, minerai)
        card_flt = self._card(wrap, padx=14, pady=12)
        card_flt.pack(fill="x", pady=(0, 10))
        self._card_header(card_flt, "⛏", "Rapports de minage (Individuel ou Tous personnages)").pack(
            anchor="w", pady=(0, 8)
        )

        row_f1 = tk.Frame(card_flt, bg=BG_CARD)
        row_f1.pack(fill="x", pady=(0, 6))

        tk.Label(row_f1, text="Périmètre :", fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 9)).pack(side="left", padx=(0, 4))
        self.cmb_ledger_scope = ttk.Combobox(
            row_f1, textvariable=self.var_ledger_scope, state="readonly", width=30, font=("Segoe UI", 9)
        )
        self.cmb_ledger_scope.pack(side="left", padx=(0, 10))
        self.cmb_ledger_scope.bind("<<ComboboxSelected>>", lambda _e: self._refresh_report_tab())

        tk.Label(row_f1, text="Période :", fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 9)).pack(side="left", padx=(0, 4))
        self.cmb_ledger_period = ttk.Combobox(
            row_f1,
            textvariable=self.var_ledger_period,
            values=["7 jours", "30 jours", "Mois en cours", "Tout", "Personnalisée"],
            state="readonly", width=15, font=("Segoe UI", 9),
        )
        self.cmb_ledger_period.pack(side="left", padx=(0, 10))
        self.cmb_ledger_period.bind("<<ComboboxSelected>>", self._on_ledger_period_changed)

        tk.Label(row_f1, text="Du :", fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 9)).pack(side="left", padx=(0, 3))
        ent_from = tk.Entry(row_f1, textvariable=self.var_ledger_date_from, bg=BG_SUB, fg=TEXT_MAIN, relief="flat", width=11, font=("Consolas", 9))
        ent_from.pack(side="left", padx=(0, 6), ipady=2)
        tk.Label(row_f1, text="Au :", fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 9)).pack(side="left", padx=(0, 3))
        ent_to = tk.Entry(row_f1, textvariable=self.var_ledger_date_to, bg=BG_SUB, fg=TEXT_MAIN, relief="flat", width=11, font=("Consolas", 9))
        ent_to.pack(side="left", padx=(0, 10), ipady=2)

        tk.Label(row_f1, text="Minerai :", fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 9)).pack(side="left", padx=(0, 4))
        self.cmb_ledger_ore = ttk.Combobox(
            row_f1, textvariable=self.var_ledger_ore, values=["Tous"], state="readonly", width=22, font=("Segoe UI", 9)
        )
        self.cmb_ledger_ore.pack(side="left", padx=(0, 8))
        self.cmb_ledger_ore.bind("<<ComboboxSelected>>", lambda _e: self._refresh_report_tab())

        tk.Button(
            row_f1, text="↻ Appliquer", bg=ACCENT_CYAN, fg=BTN_FG_DARK, relief="flat",
            padx=10, pady=3, font=("Segoe UI", 9, "bold"), command=self._refresh_report_tab,
        ).pack(side="left")

        # KPIs Ledger
        row_kpi = tk.Frame(card_flt, bg=BG_CARD)
        row_kpi.pack(fill="x", pady=(4, 0))
        self.lbl_ledger_kpi_qty = tk.Label(row_kpi, text="Qté minée : 0", fg=ACCENT_GREEN, bg=BG_SUB, padx=10, pady=4, font=("Consolas", 9, "bold"))
        self.lbl_ledger_kpi_qty.pack(side="left", padx=(0, 8))
        self.lbl_ledger_kpi_vol = tk.Label(row_kpi, text="Volume : 0 m³", fg=ACCENT_CYAN, bg=BG_SUB, padx=10, pady=4, font=("Consolas", 9, "bold"))
        self.lbl_ledger_kpi_vol.pack(side="left", padx=(0, 8))
        self.lbl_ledger_kpi_chars = tk.Label(row_kpi, text="Pilotes : 0", fg=TEXT_MAIN, bg=BG_SUB, padx=10, pady=4, font=("Consolas", 9, "bold"))
        self.lbl_ledger_kpi_chars.pack(side="left", padx=(0, 8))
        self.lbl_ledger_kpi_rows = tk.Label(row_kpi, text="Entrées : 0", fg=TEXT_MUTED, bg=BG_SUB, padx=10, pady=4, font=("Consolas", 9, "bold"))
        self.lbl_ledger_kpi_rows.pack(side="left")

        # Zone centrale : Tableau à gauche | Graphique à droite
        mid_report = tk.Frame(wrap, bg=BG_MAIN)
        mid_report.pack(fill="x", pady=(0, 10))
        mid_report.columnconfigure(0, weight=1, uniform="rep_mid")
        mid_report.columnconfigure(1, weight=1, uniform="rep_mid")

        card_min = self._card(mid_report, padx=14, pady=12)
        card_min.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        min_hdr = tk.Frame(card_min, bg=BG_CARD)
        min_hdr.pack(fill="x", pady=(0, 8))
        self._card_header(min_hdr, "💎", "Synthèse minerais minés (Ledger ESI)").pack(side="left")
        self.lbl_report_total = tk.Label(min_hdr, text="Qté : 0", fg=ACCENT_CYAN, bg=BG_SUB, padx=8, pady=2, font=("Consolas", 9, "bold"))
        self.lbl_report_total.pack(side="right")

        cols = ("mineral", "qty", "vol_m3", "share_pct")
        self.report_tree = ttk.Treeview(card_min, columns=cols, show="headings", height=9)
        for col, title, w, anc in (
            ("mineral", "Minerai / Type", 200, "w"),
            ("qty", "Quantité minée", 125, "e"),
            ("vol_m3", "Volume (m³)", 125, "e"),
            ("share_pct", "Part (%)", 85, "e"),
        ):
            self.report_tree.heading(col, text=title)
            self.report_tree.column(col, width=w, anchor=anc)
        self.report_tree.pack(fill="both", expand=True)

        card_chart = self._card(mid_report, padx=14, pady=12)
        card_chart.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        chart_hdr = tk.Frame(card_chart, bg=BG_CARD)
        chart_hdr.pack(fill="x", pady=(0, 8))
        self._card_header(chart_hdr, "📈", "Graphique").pack(side="left")

        tk.Label(chart_hdr, text="Vue :", fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 9)).pack(side="right", padx=(0, 4))
        cmb_chart = ttk.Combobox(
            chart_hdr,
            textvariable=self.var_chart_view,
            values=[
                "Quantité par minerai (Ledger)",
                "Quantité par personnage (Ledger)",
                "Chronologie journalière (Ledger)",
                "Volume par astéroïde (m³)",
                "Progression de session (m³)",
            ],
            state="readonly", width=27, font=("Segoe UI", 9),
        )
        cmb_chart.pack(side="right")
        cmb_chart.bind("<<ComboboxSelected>>", lambda _e: self._draw_report_chart())

        self.report_chart_canvas = tk.Canvas(
            card_chart, height=235, bg=BG_SCAN, highlightbackground=BORDER, highlightthickness=1, bd=0,
        )
        self.report_chart_canvas.pack(fill="both", expand=True)
        self.report_chart_canvas.bind("<Configure>", lambda _e: self._draw_report_chart())

        # Aperçu texte & export
        card_txt = self._card(wrap, padx=14, pady=12)
        card_txt.pack(fill="both", expand=True)
        hdr_t = tk.Frame(card_txt, bg=BG_CARD)
        hdr_t.pack(fill="x", pady=(0, 6))
        self._card_header(hdr_t, "📄", "Rapport prêt à copier / exporter").pack(side="left")

        cmb_fmt = ttk.Combobox(
            hdr_t,
            textvariable=self.var_report_format,
            values=["Discord / Mumble", "Markdown", "CSV détaillé", "CSV résumé"],
            state="readonly", width=18, font=("Segoe UI", 9),
        )
        cmb_fmt.pack(side="right", padx=(8, 0))
        cmb_fmt.bind("<<ComboboxSelected>>", lambda _e: self._refresh_report_tab())

        tk.Button(
            hdr_t, text="📋 Copier", bg=ACCENT_CYAN, fg=BTN_FG_DARK, relief="flat",
            padx=10, pady=3, font=("Segoe UI", 9, "bold"), command=self._copy_report_text,
        ).pack(side="right", padx=(6, 0))
        tk.Button(
            hdr_t, text="💾 Exporter", bg=BG_SUB, fg=ACCENT_GREEN, relief="flat",
            padx=10, pady=3, font=("Segoe UI", 9, "bold"), command=self._export_report_file,
        ).pack(side="right")

        self.txt_report_preview = tk.Text(
            card_txt, height=13, bg=BG_SCAN, fg=TEXT_MAIN, relief="flat", font=("Consolas", 9),
        )
        self.txt_report_preview.pack(fill="both", expand=True)

    def _on_ledger_period_changed(self, _event=None):
        preset = self.var_ledger_period.get()
        today = datetime.datetime.now(datetime.timezone.utc).date()
        if preset == "7 jours":
            self.var_ledger_date_from.set((today - datetime.timedelta(days=6)).isoformat())
            self.var_ledger_date_to.set(today.isoformat())
        elif preset == "30 jours":
            self.var_ledger_date_from.set((today - datetime.timedelta(days=29)).isoformat())
            self.var_ledger_date_to.set(today.isoformat())
        elif preset == "Mois en cours":
            self.var_ledger_date_from.set(today.replace(day=1).isoformat())
            self.var_ledger_date_to.set(today.isoformat())
        elif preset == "Tout":
            self.var_ledger_date_from.set("")
            self.var_ledger_date_to.set("")
        self._refresh_report_tab()

    def _sync_ledger_scope_options(self):
        if not hasattr(self, "cmb_ledger_scope"):
            return
        vals = ["Tous les personnages (consolidé)"]
        for sid, info in self.esi_mgr.characters.items():
            name = info.get("character_name") or sid
            vals.append(f"{name} ({sid})")
        self.cmb_ledger_scope["values"] = vals
        if self.var_ledger_scope.get() not in vals:
            self.var_ledger_scope.set(vals[0])

    def build_mining_ledger_report(self, char_ids=None, date_from=None, date_to=None, ore_filter=None):
        target_ids = list(char_ids) if char_ids is not None else list(self.esi_mgr.characters.keys())
        all_tids = set()
        for sid in target_ids:
            for r in (self.esi_mgr.ledger.get(str(sid)) or []):
                if isinstance(r, dict) and r.get("type_id"):
                    all_tids.add(int(r["type_id"]))
        names_map = self.esi_mgr.resolve_type_names(all_tids, local_lookup=self.types_lookup)

        d_from = (date_from or "").strip()
        d_to = (date_to or "").strip()
        ore_flt = (ore_filter or "").strip()

        raw_rows = []
        available_ores = set()
        by_ore = {}
        by_char = {}
        by_day = {}
        total_qty = 0.0
        total_vol = 0.0

        for sid in target_ids:
            ssid = str(sid)
            char_name = (self.esi_mgr.characters.get(ssid) or {}).get("character_name") or ssid
            for r in (self.esi_mgr.ledger.get(ssid) or []):
                if not isinstance(r, dict):
                    continue
                r_date = str(r.get("date") or "")[:10]
                tid = int(r.get("type_id") or 0)
                qty = float(r.get("quantity") or 0.0)
                ore_name = names_map.get(str(tid)) or f"Type #{tid}"
                available_ores.add(ore_name)

                if d_from and r_date < d_from:
                    continue
                if d_to and r_date > d_to:
                    continue
                if ore_flt and ore_flt != "Tous" and ore_name != ore_flt:
                    continue

                key_n = normalize_ore_name(ore_name)
                vol_unit = float(ORE_VOLUMES.get(key_n) or (self.types_lookup.get(key_n) or {}).get("volume_m3") or 0.0)
                vol_row = qty * vol_unit

                total_qty += qty
                total_vol += vol_row
                by_ore[ore_name] = {
                    "qty": by_ore.get(ore_name, {}).get("qty", 0.0) + qty,
                    "volume_m3": by_ore.get(ore_name, {}).get("volume_m3", 0.0) + vol_row,
                }
                by_char[char_name] = {
                    "qty": by_char.get(char_name, {}).get("qty", 0.0) + qty,
                    "volume_m3": by_char.get(char_name, {}).get("volume_m3", 0.0) + vol_row,
                }
                by_day[r_date] = by_day.get(r_date, 0.0) + qty
                raw_rows.append({
                    "date": r_date,
                    "character_id": ssid,
                    "character": char_name,
                    "type_id": tid,
                    "ore": ore_name,
                    "quantity": qty,
                    "volume_m3": vol_row,
                })

        return {
            "scope_count": len(target_ids),
            "date_from": d_from,
            "date_to": d_to,
            "ore_filter": ore_flt or "Tous",
            "available_ores": sorted(available_ores, key=str.lower),
            "total_qty": total_qty,
            "total_vol": total_vol,
            "entries_count": len(raw_rows),
            "by_ore": dict(sorted(by_ore.items(), key=lambda x: x[1]["qty"], reverse=True)),
            "by_character": dict(sorted(by_char.items(), key=lambda x: x[1]["qty"], reverse=True)),
            "by_day": dict(sorted(by_day.items(), key=lambda x: x[0])),
            "rows": raw_rows,
        }

    def _build_report_text(self):
        fmt = self.var_report_format.get() or "Discord / Mumble"
        rep = self._last_ledger_report or self.build_mining_ledger_report()
        scope_lbl = self.var_ledger_scope.get() or "Tous les personnages (consolidé)"
        p_from = rep.get("date_from") or "début"
        p_to = rep.get("date_to") or "fin"
        ore_flt = rep.get("ore_filter") or "Tous"

        if fmt == "CSV détaillé":
            lines = ["Date,Personnage,Character_ID,Type_ID,Minerai,Quantite,Volume_m3"]
            for r in rep.get("rows", []):
                lines.append(
                    f'{r["date"]},"{r["character"]}",{r["character_id"]},{r["type_id"]},"{r["ore"]}",{r["quantity"]:.2f},{r["volume_m3"]:.2f}'
                )
            return "\n".join(lines)

        if fmt == "CSV résumé":
            lines = ["Minerai,Quantite_Totale,Volume_m3,Part_Pct"]
            tot_q = max(rep.get("total_qty", 0.0), 1e-9)
            for ore, st in rep.get("by_ore", {}).items():
                pct = (st["qty"] / tot_q) * 100.0
                lines.append(f'"{ore}",{st["qty"]:.2f},{st["volume_m3"]:.2f},{pct:.2f}')
            return "\n".join(lines)

        prefix = "### " if fmt == "Markdown" else ""
        lines = [
            f"{prefix}EST — Rapports de minage ({scope_lbl})",
            f"Période : {p_from} -> {p_to} | Filtre minerai : {ore_flt}",
            f"Total miné : {fmt_int(rep.get('total_qty', 0.0))} unités | Volume : {fmt_int(rep.get('total_vol', 0.0))} m³ | Entrées : {rep.get('entries_count', 0)}",
            "",
            "Par minerai :",
        ]
        tot_q = max(rep.get("total_qty", 0.0), 1e-9)
        for ore, st in rep.get("by_ore", {}).items():
            pct = (st["qty"] / tot_q) * 100.0
            lines.append(f"- {ore} : {fmt_int(st['qty'])} ({fmt_int(st['volume_m3'])} m³ | {pct:.1f}%)")
        if rep.get("by_character"):
            lines.append("")
            lines.append("Par personnage :")
            for cname, st in rep.get("by_character", {}).items():
                lines.append(f"- {cname} : {fmt_int(st['qty'])} ({fmt_int(st['volume_m3'])} m³)")
        return "\n".join(lines)

    def _refresh_report_tab(self):
        if not hasattr(self, "report_tree"):
            return
        self._sync_ledger_scope_options()
        scope_val = self.var_ledger_scope.get()
        char_ids = None
        if scope_val and not scope_val.startswith("Tous les personnages"):
            m = re.search(r"\((\d+)\)$", scope_val)
            if m:
                char_ids = [m.group(1)]

        rep = self.build_mining_ledger_report(
            char_ids=char_ids,
            date_from=self.var_ledger_date_from.get(),
            date_to=self.var_ledger_date_to.get(),
            ore_filter=self.var_ledger_ore.get(),
        )
        self._last_ledger_report = rep

        if hasattr(self, "cmb_ledger_ore"):
            ore_vals = ["Tous"] + rep.get("available_ores", [])
            self.cmb_ledger_ore["values"] = ore_vals
            if self.var_ledger_ore.get() not in ore_vals:
                self.var_ledger_ore.set("Tous")

        for row in self.report_tree.get_children():
            self.report_tree.delete(row)

        tot_q = float(rep.get("total_qty", 0.0))
        for ore, st in rep.get("by_ore", {}).items():
            pct = (st["qty"] / tot_q * 100.0) if tot_q > 0 else 0.0
            self.report_tree.insert(
                "", "end",
                values=(ore, fmt_int(st["qty"]), fmt_int(st["volume_m3"]), f"{pct:.1f}%"),
            )

        if hasattr(self, "lbl_ledger_kpi_qty"):
            self.lbl_ledger_kpi_qty.config(text=f"Qté minée : {fmt_int(tot_q)}")
            self.lbl_ledger_kpi_vol.config(text=f"Volume : {fmt_int(rep.get('total_vol', 0.0))} m³")
            self.lbl_ledger_kpi_chars.config(text=f"Pilotes : {len(rep.get('by_character', {}))}")
            self.lbl_ledger_kpi_rows.config(text=f"Entrées : {rep.get('entries_count', 0)}")
        if hasattr(self, "lbl_report_total"):
            self.lbl_report_total.config(text=f"Qté : {fmt_int(tot_q)}", fg=ACCENT_CYAN)

        if hasattr(self, "txt_report_preview"):
            self.txt_report_preview.delete("1.0", "end")
            self.txt_report_preview.insert("1.0", self._build_report_text())

        self._draw_report_chart()

    def _draw_report_chart(self):
        canvas = getattr(self, "report_chart_canvas", None)
        if not (canvas and canvas.winfo_exists()):
            return
        canvas.configure(bg=BG_SCAN, highlightbackground=BORDER)
        canvas.delete("all")

        w = max(260, canvas.winfo_width())
        h = max(180, canvas.winfo_height())
        view = self.var_chart_view.get() or "Quantité par minerai (Ledger)"
        rep = self._last_ledger_report or self.build_mining_ledger_report()

        pad_l, pad_r, pad_t, pad_b = 125, 82, 16, 28
        plot_w = max(60, w - pad_l - pad_r)
        plot_h = max(60, h - pad_t - pad_b)

        for step in range(5):
            gx = pad_l + (plot_w * step / 4.0)
            canvas.create_line(gx, pad_t, gx, h - pad_b, fill=BG_SUB, width=1)

        if view == "Chronologie journalière (Ledger)":
            by_day = rep.get("by_day", {})
            if not by_day:
                canvas.create_text(w / 2, h / 2, text="Aucune donnée de ledger sur cette période.", fill=TEXT_MUTED, font=("Segoe UI", 9))
                return
            days = list(by_day.keys())
            vals = [float(by_day[d]) for d in days]
            max_v = max(vals) or 1.0
            pts = []
            for idx, v in enumerate(vals):
                x = pad_l + (plot_w * idx / max(1, len(vals) - 1))
                y = pad_t + plot_h * (1.0 - v / max_v)
                pts.extend([x, y])
            if len(pts) >= 4:
                canvas.create_line(*pts, fill=ACCENT_CYAN, width=2)
            for idx, v in enumerate(vals):
                x = pad_l + (plot_w * idx / max(1, len(vals) - 1))
                y = pad_t + plot_h * (1.0 - v / max_v)
                canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill=ACCENT_GREEN, outline="")
            canvas.create_text(pad_l - 8, pad_t + 6, text=fmt_int(max_v), fill=TEXT_MUTED, font=("Consolas", 8), anchor="e")
            canvas.create_text(pad_l - 8, h - pad_b, text="0", fill=TEXT_MUTED, font=("Consolas", 8), anchor="e")
            canvas.create_text(pad_l, h - 10, text=days[0], fill=TEXT_MUTED, font=("Consolas", 8), anchor="w")
            canvas.create_text(pad_l + plot_w, h - 10, text=days[-1], fill=TEXT_MUTED, font=("Consolas", 8), anchor="e")
            return

        if view == "Progression de session (m³)":
            sess = self.session_data if self.session_recording else (self.saved_sessions[-1] if self.saved_sessions else None)
            scans = (sess or {}).get("scans", [])
            if not scans:
                canvas.create_text(w / 2, h / 2, text="Aucune donnée de session enregistrée.", fill=TEXT_MUTED, font=("Segoe UI", 9))
                return
            vols = [float(s.get("vol", 0.0)) for s in scans]
            max_v = max(vols) or 1.0
            pts = []
            for idx, v in enumerate(vols):
                x = pad_l + (plot_w * idx / max(1, len(vols) - 1))
                y = pad_t + plot_h * (1.0 - v / max_v)
                pts.extend([x, y])
            if len(pts) >= 4:
                canvas.create_line(*pts, fill=ACCENT_CYAN, width=2)
            canvas.create_text(pad_l - 8, pad_t + 6, text=self._fmt_compact_m3(max_v), fill=TEXT_MUTED, font=("Consolas", 8), anchor="e")
            canvas.create_text(pad_l - 8, h - pad_b, text="0 m³", fill=TEXT_MUTED, font=("Consolas", 8), anchor="e")
            return

        bars = []
        is_m3 = False
        if view == "Quantité par personnage (Ledger)":
            for cname, st in rep.get("by_character", {}).items():
                bars.append((cname, float(st["qty"])))
        elif view == "Volume par astéroïde (m³)":
            is_m3 = True
            for i in self.items:
                bars.append((i["name"], float(i["vol"])))
            bars.sort(key=lambda x: x[1], reverse=True)
        else:
            for ore, st in rep.get("by_ore", {}).items():
                bars.append((ore, float(st["qty"])))

        bars = bars[:8]
        if not bars or max(v for _, v in bars) <= 0:
            canvas.create_text(w / 2, h / 2, text="Aucune donnée à afficher pour cette vue.", fill=TEXT_MUTED, font=("Segoe UI", 9))
            return

        max_v = max(v for _, v in bars)
        row_h = plot_h / max(1, len(bars))
        bar_h = max(8, min(18, row_h * 0.62))
        for idx, (lbl, val) in enumerate(bars):
            y_mid = pad_t + row_h * (idx + 0.5)
            bar_w = (val / max_v) * plot_w
            short_lbl = lbl if len(lbl) <= 17 else lbl[:16] + "…"
            canvas.create_text(pad_l - 8, y_mid, text=short_lbl, fill=TEXT_MAIN, font=("Segoe UI", 8), anchor="e")
            fill_col = ACCENT_CYAN if idx % 2 == 0 else ACCENT_GREEN
            canvas.create_rectangle(pad_l, y_mid - bar_h / 2, pad_l + bar_w, y_mid + bar_h / 2, fill=fill_col, outline="")
            val_txt = self._fmt_compact_m3(val) if is_m3 else fmt_int(val)
            canvas.create_text(pad_l + bar_w + 6, y_mid, text=val_txt, fill=TEXT_MAIN, font=("Consolas", 8, "bold"), anchor="w")

    def _copy_report_text(self):
        txt = self._build_report_text()
        self.clipboard_clear()
        self.clipboard_append(txt)
        self.var_auto_paste_status.set("Rapport copié")

    def _export_report_file(self):
        fmt = self.var_report_format.get() or "Discord / Mumble"
        ext = "csv" if fmt.startswith("CSV") else ("md" if fmt == "Markdown" else "txt")
        fname = f"est_rapport_minage_{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d_%H%M%S')}.{ext}"
        encoding = "utf-8-sig" if ext == "csv" else "utf-8"
        try:
            with open(fname, "w", encoding=encoding) as f:
                f.write(self._build_report_text())
            messagebox.showinfo("Export réussi", f"Rapport enregistré dans {fname}.")
        except Exception as exc:
            messagebox.showerror("Erreur d'export", str(exc))


    def _build_characters_tab(self, parent):
        wrap = tk.Frame(parent, bg=BG_MAIN)
        wrap.pack(fill="both", expand=True, pady=(4, 8))

        card_top = self._card(wrap, padx=14, pady=12)
        card_top.pack(fill="x", pady=(0, 10))
        self._card_header(card_top, "👥", "Personnages EVE Online (ESI / SSO)").pack(
            anchor="w", pady=(0, 8)
        )

        row_cfg = tk.Frame(card_top, bg=BG_CARD)
        row_cfg.pack(fill="x", pady=(0, 8))
        tk.Label(row_cfg, text="Client ID :", fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 9)).pack(
            side="left", padx=(0, 4)
        )
        self.var_esi_client_id = tk.StringVar(value=self.esi_mgr.client_id)
        tk.Entry(
            row_cfg, textvariable=self.var_esi_client_id, bg=BG_SUB, fg=TEXT_MAIN,
            relief="flat", width=36, font=("Consolas", 9),
        ).pack(side="left", padx=(0, 10), ipady=3)

        tk.Label(row_cfg, text="Callback :", fg=TEXT_MUTED, bg=BG_CARD, font=("Segoe UI", 9)).pack(
            side="left", padx=(0, 4)
        )
        self.var_esi_callback = tk.StringVar(value=self.esi_mgr.redirect_uri)
        tk.Entry(
            row_cfg, textvariable=self.var_esi_callback, bg=BG_SUB, fg=TEXT_MAIN,
            relief="flat", width=28, font=("Consolas", 9),
        ).pack(side="left", ipady=3)

        row_btns = tk.Frame(card_top, bg=BG_CARD)
        row_btns.pack(fill="x")

        tk.Button(
            row_btns, text="+ Ajouter un personnage (SSO)", bg=ACCENT_CYAN, fg=BTN_FG_DARK,
            relief="flat", padx=12, pady=5, font=("Segoe UI", 9, "bold"),
            command=self._esi_add_character,
        ).pack(side="left", padx=(0, 6))

        self.btn_esi_sync_all = tk.Button(
            row_btns, text="🔄 Tout synchroniser", bg=BG_SUB, fg=ACCENT_CYAN,
            relief="flat", padx=12, pady=5, font=("Segoe UI", 9, "bold"),
            command=self._esi_sync_all_characters,
        )
        self.btn_esi_sync_all.pack(side="left", padx=(0, 6))

        tk.Button(
            row_btns, text="⭐ Définir actif", bg=BG_SUB, fg=TEXT_MAIN,
            relief="flat", padx=10, pady=5, font=("Segoe UI", 9, "bold"),
            command=self._esi_set_active_selected,
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            row_btns, text="🗑 Supprimer", bg=BG_SUB, fg=ACCENT_RED,
            relief="flat", padx=10, pady=5, font=("Segoe UI", 9, "bold"),
            command=self._esi_remove_selected,
        ).pack(side="left")

        self.lbl_esi_status = tk.Label(
            row_btns, text="Prêt", fg=TEXT_MUTED, bg=BG_CARD, font=("Consolas", 9),
        )
        self.lbl_esi_status.pack(side="right")

        card_tbl = self._card(wrap, padx=14, pady=12)
        card_tbl.pack(fill="x", pady=(0, 10))
        cols = ("char_id", "sep1", "name", "sep2", "active", "sep3", "token", "sep4", "last_sync")
        self.char_tree = ttk.Treeview(card_tbl, columns=cols, show="headings", height=6)
        for col, title, w, anc, stretch in (
            ("char_id", "ID", 120, "w", False),
            ("sep1", "│", 14, "center", False),
            ("name", "Personnage", 260, "w", True),
            ("sep2", "│", 14, "center", False),
            ("active", "Actif", 80, "center", False),
            ("sep3", "│", 14, "center", False),
            ("token", "Statut SSO", 180, "center", False),
            ("sep4", "│", 14, "center", False),
            ("last_sync", "Dernière synchro", 210, "center", False),
        ):
            self.char_tree.heading(col, text=title)
            self.char_tree.column(col, width=w, minwidth=w, anchor=anc, stretch=stretch)
        self.char_tree.pack(fill="x")
        self.char_tree.bind("<<TreeviewSelect>>", self._on_char_tree_select)

        card_det = self._card(wrap, padx=14, pady=12)
        card_det.pack(fill="both", expand=True)
        self._card_header(card_det, "🔬", "Information du charactère").pack(anchor="w", pady=(0, 6))
        det_body = tk.Frame(card_det, bg=BG_CARD)
        det_body.pack(fill="both", expand=True)

        portrait_box = tk.Frame(det_body, bg=BG_SUB, highlightbackground=BORDER, highlightthickness=1, padx=8, pady=8)
        portrait_box.pack(side="left", anchor="n", padx=(0, 12))
        self.lbl_char_portrait = tk.Label(
            portrait_box, text="Portrait", fg=TEXT_MUTED, bg=BG_SCAN, width=16, height=8, font=("Segoe UI", 9)
        )
        self.lbl_char_portrait.pack()
        self.lbl_char_portrait_name = tk.Label(
            portrait_box, text="—", fg=TEXT_MAIN, bg=BG_SUB, font=("Segoe UI", 9, "bold"), wraplength=136, justify="center"
        )
        self.lbl_char_portrait_name.pack(pady=(6, 0))

        detail_stack = tk.Frame(det_body, bg=BG_CARD)
        detail_stack.pack(side="left", fill="both", expand=True)

        self.txt_char_detail = tk.Text(
            detail_stack, height=12, bg=BG_SCAN, fg=TEXT_MAIN, relief="flat", font=("Consolas", 9),
        )
        self.txt_char_detail.pack(fill="both", expand=True)

        self.lbl_wip_watermark = tk.Label(
            detail_stack,
            text="Work in progress - coming soon",
            fg=ACCENT_AMBER,
            bg=BG_SCAN,
            font=("Segoe UI", 16, "bold"),
            bd=0,
            highlightthickness=0,
            padx=16,
            pady=8,
        )
        self.lbl_wip_watermark.place(relx=0.5, rely=0.5, anchor="center")
        self._char_portraits = {}
        self._char_portrait_loading = set()
        self._refresh_characters_tab()

    def _on_char_tree_select(self, _event=None):
        sel = self.char_tree.selection()
        if sel:
            self._selected_esi_char_id = str(sel[0])
            self._render_character_detail()

    def _get_selected_esi_char_id(self):
        sel = self.char_tree.selection() if hasattr(self, "char_tree") else ()
        if sel:
            return str(sel[0])
        if self._selected_esi_char_id in self.esi_mgr.characters:
            return self._selected_esi_char_id
        if self.esi_mgr.active_char_id in self.esi_mgr.characters:
            return self.esi_mgr.active_char_id
        return next(iter(self.esi_mgr.characters.keys()), None)

    def _esi_add_character(self):
        self.esi_mgr.client_id = self.var_esi_client_id.get().strip() or ESI_DEFAULT_CLIENT_ID
        self.esi_mgr.redirect_uri = self.var_esi_callback.get().strip() or ESI_DEFAULT_CALLBACK
        self.esi_mgr.save_characters()
        self.lbl_esi_status.config(text="Connexion SSO en cours dans le navigateur...", fg=ACCENT_AMBER)

        def on_ok(char_id, char_name):
            def ui():
                self._selected_esi_char_id = str(char_id)
                self.lbl_esi_status.config(text=f"Ajouté : {char_name} ({char_id})", fg=ACCENT_GREEN)
                self._refresh_characters_tab()
            self.after(0, ui)

        def on_err(err):
            def ui():
                self.lbl_esi_status.config(text=f"Erreur SSO : {err}", fg=ACCENT_RED)
                messagebox.showerror("Erreur EVE SSO", err)
            self.after(0, ui)

        self.esi_mgr.add_character_pkce(on_ok, on_err)

    def _esi_set_active_selected(self):
        cid = self._get_selected_esi_char_id()
        if not cid:
            return
        self.esi_mgr.set_active_character(cid)
        self._refresh_characters_tab()

    def _esi_remove_selected(self):
        cid = self._get_selected_esi_char_id()
        if not cid:
            return
        name = (self.esi_mgr.characters.get(cid) or {}).get("character_name", cid)
        if messagebox.askyesno("Supprimer", f"Retirer {name} de la liste ESI ?"):
            self.esi_mgr.remove_character(cid)
            self._selected_esi_char_id = self.esi_mgr.active_char_id
            self._refresh_characters_tab()

    def _esi_test_fetch_selected(self):
        cid = self._get_selected_esi_char_id()
        if not cid:
            messagebox.showwarning("Personnage", "Sélectionne ou ajoute d’abord un personnage.")
            return
        if self._esi_test_in_progress:
            return
        self._esi_test_in_progress = True
        if getattr(self, "btn_esi_test_fetch", None):
            self.btn_esi_test_fetch.config(state="disabled", text="⏳ Fetch ESI...")
        if getattr(self, "btn_esi_sync_all", None):
            self.btn_esi_sync_all.config(state="disabled")
        self.lbl_esi_status.config(text="Récupération Skills / Assets / Mining...", fg=ACCENT_AMBER)

        def worker():
            try:
                snap = self.esi_mgr.fetch_character_snapshot(cid)
                self.after(0, lambda: (
                    self.lbl_esi_status.config(text=f"Fetch OK ({snap['fetched_utc']})", fg=ACCENT_GREEN),
                    self._refresh_characters_tab(),
                ))
            except Exception as exc:
                entry = self.esi_mgr.characters.get(cid)
                if entry is not None:
                    entry["last_error"] = str(exc)
                    self.esi_mgr.save_characters()
                self.after(0, lambda e=str(exc): (
                    self.lbl_esi_status.config(text=f"Fetch échoué : {e}", fg=ACCENT_RED),
                    self._refresh_characters_tab(),
                ))
            finally:
                self.after(0, lambda: (
                    setattr(self, "_esi_test_in_progress", False),
                    self.btn_esi_test_fetch.config(state="normal", text="🧪 Tester fetch (Skills / Assets / Mining)") if getattr(self, "btn_esi_test_fetch", None) else None,
                    self.btn_esi_sync_all.config(state="normal") if getattr(self, "btn_esi_sync_all", None) else None,
                ))

        threading.Thread(target=worker, daemon=True).start()

    def _sync_single_character_snapshot(self, cid, force_portrait=False):
        sid = str(cid)
        entry = self.esi_mgr.characters.get(sid)
        try:
            snap = self.esi_mgr.fetch_character_snapshot(sid)
            if force_portrait and hasattr(self, "_char_portrait_errors"):
                self._char_portrait_errors.pop(sid, None)
            return True, snap, ""
        except Exception as exc:
            err_msg = str(exc)
            if entry is not None:
                entry["last_error"] = err_msg
                self.esi_mgr.save_characters()
            return False, None, err_msg

    def _esi_sync_all_characters(self, target_ids=None):
        cids = list(target_ids) if target_ids is not None else list(self.esi_mgr.characters.keys())
        if not cids:
            messagebox.showwarning("Personnages", "Aucun personnage enregistré à synchroniser.")
            return
        if self._esi_test_in_progress:
            return

        self._esi_test_in_progress = True
        if getattr(self, "btn_esi_sync_all", None):
            self.btn_esi_sync_all.config(state="disabled", text="⏳ Synchro...")
        self.lbl_esi_status.config(text=f"Synchronisation de 0/{len(cids)}...", fg=ACCENT_AMBER)

        def worker():
            ok_count = 0
            err_count = 0
            last_err = ""

            for idx, cid in enumerate(cids, start=1):
                sid = str(cid)
                name = (self.esi_mgr.characters.get(sid) or {}).get("character_name", sid)
                self.after(0, lambda i=idx, n=name: self.lbl_esi_status.config(
                    text=f"Synchro {i}/{len(cids)} : {n}...", fg=ACCENT_AMBER
                ))

                ok, _snap, err_msg = self._sync_single_character_snapshot(sid, force_portrait=True)
                if ok:
                    ok_count += 1
                else:
                    err_count += 1
                    last_err = err_msg

                self.after(0, lambda s=sid: (
                    setattr(self, "_selected_esi_char_id", self._selected_esi_char_id or s),
                    self._refresh_characters_tab(),
                    self._render_character_detail(),
                ))

            def finish():
                self._esi_test_in_progress = False
                if getattr(self, "btn_esi_sync_all", None):
                    self.btn_esi_sync_all.config(state="normal", text="🔄 Tout synchroniser")

                if err_count == 0:
                    status_txt = f"Synchro terminée : {ok_count} OK"
                    color = ACCENT_GREEN
                elif ok_count > 0:
                    status_txt = f"Synchro terminée : {ok_count} OK, {err_count} erreur(s)"
                    color = ACCENT_AMBER
                else:
                    status_txt = f"Synchro échouée : {last_err or 'erreur ESI'}"
                    color = ACCENT_RED

                self.lbl_esi_status.config(text=status_txt, fg=color)
                self._refresh_characters_tab()
                self._render_character_detail()

            self.after(0, finish)

        threading.Thread(target=worker, daemon=True).start()

    def _refresh_characters_tab(self):
        if not hasattr(self, "char_tree"):
            return
        for row in self.char_tree.get_children():
            self.char_tree.delete(row)

        now = time.time()
        for sid, info in self.esi_mgr.characters.items():
            has_rtok = bool(info.get("refresh_token"))
            exp = float(info.get("expires_at") or 0.0)
            warn_txt = str(info.get("last_warning") or "")
            if info.get("last_error"):
                tok_status = "Erreur"
            elif info.get("access_token") and now < exp:
                if warn_txt:
                    if "/assets/" in warn_txt and "/mining/" not in warn_txt:
                        tok_status = "Valide"
                    elif "/mining/" in warn_txt and "/assets/" not in warn_txt:
                        tok_status = "Valide (404 mining)"
                    else:
                        tok_status = "Partiel (404)"
                else:
                    tok_status = "Valide"
            elif has_rtok:
                tok_status = "Refresh prêt"
            else:
                tok_status = "À reconnecter"

            cache = self.esi_mgr.cache.get(sid) or {}
            self.char_tree.insert(
                "",
                "end",
                iid=sid,
                values=(
                    sid,
                    "│",
                    info.get("character_name", sid),
                    "│",
                    "★" if sid == self.esi_mgr.active_char_id else "",
                    "│",
                    tok_status,
                    "│",
                    info.get("last_sync", "—"),
                ),
            )

        if self._selected_esi_char_id in self.esi_mgr.characters:
            self.char_tree.selection_set(self._selected_esi_char_id)
        self._render_character_detail()

    def _load_portrait_photo(self, raw_path):
        try:
            from PIL import Image, ImageTk
            img = Image.open(raw_path).convert("RGBA")
            img.thumbnail((128, 128))
            return ImageTk.PhotoImage(img)
        except Exception:
            pass
        try:
            photo = tk.PhotoImage(file=raw_path)
            if photo.width() > 136:
                factor = max(1, round(photo.width() / 128))
                photo = photo.subsample(factor, factor)
            return photo
        except Exception:
            return None

    def _get_character_portrait(self, char_id):
        sid = str(char_id)
        if not hasattr(self, "_char_portraits"):
            self._char_portraits = {}
            self._char_portrait_loading = set()
            self._char_portrait_errors = {}
        if sid in self._char_portraits:
            return self._char_portraits[sid]

        cache_dir = os.path.join(ICON_CACHE_DIR, "portraits")
        os.makedirs(cache_dir, exist_ok=True)
        for ext in (".jpg", ".png"):
            cache_path = os.path.join(cache_dir, f"{sid}{ext}")
            if os.path.exists(cache_path):
                photo = self._load_portrait_photo(cache_path)
                if photo is not None:
                    self._char_portraits[sid] = photo
                    return photo

        if sid not in self._char_portrait_loading and sid not in self._char_portrait_errors:
            self._char_portrait_loading.add(sid)
            url = f"https://images.evetech.net/characters/{sid}/portrait?size=128"
            save_path = os.path.join(cache_dir, f"{sid}.jpg")

            def worker():
                try:
                    req = urllib.request.Request(
                        url, headers={"User-Agent": "EST-Mining-Calc/v12_5"}
                    )
                    with urllib.request.urlopen(req, timeout=12) as resp:
                        data = resp.read()
                    if not data:
                        raise RuntimeError("Réponse vide")
                    with open(save_path, "wb") as f:
                        f.write(data)
                    self.after(0, lambda: self._on_portrait_downloaded(sid, save_path))
                except Exception as exc:
                    err_msg = str(exc)
                    self.after(0, lambda: self._on_portrait_error(sid, err_msg))
                finally:
                    self.after(0, lambda: self._char_portrait_loading.discard(sid))

            threading.Thread(target=worker, daemon=True).start()
        return None

    def _on_portrait_error(self, sid, err_msg):
        if not hasattr(self, "_char_portrait_errors"):
            self._char_portrait_errors = {}
        self._char_portrait_errors[sid] = err_msg or "Indisponible"
        if self._get_selected_esi_char_id() == sid and hasattr(self, "lbl_char_portrait"):
            self.lbl_char_portrait.config(image="", text="Indisponible", width=16, height=8)

    def _on_portrait_downloaded(self, sid, cache_path):
        photo = self._load_portrait_photo(cache_path)
        if photo is not None:
            self._char_portraits[sid] = photo
            if self._get_selected_esi_char_id() == sid:
                self._render_character_detail()
        else:
            self._on_portrait_error(sid, "Format JPEG (Pillow requis)")
            if self._get_selected_esi_char_id() == sid and hasattr(self, "lbl_char_portrait"):
                self.lbl_char_portrait.config(image="", text="JPEG : pip install\npillow", width=16, height=8)

    def _render_character_detail(self):
        if not hasattr(self, "txt_char_detail"):
            return
        cid = self._get_selected_esi_char_id()
        self.txt_char_detail.delete("1.0", "end")
        if not cid or cid not in self.esi_mgr.characters:
            if hasattr(self, "lbl_char_portrait"):
                self.lbl_char_portrait.config(image="", text="Portrait", width=16, height=8)
                self.lbl_char_portrait_name.config(text="—")
            self.txt_char_detail.insert("1.0", "Aucun personnage sélectionné.")
            return
        info = self.esi_mgr.characters[cid]
        cache = self.esi_mgr.cache.get(cid) or {}
        char_name = info.get("character_name", cid)
        if hasattr(self, "lbl_char_portrait"):
            photo = self._get_character_portrait(cid)
            if photo is not None:
                self.lbl_char_portrait.config(image=photo, text="", width=0, height=0)
            elif getattr(self, "_char_portrait_errors", {}).get(cid):
                err_txt = self._char_portrait_errors[cid]
                short_txt = "JPEG : pip install\npillow" if "Pillow" in err_txt else "Indisponible"
                self.lbl_char_portrait.config(image="", text=short_txt, width=16, height=8)
            else:
                self.lbl_char_portrait.config(image="", text="Chargement...", width=16, height=8)
            self.lbl_char_portrait_name.config(text=char_name)
        lines = [
            f"Personnage : {char_name} (ID {cid})",
            f"Scopes : {info.get('scopes', '—')}",
            f"Dernière synchro : {info.get('last_sync', '—')}",
            f"Dernière erreur : {info.get('last_error') or 'Aucune'}",
            f"Avertissement : {info.get('last_warning') or 'Aucun'}",
            f"Skills : {cache.get('skills_count', 0)} (Total SP : {fmt_int(cache.get('total_sp', 0))})",
            f"Assets : {cache.get('assets_count', 0)} entrées",
            f"Mining ledger : {cache.get('mining_entries', 0)} lignes | Qté cumulée : {fmt_int(cache.get('mining_total_qty', 0))}",
            "",
            "Échantillon mining (jusqu'à 10 lignes) :",
        ]
        for r in (cache.get("mining_sample") or [])[:10]:
            lines.append(f"  - {r.get('date')} | type_id={r.get('type_id')} | qty={r.get('quantity')}")
        self.txt_char_detail.insert("1.0", "\n".join(lines))


if __name__ == "__main__":
    app = EstMiningApp()
    app.mainloop()
