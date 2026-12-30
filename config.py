from __future__ import annotations

# Fuente única de verdad: sedes oficiales + Campus Virtual y sus carreras
CARRERAS_POR_SEDE: dict[str, list[str]] = {
    "Santiago": [
        "Administración en Ecoturismo",
        "Administración Pública",
        "Animación Digital",
        "Arquitectura",
        "Bachillerato en Ciencias de la Salud",
        "Bioquímica",
        "Derecho",
        "Enfermería",
        "Fonoaudiología",
        "Geología",
        "Ingeniería Civil",
        "Ingeniería Civil Eléctrica",
        "Ingeniería Civil en Minas",
        "Ingeniería Civil Industrial",
        "Ingeniería Civil Informática",
        "Ingeniería Civil Mecánica",
        "Ingeniería Comercial",
        "Kinesiología",
        "Licenciatura en Arte y Conservación del Patrimonio",
        "Licenciatura en Ciencias de la Actividad Física",
        "Medicina",
        "Medicina Veterinaria",
        "Nutrición y Dietética",
        "Obstetricia",
        "Odontología",
        "Pedagogía en Educación Básica",
        "Pedagogía en Educación Diferencial",
        "Pedagogía en Inglés",
        "Psicología",
        "Química y Farmacia",
        "Tecnología Médica",
        "Terapia Ocupacional",
    ],
    "Concepción": [
        "Administración Pública",
        "Animación Digital",
        "Arquitectura",
        "Bachillerato en Ciencias de la Salud",
        "Derecho",
        "Enfermería",
        "Fonoaudiología",
        "Geología",
        "Ingeniería Civil",
        "Ingeniería Civil Eléctrica",
        "Ingeniería Civil en Minas",
        "Ingeniería Civil Industrial",
        "Ingeniería Civil Informática",
        "Ingeniería Civil Mecánica",
        "Ingeniería Comercial",
        "Kinesiología",
        "Medicina",
        "Medicina Veterinaria",
        "Nutrición y Dietética",
        "Obstetricia",
        "Odontología",
        "Pedagogía en Educación Diferencial",
        "Pedagogía en Inglés",
        "Psicología",
        "Química y Farmacia",
        "Tecnología Médica",
        "Terapia Ocupacional",
    ],
    "Valdivia": [
        "Arquitectura",
        "Bachillerato en Ciencias de la Salud",
        "Derecho",
        "Enfermería",
        "Fonoaudiología",
        "Ingeniería Civil Industrial",
        "Ingeniería Civil Informática",
        "Ingeniería Comercial",
        "Kinesiología",
        "Medicina",
        "Medicina Veterinaria",
        "Nutrición y Dietética",
        "Obstetricia",
        "Odontología",
        "Psicología",
        "Química y Farmacia",
        "Tecnología Médica",
        "Terapia Ocupacional",
    ],
    "De la Patagonia (Puerto Montt)": [
        "Administración Pública",
        "Arquitectura",
        "Bachillerato en Ciencias de la Salud",
        "Derecho",
        "Enfermería",
        "Fonoaudiología",
        "Ingeniería Civil Industrial",
        "Ingeniería Civil Informática",
        "Ingeniería Comercial",
        "Kinesiología",
        "Medicina",
        "Medicina Veterinaria",
        "Nutrición y Dietética",
        "Obstetricia",
        "Odontología",
        "Pedagogía en Educación Diferencial",
        "Pedagogía en Inglés",
        "Psicología",
        "Química y Farmacia",
        "Tecnología Médica",
        "Terapia Ocupacional",
    ],
    "Campus Virtual": [
        "Administración Pública (Online)",
        "Contador Auditor (Online)",
        "Ingeniería Civil Industrial (Online)",
        "Ingeniería Civil Informática (Online)",
        "Ingeniería Comercial (Online)",
        "Ingeniería en Administración de Empresas (Online)",
        "Ingeniería en Ciberseguridad y Auditoría Informática (Online)",
        "Ingeniería en Gestión Logística (Online)",
        "Ingeniería en Tecnologías de la Información (Online)",
        "Ingeniería Industrial (Online)",
        "Licenciatura en Trabajo Social (Online)",
        "Trabajo Social (Online)",
    ],
}

SEDES: list[str] = list(CARRERAS_POR_SEDE.keys())
CARRERAS: list[str] = sorted(
    {carrera for lista in CARRERAS_POR_SEDE.values() for carrera in lista}
)


def carreras_de_sede(sede: str) -> list[str]:
    """Devuelve solo las carreras disponibles en la sede indicada."""
    return CARRERAS_POR_SEDE.get(sede, [])


# Configuración institucional y de torneo
USS_DOMAIN = "correo.uss.cl"
PLATFORM = "la2"       # LAS
REGIONAL = "americas"  # Cluster de account-v1

CODE_TTL_MINUTES = 10
RESEND_COOLDOWN_SECONDS = 60
MAX_CODE_ATTEMPTS = 5

# Enlaces de comunidad (reemplazar cuando los tengas listos)
DISCORD_URL = "https://discord.gg/baFa3Yt5ns"
BASES_URL = "https://soloqchallengeuss.streamlit.app/bases"  # Opcional: enlace a Notion/PDF/Drive con las bases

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

TIER_LABELS_ES = {
    "UNRANKED": "Sin rango",
    "IRON": "Hierro",
    "BRONZE": "Bronce",
    "SILVER": "Plata",
    "GOLD": "Oro",
    "PLATINUM": "Platino",
    "EMERALD": "Esmeralda",
    "DIAMOND": "Diamante",
    "MASTER": "Maestro",
    "GRANDMASTER": "Gran Maestro",
    "CHALLENGER": "Retador",
}
