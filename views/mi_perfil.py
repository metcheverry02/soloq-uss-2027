from datetime import datetime, timedelta, timezone

import streamlit as st

from config import (
    CARRERAS,
    CODE_TTL_MINUTES,
    MAX_CODE_ATTEMPTS,
    RESEND_COOLDOWN_SECONDS,
    SEDES,
    USS_DOMAIN,
)
from services import (
    cargar_leaderboard,
    fetch_soloq_snapshot,
    generar_codigo_y_hash,
    get_supabase_admin,
    normalizar_usuario_uss,
    parse_iso_utc,
    send_profile_edit_code,
    verificar_canal_twitch,
    verificar_codigo,
    verify_riot_las,
)

SESSION_TTL_MINUTES = 30

st.title("👤 Mi Perfil — SoloQ Challenge USS")
st.caption(
    f"Ingresa con un código enviado a tu correo `@{USS_DOMAIN}` para editar tus datos de inscripción."
)

if "perfil_paso" not in st.session_state:
    st.session_state["perfil_paso"] = "solicitar"

# Mensajes persistentes entre reruns
flash = st.session_state.pop("perfil_flash", None)
if flash:
    tipo, texto = flash
    if tipo == "success":
        st.success(texto)
    elif tipo == "info":
        st.info(texto)
    else:
        st.warning(texto)

# Expirar sesión de edición si lleva mucho tiempo inactiva
auth = st.session_state.get("perfil_auth")
if auth:
    verified_at = parse_iso_utc(auth["verified_at"])
    if (datetime.now(timezone.utc) - verified_at).total_seconds() > SESSION_TTL_MINUTES * 60:
        st.session_state.pop("perfil_auth", None)
        st.session_state["perfil_flash"] = (
            "warning",
            "Tu sesión de edición expiró. Solicita un nuevo código para volver a ingresar.",
        )
        st.rerun()


# ---------- PASO 3: PANEL DE EDICIÓN (SIN SEGUNDO CÓDIGO) ----------
if auth:
    admin = get_supabase_admin()
    res = (
        admin.table("players")
        .select("*")
        .eq("id", auth["player_id"])
        .limit(1)
        .execute()
    )
    if not res.data or not res.data[0].get("active", True):
        st.session_state.pop("perfil_auth", None)
        st.error("Tu inscripción ya no está disponible o fue desactivada.")
        st.stop()

    player = res.data[0]
    curr_riot_name = player["riot_game_name"].strip()
    curr_riot_tag = player["riot_tag_line"].strip().lstrip("#")
    curr_twitch = (player.get("twitch_username") or "").strip().lower()

    sedes_opciones = list(SEDES)
    if player["sede"] not in sedes_opciones:
        sedes_opciones.append(player["sede"])

    carreras_opciones = list(CARRERAS)
    if player["career"] not in carreras_opciones:
        carreras_opciones.append(player["career"])

    st.subheader(f"Editando perfil de {player['full_name']}")
    st.caption(
        "Puedes modificar tus datos y guardar directamente. Si cambias tu **ID Riot** o **Tag**, "
        "lo volveremos a verificar en **LAS** antes de aplicar los cambios."
    )

    with st.form("form_editar_perfil"):
        c1, c2 = st.columns(2)
        nombre = c1.text_input("Nombre", value=player["first_name"])
        apellido = c2.text_input("Apellido", value=player["last_name"])

        c3, c4 = st.columns([2, 1])
        riot_name = c3.text_input("ID Riot (sin #)", value=curr_riot_name)
        riot_tag = c4.text_input("Tag (sin #)", value=curr_riot_tag)

        st.text_input(
            "Correo institucional asociado (no editable)",
            value=player["uss_email"],
            disabled=True,
            help="Si necesitas cambiar el correo asociado, contacta a la organización.",
        )

        c5, c6 = st.columns(2)
        sede = c5.selectbox(
            "Sede USS",
            sedes_opciones,
            index=sedes_opciones.index(player["sede"]),
        )
        carrera = c6.selectbox(
            "Carrera",
            carreras_opciones,
            index=carreras_opciones.index(player["career"]),
        )

        twitch_raw = st.text_input(
            "Canal de Twitch (opcional)",
            value=curr_twitch,
            placeholder="Ej: tu_usuario o https://twitch.tv/tu_usuario",
            help="Déjalo vacío si quieres quitar tu canal del Ranking.",
        )
