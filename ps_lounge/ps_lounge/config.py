import json

DB_PATH = "playstation_lounge.db"
CONFIG_PATH = "config.json"

THEME = {
    "bg": "#0B0E14",
    "sidebar": "#B311131F",  # شبه شفاف
    "card": "#B3151828",     # شبه شفاف
    "border": "#232840",
    "primary": "#4361EE",
    "success": "#2ECC71",
    "danger": "#E63946",
    "warning": "#F39C12",
    "text_main": "#FFFFFF",
    "text_muted": "#8D99AE",
    "panel": "#B31A1D2D",    # شبه شفاف للتناسق
}


def load_config():
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"bg_path": "", "bg_opacity": 0.15}


def save_config(cfg):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=4)
