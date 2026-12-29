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
    generar_codigo_y_hash,
    get_supabase_admin,
    normalizar_usuario_uss,
    parse_iso_utc,
    send_verification_code,
    send_welcome_email,
    verificar_canal_twitch,
    verificar_codigo,
    verify_riot_las,
    formatear_rango,
)

st.title("📝 Inscripción — SoloQ Challenge USS")
st.caption(
    f"Servidor exclusivo **LAS**. Necesitarás acceso a tu correo `@{USS_DOMAIN}` para confirmar el código."
)

if "registro_paso" not in st.session_state:
    st.session_state["registro_paso"] = "formulario"

# Mensaje persistente entre reruns
flash = st.session_state.pop("flash_msg", None)
if flash:
    tipo, texto = flash
    if tipo == "success":
        st.success(texto)
    elif tipo == "info":
        st.info(texto)
    else:
        st.warning(texto)

# Pantalla final tras completar la inscripción
inscripcion_ok = st.session_state.get("inscripcion_ok")
if inscripcion_ok:
    st.success(f"¡Inscripción confirmada! Bienvenido/a, **{inscripcion_ok['full_name']}**.")
    twitch_linea = (
        f"\n- **Twitch:** [twitch.tv/{inscripcion_ok['twitch_username']}]"
        f"(https://twitch.tv/{inscripcion_ok['twitch_username']})"
        if inscripcion_ok.get("twitch_username")
        else ""
    )
    st.markdown(
        f"""
- **Riot ID (LAS):** `{inscripcion_ok['riot_id']}`
- **Sede:** {inscripcion_ok['sede']}
- **Carrera:** {inscripcion_ok['career']}
- **Rango inicial detectado:** {inscripcion_ok['rango_inicial']}{twitch_linea}
        """
    )
    if inscripcion_ok.get("correo_ok"):
        st.info(f"También enviamos un correo de confirmación a **{inscripcion_ok['email']}**.")
    else:
        st.warning(
            "Tu inscripción ya quedó guardada en el Ranking, aunque no pudimos entregar el correo "
            "de confirmación en este momento."
        )

    c1, c2 = st.columns(2)
    with c1:
        st.page_link("views/ranking.py", label="Ver Ranking ahora", icon="🏆", use_container_width=True)
    with c2:
        if st.button("Inscribir a otro alumno", use_container_width=True):
            st.session_state.pop("inscripcion_ok", None)
            st.session_state["registro_paso"] = "formulario"
            st.rerun()
    st.stop()


# ---------- PASO 1: DATOS + VALIDACIÓN RIOT + ENVÍO DE CÓDIGO ----------
if st.session_state["registro_paso"] == "formulario":
    with st.container(border=True):
        c1, c2 = st.columns(2)
        nombre = c1.text_input("Nombre", placeholder="Ej: Matías", key="reg_nombre")
        apellido = c2.text_input("Apellido", placeholder="Ej: Etcheverry", key="reg_apellido")

        c3, c4 = st.columns([2, 1])
        riot_name = c3.text_input("ID Riot (sin #)", placeholder="Ej: ING Etcheverry", key="reg_riot_name")
        riot_tag = c4.text_input("Tag (sin #)", placeholder="Ej: ROMI", key="reg_riot_tag")

        usuario_raw = st.text_input(
            "Usuario USS (lo que está antes del @)",
            placeholder="Ej: matias.etcheverry",
            help=f"Escribe solo lo que va antes de @{USS_DOMAIN}.",
            key="reg_usuario_uss",
        )
        st.caption(f"El correo se completará como `usuario@{USS_DOMAIN}`.")

        c5, c6 = st.columns(2)
        sede = c5.selectbox("Sede USS", SEDES, key="reg_sede")
        carreras_disponibles = carreras_de_sede(sede)
        # key vinculada a la sede para reiniciar limpiamente si el usuario cambia de sede
        carrera = c6.selectbox(
            "Carrera",
            carreras_disponibles,
            key=f"reg_carrera_{sede}",
        )

        twitch_raw = st.text_input(
            "Canal de Twitch (opcional)",
            placeholder="Ej: tu_usuario o https://twitch.tv/tu_usuario",
            key="reg_twitch",
        )
        acepta = st.checkbox(
            f"Acepto las bases del torneo y autorizo el uso de mi correo @{USS_DOMAIN} "
            "únicamente para validar mi inscripción.",
            key="reg_acepta",
        )

        enviado = st.button("Inscribirse", type="primary", use_container_width=True, key="reg_submit")

    if st.button("¿Ya recibiste un código? Ingresarlo aquí"):
        st.session_state["registro_paso"] = "verificar"
        st.rerun()

    if enviado:
        nombre = nombre.strip()
        apellido = apellido.strip()
        riot_name = riot_name.strip()
        riot_tag = riot_tag.strip().lstrip("#")

        if not nombre or not apellido or not riot_name or not riot_tag:
            st.error("Completa nombre, apellido, ID Riot y Tag.")
            st.stop()

        if not acepta:
            st.error("Debes aceptar las bases y el uso del correo institucional para continuar.")
            st.stop()

        if carrera not in carreras_de_sede(sede):
            st.error("La carrera seleccionada no está disponible en esa sede.")
            st.stop()

        usuario_uss, email_uss, err_user = normalizar_usuario_uss(usuario_raw)
        if err_user:
            st.error(err_user)
            st.stop()

        admin = get_supabase_admin()

        # 1. Evitar duplicados por correo antes de consultar APIs o enviar correo
        dup_email = (
            admin.table("players")
            .select("id")
            .eq("uss_email", email_uss)
            .limit(1)
            .execute()
        )
        if dup_email.data:
            st.error(f"El correo **{email_uss}** ya está inscrito en el torneo.")
            st.stop()

        # 2. Control de espera entre reenvíos
        now_utc = datetime.now(timezone.utc)
        prev = (
            admin.table("pending_verifications")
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
                    f"Ya enviamos un código a **{email_uss}** hace poco. Espera {espera} s para pedir otro "
                    "o usa el botón para ingresar el código que ya recibiste."
                )
                st.stop()

        # 3. Validar canal de Twitch (opcional) antes de consultar Riot o Brevo
        twitch_user = None
        if twitch_raw.strip():
            with st.spinner("Verificando canal de Twitch..."):
                twitch_user, err_twitch = verificar_canal_twitch(twitch_raw)
            if err_twitch:
                st.error(err_twitch)
                st.stop()

        # 4. Verificación rápida con Riot API (account-v1 + summoner-v4 LAS)
        with st.status("Verificando Riot ID en LAS...", expanded=True) as status:
            acc, err_riot = verify_riot_las(riot_name, riot_tag)
            if err_riot:
                status.update(label="No se pudo verificar el Riot ID", state="error")
                st.error(err_riot)
                st.stop()

            puuid = acc["puuid"]
            canon_name = acc["gameName"]
            canon_tag = acc["tagLine"]
            riot_display = f"{canon_name}#{canon_tag}"
            st.write(f"✅ Cuenta encontrada en LAS: **{riot_display}**")

            # Evitar duplicados por cuenta Riot
            dup_puuid = (
                admin.table("players")
                .select("id")
                .eq("puuid", puuid)
                .limit(1)
                .execute()
            )
            if dup_puuid.data:
                status.update(label="Cuenta ya registrada", state="error")
                st.error(f"La cuenta **{riot_display}** ya está inscrita en el SoloQ Challenge.")
                st.stop()

            # 5. Generar código único y enviarlo por Brevo
            st.write(f"Enviando código de verificación a **{email_uss}**...")
            full_name = f"{nombre} {apellido}"
            codigo, code_hash = generar_codigo_y_hash(email_uss)

            enviado_ok, err_mail = send_verification_code(
                to_email=email_uss,
                full_name=full_name,
                riot_id=riot_display,
                codigo=codigo,
            )
            if not enviado_ok:
                status.update(label="Error al enviar correo", state="error")
                st.error(err_mail or "No se pudo enviar el correo. Intenta más tarde.")
                st.stop()

            expires_at = (now_utc + timedelta(minutes=CODE_TTL_MINUTES)).isoformat()
            admin.table("pending_verifications").upsert(
                {
                    "uss_email": email_uss,
                    "first_name": nombre,
                    "last_name": apellido,
                    "full_name": full_name,
                    "sede": sede,
                    "career": carrera,
                    "riot_game_name": canon_name,
                    "riot_tag_line": canon_tag,
                    "puuid": puuid,
                    "twitch_username": twitch_user,
                    "code_hash": code_hash,
                    "attempts": 0,
                    "expires_at": expires_at,
                    "last_sent_at": now_utc.isoformat(),
                },
                on_conflict="uss_email",
            ).execute()

            status.update(label="¡Código enviado! Revisa tu correo USS.", state="complete")

        st.session_state["pending_usuario_uss"] = usuario_uss
        st.session_state["registro_paso"] = "verificar"
        st.session_state["flash_msg"] = (
            "success",
            f"Enviamos un código de 6 dígitos a **{email_uss}** (revisa también Spam/Correo no deseado). "
            f"Vence en {CODE_TTL_MINUTES} minutos.",
        )
        st.rerun()


# ---------- PASO 2: CONFIRMAR CÓDIGO ----------
else:
    st.subheader("Confirmar correo institucional")
    with st.form("form_codigo"):
        usuario_check = st.text_input(
            "Usuario USS (lo que está antes del @)",
            value=st.session_state.get("pending_usuario_uss", ""),
            help=f"Lo que va antes de @{USS_DOMAIN}.",
        )
        codigo_ingresado = st.text_input(
            "Código de verificación (6 dígitos)",
            max_chars=6,
            placeholder="000000",
        )
        confirmar = st.form_submit_button("Confirmar inscripción", type="primary", use_container_width=True)

    if st.button("← Volver a editar datos o pedir nuevo código"):
        st.session_state["registro_paso"] = "formulario"
        st.rerun()

    if confirmar:
        usuario_uss, email_uss, err_user = normalizar_usuario_uss(usuario_check)
        if err_user:
            st.error(err_user)
            st.stop()

        codigo_limpio = codigo_ingresado.strip()
        if not codigo_limpio.isdigit() or len(codigo_limpio) != 6:
            st.error("El código debe tener exactamente 6 dígitos.")
            st.stop()

        admin = get_supabase_admin()
        pend_res = (
            admin.table("pending_verifications")
            .select("*")
            .eq("uss_email", email_uss)
            .limit(1)
            .execute()
        )
        if not pend_res.data:
            st.error(
                f"No hay una inscripción pendiente para **{email_uss}**. "
                "Vuelve al formulario para solicitar tu código."
            )
            st.stop()

        pend = pend_res.data[0]
        now_utc = datetime.now(timezone.utc)
        expires_at = parse_iso_utc(pend["expires_at"])

        if now_utc > expires_at:
            st.error("El código ya venció. Vuelve al formulario para pedir uno nuevo.")
            st.stop()

        attempts = int(pend.get("attempts", 0))
        if attempts >= MAX_CODE_ATTEMPTS:
            st.error("Superaste el máximo de intentos fallidos. Solicita un código nuevo.")
            st.stop()

        if not verificar_codigo(email_uss, codigo_limpio, pend["code_hash"]):
            new_attempts = attempts + 1
            admin.table("pending_verifications").update({"attempts": new_attempts}).eq(
                "uss_email", email_uss
            ).execute()
            restantes = max(0, MAX_CODE_ATTEMPTS - new_attempts)
            st.error(f"Código incorrecto. Te quedan {restantes} intento(s).")
            st.stop()

        # Código válido: guardar en players
        try:
            ins = (
                admin.table("players")
                .insert(
                    {
                        "first_name": pend["first_name"],
                        "last_name": pend["last_name"],
                        "full_name": pend["full_name"],
                        "uss_email": pend["uss_email"],
                        "sede": pend["sede"],
                        "career": pend["career"],
                        "riot_game_name": pend["riot_game_name"],
                        "riot_tag_line": pend["riot_tag_line"],
                        "puuid": pend["puuid"],
                        "twitch_username": pend.get("twitch_username"),
                        "active": True,
                    }
                )
                .execute()
            )
        except Exception as exc:
            msg = str(exc).lower()
            if "23505" in msg or "duplicate key" in msg:
                admin.table("pending_verifications").delete().eq("uss_email", email_uss).execute()
                st.error("Este correo o cuenta Riot ya fueron inscritos previamente.")
                st.stop()
            print(f"[SUPABASE] Error insertando player: {exc}")
            st.error("Ocurrió un error guardando tu inscripción. Intenta nuevamente.")
            st.stop()

        player_id = ins.data[0]["id"]
        riot_display = f"{pend['riot_game_name']}#{pend['riot_tag_line']}"

        # Capturar primer snapshot de rango para aparecer de inmediato en el Ranking
        rango_inicial = "Pendiente de primera sincronización"
        snap = fetch_soloq_snapshot(pend["puuid"])
        if snap:
            try:
                admin.table("rank_snapshots").insert({"player_id": player_id, **snap}).execute()
                if snap["tier"] in ("UNRANKED", "MASTER", "GRANDMASTER", "CHALLENGER"):
                    rango_inicial = f"{formatear_rango(snap['tier'], snap['division'])} · {snap['lp']} LP"
                else:
                    rango_inicial = f"{snap['tier']} {snap['division']} · {snap['lp']} LP"
            except Exception as exc:
                print(f"[SUPABASE] Error snapshot inicial: {exc}")

        # Limpiar registro pendiente y refrescar caché del leaderboard
        admin.table("pending_verifications").delete().eq("uss_email", email_uss).execute()
        cargar_leaderboard.clear()

        # Enviar correo de confirmación (si falla no revierte la inscripción)
        correo_ok, _ = send_welcome_email(
            to_email=pend["uss_email"],
            full_name=pend["full_name"],
            riot_id=riot_display,
            sede=pend["sede"],
            career=pend["career"],
        )

        st.session_state.pop("pending_usuario_uss", None)
        st.session_state["registro_paso"] = "formulario"
        st.session_state["inscripcion_ok"] = {
            "full_name": pend["full_name"],
            "riot_id": riot_display,
            "sede": pend["sede"],
            "career": pend["career"],
            "email": pend["uss_email"],
            "rango_inicial": rango_inicial,
            "twitch_username": pend.get("twitch_username"),
            "correo_ok": correo_ok,
        }
        st.balloons()
        st.rerun()
