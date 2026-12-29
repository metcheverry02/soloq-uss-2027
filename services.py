from __future__ import annotations

import hashlib
import hmac
import html
import re
import secrets
from datetime import datetime, timezone
from urllib.parse import quote

import pandas as pd
import requests
import streamlit as st
from supabase import Client, create_client

from config import (
    APEX_TIERS,
    CODE_TTL_MINUTES,
    DIV_ORDER,
    PLATFORM,
    REGIONAL,
    TIER_ORDER,
    USS_DOMAIN,
    calc_lp_score,
)


@st.cache_resource
def get_supabase_public() -> Client:
    return create_client(
        st.secrets["SUPABASE_URL"].strip(),
        st.secrets["SUPABASE_KEY"].strip(),
    )


@st.cache_resource
def get_supabase_admin() -> Client:
    return create_client(
        st.secrets["SUPABASE_URL"].strip(),
        st.secrets["SUPABASE_SERVICE_ROLE_KEY"].strip(),
    )


def parse_iso_utc(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def normalizar_usuario_uss(raw: str) -> tuple[str | None, str | None, str | None]:
    """Devuelve (usuario, correo_completo, error)."""
    u = raw.strip().lower()
    if not u:
        return None, None, "Debes ingresar tu usuario USS."

    # Si incluye '@' (ej: @correo.uss.cl, @uss.cl, error de tipeo, etc.), conserva solo lo anterior
    if "@" in u:
        u = u.split("@", 1)[0].strip()
        if not u:
            return None, None, f"Falta tu usuario antes de @{USS_DOMAIN}."

    if not re.fullmatch(r"[a-z0-9._-]+", u):
        return (
            None,
            None,
            "El usuario USS solo puede contener letras, números, puntos, guiones o guion bajo (sin espacios).",
        )

    return u, f"{u}@{USS_DOMAIN}", None


def generar_codigo_y_hash(email: str) -> tuple[str, str]:
    codigo = f"{secrets.randbelow(1_000_000):06d}"
    salt = secrets.token_hex(8)
    digest = hashlib.sha256(f"{salt}:{email}:{codigo}".encode("utf-8")).hexdigest()
    return codigo, f"{salt}:{digest}"


def verificar_codigo(email: str, codigo: str, stored_hash: str) -> bool:
    if ":" not in stored_hash:
        return False
    salt, expected = stored_hash.split(":", 1)
    actual = hashlib.sha256(f"{salt}:{email}:{codigo.strip()}".encode("utf-8")).hexdigest()
    return hmac.compare_digest(actual, expected)


def verify_riot_las(game_name: str, tag_line: str) -> tuple[dict | None, str | None]:
    """Valida que el Riot ID exista (account-v1) y pertenezca a LAS (summoner-v4)."""
    api_key = st.secrets["RIOT_API_KEY"].strip()
    headers = {"X-Riot-Token": api_key}

    acc_url = (
        f"https://{REGIONAL}.api.riotgames.com/riot/account/v1/accounts/by-riot-id/"
        f"{quote(game_name.strip(), safe='')}/{quote(tag_line.strip().lstrip('#'), safe='')}"
    )
    try:
        r_acc = requests.get(acc_url, headers=headers, timeout=12)
    except requests.RequestException:
        return None, "No pudimos conectar con Riot Games. Intenta en unos segundos."

    if r_acc.status_code == 404:
        return None, f"No se encontró la cuenta '{game_name}#{tag_line}' en Riot Games."
    if r_acc.status_code == 429:
        return None, "La API de Riot está ocupada en este momento. Reintenta en unos segundos."
    if r_acc.status_code in (401, 403):
        return None, "Error de autenticación con Riot API. Avisa a la organización."
    if not r_acc.ok:
        return None, f"Error consultando cuenta en Riot (HTTP {r_acc.status_code})."

    acc = r_acc.json()
    puuid = acc["puuid"]

    sum_url = (
        f"https://{PLATFORM}.api.riotgames.com/lol/summoner/v4/summoners/by-puuid/"
        f"{quote(puuid, safe='')}"
    )
    try:
        r_sum = requests.get(sum_url, headers=headers, timeout=12)
    except requests.RequestException:
        return None, "No pudimos verificar el servidor LAS en este momento. Reintenta."

    if r_sum.status_code == 404:
        return None, "La cuenta existe en Riot, pero no está registrada en el servidor LAS."
    if r_sum.status_code == 429:
        return None, "Límite temporal de Riot API alcanzado. Reintenta en unos segundos."
    if r_sum.status_code in (401, 403):
        return None, "Error de autenticación con Riot API. Avisa a la organización."
    if not r_sum.ok:
        return None, f"Error verificando servidor LAS (HTTP {r_sum.status_code})."

    return {
        "puuid": puuid,
        "gameName": acc.get("gameName", game_name.strip()),
        "tagLine": acc.get("tagLine", tag_line.strip().lstrip("#")),
    }, None


def fetch_soloq_snapshot(puuid: str) -> dict | None:
    """Obtiene el snapshot inicial de RANKED_SOLO_5x5 para insertarlo al inscribirse."""
    api_key = st.secrets["RIOT_API_KEY"].strip()
    headers = {"X-Riot-Token": api_key}
    league_url = (
        f"https://{PLATFORM}.api.riotgames.com/lol/league/v4/entries/by-puuid/"
        f"{quote(puuid, safe='')}"
    )
    try:
        r = requests.get(league_url, headers=headers, timeout=12)
    except requests.RequestException:
        return None

    if not r.ok:
        return None

    entries = r.json()
    soloq = next((e for e in entries if e.get("queueType") == "RANKED_SOLO_5x5"), None)
    now_iso = datetime.now(timezone.utc).isoformat()

    if soloq:
        tier = soloq.get("tier", "UNRANKED")
        division = None if tier in APEX_TIERS else soloq.get("rank")
        lp = int(soloq.get("leaguePoints", 0))
        wins = int(soloq.get("wins", 0))
        losses = int(soloq.get("losses", 0))
        hot_streak = bool(soloq.get("hotStreak", False))
    else:
        tier, division, lp, wins, losses, hot_streak = "UNRANKED", None, 0, 0, 0, False

    return {
        "tier": tier,
        "division": division,
        "lp": lp,
        "lp_score": calc_lp_score(tier, division, lp),
        "wins": wins,
        "losses": losses,
        "hot_streak": hot_streak,
        "captured_at": now_iso,
    }


def _send_brevo_email(
    to_email: str, to_name: str, subject: str, html_content: str
) -> tuple[bool, str | None]:
    api_key = st.secrets["BREVO_API_KEY"].strip()
    sender_email = st.secrets["BREVO_SENDER_EMAIL"].strip()
    sender_name = st.secrets.get("BREVO_SENDER_NAME", "SoloQ Challenge USS").strip()

    payload = {
        "sender": {"name": sender_name, "email": sender_email},
        "to": [{"email": to_email, "name": to_name}],
        "subject": subject,
        "htmlContent": html_content,
    }
    headers = {
        "api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    try:
        r = requests.post(
            "https://api.brevo.com/v3/smtp/email",
            headers=headers,
            json=payload,
            timeout=15,
        )
    except requests.RequestException as exc:
        print(f"[BREVO] Error de conexión: {exc}")
        return False, "Error de conexión con el servicio de correo."

    if 200 <= r.status_code < 300:
        return True, None

    print(f"[BREVO] Error HTTP {r.status_code}: {r.text[:300]}")
    return False, "No se pudo enviar el correo de verificación."


def send_verification_code(to_email: str, full_name: str, riot_id: str, codigo: str) -> tuple[bool, str | None]:
    safe_name = html.escape(full_name)
    safe_riot = html.escape(riot_id)
    body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 520px; margin: auto; color: #1f2937;">
      <h2>SoloQ Challenge USS 2027</h2>
      <p>Hola <strong>{safe_name}</strong>,</p>
      <p>Recibimos tu solicitud para inscribir la cuenta <strong>{safe_riot}</strong> (LAS).</p>
      <p>Tu código de verificación es:</p>
      <div style="font-size: 32px; font-weight: bold; letter-spacing: 6px; padding: 14px 20px; background: #f3f4f6; border-radius: 8px; display: inline-block;">
        {codigo}
      </div>
      <p style="margin-top: 16px; font-size: 13px; color: #6b7280;">
        Este código vence en {CODE_TTL_MINUTES} minutos y es personal. Si no solicitaste esta inscripción, ignora este mensaje.
      </p>
    </div>
    """
    return _send_brevo_email(
        to_email=to_email,
        to_name=full_name,
        subject="Código de verificación — SoloQ Challenge USS",
        html_content=body,
    )


def send_welcome_email(
    to_email: str, full_name: str, riot_id: str, sede: str, career: str
) -> tuple[bool, str | None]:
    safe_name = html.escape(full_name)
    safe_riot = html.escape(riot_id)
    safe_sede = html.escape(sede)
    safe_career = html.escape(career)
    body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 520px; margin: auto; color: #1f2937;">
      <h2>¡Ya estás inscrito en el SoloQ Challenge USS 2027!</h2>
      <p>Hola <strong>{safe_name}</strong>, tu correo institucional fue validado y tu inscripción quedó confirmada.</p>
      <ul>
        <li><strong>Riot ID (LAS):</strong> {safe_riot}</li>
        <li><strong>Sede:</strong> {safe_sede}</li>
        <li><strong>Carrera:</strong> {safe_career}</li>
      </ul>
      <p>Ya puedes revisar tu posición en la pestaña <strong>Ranking</strong> de la plataforma. ¡Nos vemos en la Grieta!</p>
    </div>
    """
    return _send_brevo_email(
        to_email=to_email,
        to_name=full_name,
        subject="Inscripción confirmada — SoloQ Challenge USS 2027",
        html_content=body,
    )

def send_profile_edit_code(
    to_email: str, full_name: str, codigo: str
) -> tuple[bool, str | None]:
    safe_name = html.escape(full_name)
    body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 520px; margin: auto; color: #1f2937;">
      <h2>SoloQ Challenge USS 2027</h2>
      <p>Hola <strong>{safe_name}</strong>,</p>
      <p>Recibimos una solicitud para editar los datos de tu perfil.</p>
      <p>Tu código de acceso es:</p>
      <div style="font-size: 32px; font-weight: bold; letter-spacing: 6px; padding: 14px 20px; background: #f3f4f6; border-radius: 8px; display: inline-block;">
        {codigo}
      </div>
      <p style="margin-top: 16px; font-size: 13px; color: #6b7280;">
        Este código vence en {CODE_TTL_MINUTES} minutos y es personal. Si no solicitaste editar tu perfil, ignora este mensaje.
      </p>
    </div>
    """
    return _send_brevo_email(
        to_email=to_email,
        to_name=full_name,
        subject="Código para editar tu perfil — SoloQ Challenge USS",
        html_content=body,
    )

def formatear_rango(tier: str, division: str | None) -> str:
    if tier in ("UNRANKED", "MASTER", "GRANDMASTER", "CHALLENGER"):
        return tier
    return f"{tier} {division or ''}".strip()


@st.cache_data(ttl=120)
def cargar_leaderboard() -> pd.DataFrame:
    res = get_supabase_public().table("public_leaderboard").select("*").execute()
    if not res.data:
        return pd.DataFrame()

    df = pd.DataFrame(res.data)
    df["riot_id"] = df["riot_game_name"].astype(str) + "#" + df["riot_tag_line"].astype(str)
    df["partidas"] = df["wins"].fillna(0).astype(int) + df["losses"].fillna(0).astype(int)
    df["wr_num"] = df.apply(
        lambda r: (r["wins"] / r["partidas"] * 100.0) if r["partidas"] > 0 else 0.0, axis=1
    )
    df["rango"] = df.apply(lambda r: formatear_rango(r["tier"], r["division"]), axis=1)
    df["racha"] = df["hot_streak"].apply(lambda x: "🔥" if bool(x) else "")
    df["tier_rank"] = df["tier"].map(TIER_ORDER).fillna(0).astype(int)
    df["div_rank"] = df.apply(
        lambda r: 4 if r["tier"] in APEX_TIERS else DIV_ORDER.get(r["division"], -1),
        axis=1,
    )

    df = df.sort_values(
        by=["tier_rank", "div_rank", "lp", "wr_num", "wins"],
        ascending=[False, False, False, False, False],
    ).reset_index(drop=True)
    df["pos"] = df.index + 1
    return df
