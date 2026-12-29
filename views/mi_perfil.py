from datetime import datetime, timedelta, timezone

import streamlit as st

from config import (
    CODE_TTL_MINUTES,
    MAX_CODE_ATTEMPTS,
    RESEND_COOLDOWN_SECONDS,
    SEDES,
    USS_DOMAIN,
    carreras_de_sede,
)
from services import (
    cargar_leaderboard,
    fetch_soloq_snapshot,
    formatear_rango,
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
        for k in [k for k in st.session_state if k.startswith("perfil_edit_")]:
            st.session_state.pop(k, None)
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
    pid = player["id"]
    curr_riot_name = player["riot_game_name"].strip()
    curr_riot_tag = player["riot_tag_line"].strip().lstrip("#")
    curr_twitch = (player.get("twitch_username") or "").strip().lower()

    # Mapea valores antiguos de prueba para evitar errores al abrir el perfil
    sede_guardada = player["sede"]
    if sede_guardada == "Paicaví":
        sede_guardada = "Concepción"
    elif sede_guardada == "Bellavista":
        sede_guardada = "Santiago"

    sedes_opciones = list(SEDES)
    if sede_guardada not in sedes_opciones:
        sedes_opciones.insert(0, sede_guardada)

    st.subheader(f"Editando perfil de {player['full_name']}")
    st.caption(
        "Puedes modificar tus datos y guardar directamente. Si cambias tu **ID Riot** o **Tag**, "
        "lo volveremos a verificar en **LAS** antes de aplicar los cambios."
    )

    with st.container(border=True):
        c1, c2 = st.columns(2)
        nombre = c1.text_input(
            "Nombre",
            value=player["first_name"],
            key=f"perfil_edit_{pid}_nombre",
        )
        apellido = c2.text_input(
            "Apellido",
            value=player["last_name"],
            key=f"perfil_edit_{pid}_apellido",
        )

        c3, c4 = st.columns([2, 1])
        riot_name = c3.text_input(
            "ID Riot (sin #)",
            value=curr_riot_name,
            key=f"perfil_edit_{pid}_riot_name",
        )
        riot_tag = c4.text_input(
            "Tag (sin #)",
            value=curr_riot_tag,
            key=f"perfil_edit_{pid}_riot_tag",
        )

        st.text_input(
            "Correo institucional asociado (no editable)",
            value=player["uss_email"],
            disabled=True,
            help="Si necesitas cambiar el correo asociado, contacta a la organización.",
            key=f"perfil_edit_{pid}_email_ro",
        )

        c5, c6 = st.columns(2)
        sede = c5.selectbox(
            "Sede USS",
            sedes_opciones,
            index=sedes_opciones.index(sede_guardada),
            key=f"perfil_edit_{pid}_sede",
        )

        carreras_opciones = list(carreras_de_sede(sede))
        if not carreras_opciones:
            carreras_opciones = [player["career"]]

        idx_carrera = (
            carreras_opciones.index(player["career"])
            if player["career"] in carreras_opciones
            else 0
        )
        # key vinculada a la sede para reiniciar limpiamente al cambiar de sede
        carrera = c6.selectbox(
            "Carrera",
            carreras_opciones,
            index=idx_carrera,
            key=f"perfil_edit_{pid}_carrera_{sede}",
        )

        twitch_raw = st.text_input(
            "Canal de Twitch (opcional)",
            value=curr_twitch,
            placeholder="Ej: tu_usuario o https://twitch.tv/tu_usuario",
            help="Déjalo vacío si quieres quitar tu canal del Ranking.",
            key=f"perfil_edit_{pid}_twitch",
        )

        guardar = st.button(
            "Guardar cambios",
            type="primary",
            use_container_width=True,
            key=f"perfil_edit_{pid}_guardar",
        )

    b1, b2 = st.columns(2)
    with b1:
        st.page_link("views/ranking.py", label="Ver Ranking", icon="🏆", use_container_width=True)
    with b2:
        if st.button("Cerrar sesión", use_container_width=True):
            for k in [k for k in st.session_state if k.startswith("perfil_edit_")]:
                st.session_state.pop(k, None)
            st.session_state.pop("perfil_auth", None)
            st.session_state["perfil_paso"] = "solicitar"
            st.rerun()

    if guardar:
        nombre = nombre.strip()
        apellido = apellido.strip()
        riot_name = riot_name.strip()
        riot_tag = riot_tag.strip().lstrip("#")
        twitch_input = twitch_raw.strip()

        if not nombre or not apellido or not riot_name or not riot_tag:
            st.error("Completa nombre, apellido, ID Riot y Tag.")
            st.stop()

        if carrera not in carreras_de_sede(sede):
            st.error("La carrera seleccionada no está disponible en esa sede.")
            st.stop()

        cambio_riot = (riot_name != curr_riot_name) or (riot_tag != curr_riot_tag)
        cambio_otros = (
            nombre != player["first_name"]
            or apellido != player["last_name"]
            or sede != player["sede"]
            or carrera != player["career"]
        )
        cambio_twitch_raw = twitch_input.lower() != curr_twitch

        if not cambio_riot and not cambio_otros and not cambio_twitch_raw:
            st.info("No realizaste ningún cambio.")
            st.stop()

        # Validar canal de Twitch solo si se modificó (antes de consultar Riot)
        new_twitch = curr_twitch or None
        cambio_twitch = False
        if cambio_twitch_raw:
            if not twitch_input:
                new_twitch = None
                cambio_twitch = bool(curr_twitch)
            else:
                with st.spinner("Verificando canal de Twitch..."):
                    tw_val, err_twitch = verificar_canal_twitch(twitch_input)
                if err_twitch:
                    st.error(err_twitch)
                    st.stop()
                new_twitch = tw_val
                cambio_twitch = (new_twitch or "") != curr_twitch

        if not cambio_riot and not cambio_otros and not cambio_twitch:
            st.info("No realizaste ningún cambio.")
            st.stop()

        new_game_name = curr_riot_name
        new_tag_line = curr_riot_tag
        new_puuid = player.get("puuid")
        cambio_puuid = False

        # Reverificar solo si cambió el ID Riot o el Tag
        if cambio_riot:
            with st.status("Verificando nuevo Riot ID en LAS...", expanded=True) as status:
                acc, err_riot = verify_riot_las(riot_name, riot_tag)
                if err_riot:
                    status.update(label="Riot ID incorrecto", state="error")
                    st.error(f"El Riot ID no es correcto: {err_riot}")
                    st.stop()

                new_puuid = acc["puuid"]
                new_game_name = acc["gameName"]
                new_tag_line = acc["tagLine"]
                riot_display = f"{new_game_name}#{new_tag_line}"

                dup_puuid = (
                    admin.table("players")
                    .select("id")
                    .eq("puuid", new_puuid)
                    .neq("id", player["id"])
                    .limit(1)
                    .execute()
                )
                if dup_puuid.data:
                    status.update(label="Cuenta ya registrada", state="error")
                    st.error(
                        f"La cuenta **{riot_display}** ya está inscrita por otro jugador."
                    )
                    st.stop()

                cambio_puuid = new_puuid != player.get("puuid")
                status.update(
                    label=f"Riot ID verificado en LAS: {riot_display}",
                    state="complete",
                )

        full_name = f"{nombre} {apellido}"
        try:
            admin.table("players").update(
                {
                    "first_name": nombre,
                    "last_name": apellido,
                    "full_name": full_name,
                    "sede": sede,
                    "career": carrera,
                    "riot_game_name": new_game_name,
                    "riot_tag_line": new_tag_line,
                    "puuid": new_puuid,
                    "twitch_username": new_twitch,
                }
            ).eq("id", player["id"]).execute()
        except Exception as exc:
            msg = str(exc).lower()
            if "23505" in msg or "duplicate key" in msg:
                st.error("Esa cuenta de Riot ya está inscrita por otro jugador.")
                st.stop()
            print(f"[SUPABASE] Error actualizando perfil: {exc}")
            st.error("Ocurrió un error guardando los cambios. Intenta nuevamente.")
            st.stop()

        rango_msg = ""
        if cambio_puuid:
            snap = fetch_soloq_snapshot(new_puuid)
            if snap:
                try:
                    admin.table("rank_snapshots").insert(
                        {"player_id": player["id"], **snap}
                    ).execute()
                    rango_txt = f"{formatear_rango(snap['tier'], snap['division'])} · {snap['lp']} LP"
                    rango_msg = f" Nuevo rango detectado: **{rango_txt}**."
                except Exception as exc:
                    print(f"[SUPABASE] Error snapshot tras edición de perfil: {exc}")

        for k in [k for k in st.session_state if k.startswith("perfil_edit_")]:
            st.session_state.pop(k, None)

        cargar_leaderboard.clear()
        st.session_state["perfil_flash"] = (
            "success",
            f"Perfil actualizado correctamente.{rango_msg} Los cambios ya se reflejan en el Ranking.",
        )
        st.rerun()

    st.stop()


# ---------- PASO 1: SOLICITAR CÓDIGO DE ACCESO ----------
if st.session_state["perfil_paso"] == "solicitar":
    with st.form("form_solicitar_codigo_perfil"):
        usuario_raw = st.text_input(
            "Usuario USS (lo que está antes del @)",
            placeholder="Ej: matias.etcheverry",
            help=f"Escribe solo lo que va antes de @{USS_DOMAIN}.",
        )
        st.caption(f"Te enviaremos un código de 6 dígitos a `usuario@{USS_DOMAIN}`.")
        solicitar = st.form_submit_button(
            "Enviar código de acceso", type="primary", use_container_width=True
        )

    if st.button("¿Ya recibiste un código? Ingresarlo aquí"):
        st.session_state["perfil_paso"] = "verificar"
        st.rerun()

    if solicitar:
        usuario_uss, email_uss, err_user = normalizar_usuario_uss(usuario_raw)
        if err_user:
            st.error(err_user)
            st.stop()

        admin = get_supabase_admin()
        player_res = (
            admin.table("players")
            .select("id, full_name, active")
            .eq("uss_email", email_uss)
            .limit(1)
            .execute()
        )
        if not player_res.data:
            st.error(f"No encontramos una inscripción asociada a **{email_uss}**.")
            st.stop()
        if not player_res.data[0].get("active", True):
            st.error("Tu inscripción no se encuentra activa. Contacta a la organización.")
            st.stop()

        now_utc = datetime.now(timezone.utc)
        prev = (
            admin.table("profile_edit_codes")
            .select("last_sent_at")
            .eq("uss_email", email_uss)
            .limit(1)
            .execute()
        )
        if prev.data and prev.data[0].get("last_sent_at"):
            last_sent = parse_iso_utc(prev.data[0]["last_sent_at"])
            elapsed = (now_utc - last_sent).total_seconds()
            if elapsed < RESEND_COOLDOWN_SECONDS:
                espera = int(RESEND_COOLDOWN_SECONDS - elapsed) + 1
                st.warning(
                    f"Ya enviamos un código a **{email_uss}** hace poco. "
                    f"Espera {espera} s para pedir otro o ingresa el que ya recibiste."
                )
                st.stop()

        codigo, code_hash = generar_codigo_y_hash(email_uss)
        enviado_ok, err_mail = send_profile_edit_code(
            to_email=email_uss,
            full_name=player_res.data[0]["full_name"],
            codigo=codigo,
        )
        if not enviado_ok:
            st.error(err_mail or "No se pudo enviar el correo. Intenta más tarde.")
            st.stop()

        expires_at = (now_utc + timedelta(minutes=CODE_TTL_MINUTES)).isoformat()
        admin.table("profile_edit_codes").upsert(
            {
                "uss_email": email_uss,
                "code_hash": code_hash,
                "attempts": 0,
                "expires_at": expires_at,
                "last_sent_at": now_utc.isoformat(),
            },
            on_conflict="uss_email",
        ).execute()

        st.session_state["perfil_pending_usuario_uss"] = usuario_uss
        st.session_state["perfil_paso"] = "verificar"
        st.session_state["perfil_flash"] = (
            "success",
            f"Enviamos un código de 6 dígitos a **{email_uss}** (revisa también Spam/Correo no deseado). "
            f"Vence en {CODE_TTL_MINUTES} minutos.",
        )
        st.rerun()


# ---------- PASO 2: VERIFICAR CÓDIGO ----------
else:
    st.subheader("Ingresar código de acceso")
    with st.form("form_verificar_codigo_perfil"):
        usuario_check = st.text_input(
            "Usuario USS (lo que está antes del @)",
            value=st.session_state.get("perfil_pending_usuario_uss", ""),
            help=f"Lo que va antes de @{USS_DOMAIN}.",
        )
        codigo_ingresado = st.text_input(
            "Código de acceso (6 dígitos)",
            max_chars=6,
            placeholder="000000",
        )
        entrar = st.form_submit_button(
            "Acceder a Mi Perfil", type="primary", use_container_width=True
        )

    if st.button("← Volver o pedir un nuevo código"):
        st.session_state["perfil_paso"] = "solicitar"
        st.rerun()

    if entrar:
        usuario_uss, email_uss, err_user = normalizar_usuario_uss(usuario_check)
        if err_user:
            st.error(err_user)
            st.stop()

        codigo_limpio = codigo_ingresado.strip()
        if not codigo_limpio.isdigit() or len(codigo_limpio) != 6:
            st.error("El código debe tener exactamente 6 dígitos.")
            st.stop()

        admin = get_supabase_admin()
        row_res = (
            admin.table("profile_edit_codes")
            .select("*")
            .eq("uss_email", email_uss)
            .limit(1)
            .execute()
        )
        if not row_res.data:
            st.error(
                f"No hay un código activo para **{email_uss}**. Vuelve atrás para solicitar uno."
            )
            st.stop()

        row = row_res.data[0]
        now_utc = datetime.now(timezone.utc)
        if now_utc > parse_iso_utc(row["expires_at"]):
            st.error("El código ya venció. Vuelve atrás para pedir uno nuevo.")
            st.stop()

        attempts = int(row.get("attempts", 0))
        if attempts >= MAX_CODE_ATTEMPTS:
            st.error("Superaste el máximo de intentos fallidos. Solicita un código nuevo.")
            st.stop()

        if not verificar_codigo(email_uss, codigo_limpio, row["code_hash"]):
            new_attempts = attempts + 1
            admin.table("profile_edit_codes").update({"attempts": new_attempts}).eq(
                "uss_email", email_uss
            ).execute()
            restantes = max(0, MAX_CODE_ATTEMPTS - new_attempts)
            st.error(f"Código incorrecto. Te quedan {restantes} intento(s).")
            st.stop()

        admin.table("profile_edit_codes").delete().eq("uss_email", email_uss).execute()

        player_res = (
            admin.table("players")
            .select("id, active")
            .eq("uss_email", email_uss)
            .limit(1)
            .execute()
        )
        if not player_res.data or not player_res.data[0].get("active", True):
            st.error("Tu inscripción no está activa o no fue encontrada.")
            st.stop()

        st.session_state.pop("perfil_pending_usuario_uss", None)
        st.session_state["perfil_paso"] = "solicitar"
        st.session_state["perfil_auth"] = {
            "player_id": player_res.data[0]["id"],
            "email": email_uss,
            "verified_at": now_utc.isoformat(),
        }
        st.session_state["perfil_flash"] = (
            "success",
            "Acceso verificado. Edita los datos que necesites y presiona Guardar cambios.",
        )
        st.rerun()
