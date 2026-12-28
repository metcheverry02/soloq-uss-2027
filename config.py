from __future__ import annotations

# Listas iniciales para pruebas (editar aquí para agregar más)
SEDES = [
    "Paicaví",
    "Bellavista",
]

CARRERAS = [
    "Ingeniería Civil",
    "Ingeniería Civil Industrial",
]

# Configuración institucional y de torneo
USS_DOMAIN = "correo.uss.cl"
PLATFORM = "la2"       # LAS
REGIONAL = "americas"  # Cluster de account-v1

CODE_TTL_MINUTES = 10
RESEND_COOLDOWN_SECONDS = 60
MAX_CODE_ATTEMPTS = 5

# Enlaces de comunidad (reemplazar cuando los tengas listos)
DISCORD_URL = "https://discord.gg/REEMPLAZAR"
BASES_URL = ""  # Opcional: enlace a Notion/PDF/Drive con las bases

# Escalas de ranking Solo/Dúo
APEX_TIERS = {"MASTER", "GRANDMASTER", "CHALLENGER"}

TIER_ORDER = {
    "UNRANKED": 0,
    "IRON": 1,
    "BRONZE": 2,
    "SILVER": 3,
    "GOLD": 4,
    "PLATINUM": 5,
    "EMERALD": 6,
    "DIAMOND": 7,
    "MASTER": 8,
    "GRANDMASTER": 9,
    "CHALLENGER": 10,
}
DIV_ORDER = {"IV": 0, "III": 1, "II": 2, "I": 3}

TIER_BASE = {
    "IRON": 0,
    "BRONZE": 400,
    "SILVER": 800,
    "GOLD": 1200,
    "PLATINUM": 1600,
    "EMERALD": 2000,
    "DIAMOND": 2400,
    "MASTER": 2800,
    "GRANDMASTER": 2800,
    "CHALLENGER": 2800,
}
DIV_OFFSET = {"IV": 0, "III": 100, "II": 200, "I": 300}


def calc_lp_score(tier: str, division: str | None, lp: int) -> int:
    if tier == "UNRANKED" or tier not in TIER_BASE:
        return -1
    if tier in APEX_TIERS:
        return TIER_BASE[tier] + lp
    return TIER_BASE[tier] + DIV_OFFSET.get(division or "IV", 0) + lp
