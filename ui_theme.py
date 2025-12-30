import json
import os


CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sim_config.json")


DEFAULT_CONFIG = {
    "phantom": {
        "balance": 1_000_000_000,
        "default_amount": 1000,
    },
    "hacker": {
        "start_balance": 0.0,
        "matrix_speed_multiplier": 1.0,
    },
    "themes": {
        "NEON": {
            "bg_primary": "#02040a",
            "bg_panel": "#050814",
            "bg_log": "#02040a",
            "fg_primary": "#00ff99",
            "fg_secondary": "#00e5ff",
            "accent": "#ff4d94",
            "font_main": ("Consolas", 10),
        },
        "CYBERPUNK": {
            "bg_primary": "#050014",
            "bg_panel": "#0a001f",
            "bg_log": "#050014",
            "fg_primary": "#fffb00",
            "fg_secondary": "#ff00ff",
            "accent": "#00f5ff",
            "font_main": ("Consolas", 10),
        },
        "TERMINAL": {
            "bg_primary": "#010101",
            "bg_panel": "#050505",
            "bg_log": "#000000",
            "fg_primary": "#00ff00",
            "fg_secondary": "#00ccff",
            "accent": "#ffffff",
            "font_main": ("Consolas", 10),
        },
    },
}


def load_config() -> dict:
    if not os.path.isfile(CONFIG_PATH):
        return DEFAULT_CONFIG.copy()

    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return DEFAULT_CONFIG.copy()

    # Shallow merge with defaults
    merged = DEFAULT_CONFIG.copy()
    for key, value in data.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key].update(value)
        else:
            merged[key] = value
    return merged


def get_theme(config: dict, name: str) -> dict:
    themes = config.get("themes", {})
    return themes.get(name, list(themes.values())[0])
