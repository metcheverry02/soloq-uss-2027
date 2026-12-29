from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from supabase import create_client

from config import CARRERAS, SEDES
from services import cargar_leaderboard, obtener_streams_en_vivo


@st.cache_resource
def _get_public_supabase():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])


@st.cache_data(ttl=120)
def cargar_ultima_sync() -> str | None:
    try:
        res = (
            _get_public_supabase()
            .table("sync_status")
            .select("last_sync_at")
            .eq("id", 1)
            .limit(1)
            .execute()
        )
        if res.data:
            return res.data[0].get("last_sync_at")
    except Exception:
        return None
    return None


st.title("🏆 Ranking General — SoloQ Challenge USS")
st.caption("Ordenado de mayor a menor elo oficial (Solo/Dúo · LAS).")

try:
    df = cargar_leaderboard()
except Exception as exc:
    print(f"[RANKING] Error leyendo Supabase: {exc}")
    st.error("No se pudo cargar el ranking en este momento.")
    st.stop()

if df.empty:
    st.info("Aún no hay jugadores inscritos.")
    st.page_link("views/inscribirse.py", label="Sé el primero en inscribirte", icon="📝")
    st.stop()

if "twitch_username" not in df.columns:
    df["twitch_username"] = None

df["twitch_clean"] = (
    df["twitch_username"].fillna("").astype(str).str.strip().str.lower()
)
twitch_activos = tuple(sorted(set(df.loc[df["twitch_clean"] != "", "twitch_clean"])))
live_map = obtener_streams_en_vivo(twitch_activos)

df["en_vivo"] = df["twitch_clean"].isin(live_map)
df["live_badge"] = df["en_vivo"].apply(lambda x: "🔴 LIVE" if x else "")
df["twitch_url"] = df["twitch_clean"].apply(
    lambda u: f"https://twitch.tv/{u}" if u else None
)
df["viewers"] = df["twitch_clean"].map(
    lambda u: live_map[u]["viewer_count"] if u in live_map else 0
)

sync_raw = cargar_ultima_sync()
ultima = pd.to_datetime(sync_raw, utc=True, errors="coerce") if sync_raw else pd.NaT
if pd.isna(ultima):
    ultima = pd.to_datetime(df["captured_at"], utc=True, errors="coerce").max()

ultima_txt = (
    ultima.tz_convert(ZoneInfo("America/Santiago")).strftime("%d/%m %H:%M")
    if pd.notna(ultima)
    else "Pendiente"
)
top1 = df.iloc[0]

m1, m2, m3, m4 = st.columns(4)
m1.metric("Inscritos", len(df))
m2.metric("Partidas totales", int(df["partidas"].sum()))
m3.metric("Top 1 actual", top1["full_name"], f"{top1['rango']} · {int(top1['lp'])} LP")
m4.metric("Última sync (Chile)", ultima_txt)

en_vivo_df = df[df["en_vivo"]].sort_values("viewers", ascending=False)
if not en_vivo_df.empty:
    with st.container(border=True):
        enlaces = []
        for _, row in en_vivo_df.iterrows():
            info = live_map.get(row["twitch_clean"], {})
            juego = info.get("game_name") or "Stream"
            viewers = int(info.get("viewer_count", 0))
            enlaces.append(
                f"[**{row['full_name']}** ({juego} · {viewers} viewers)]({row['twitch_url']})"
            )
        st.markdown("🔴 **En vivo ahora:** " + "  ·  ".join(enlaces))

st.divider()

f1, f2, f3, f4 = st.columns([1.0, 1.3, 1.8, 0.9])
sedes_opciones = ["Todas"] + sorted(set(SEDES) | set(df["sede"].dropna().astype(str).unique()))
carreras_opciones = ["Todas"] + sorted(set(CARRERAS) | set(df["career"].dropna().astype(str).unique()))

sede_sel = f1.selectbox("Sede", sedes_opciones)
carrera_sel = f2.selectbox("Carrera", carreras_opciones)
busqueda = f3.text_input("Buscar por nombre", placeholder="Ej: Matías Etcheverry")
with f4:
    st.write("")
    st.write("")
    solo_live = st.checkbox("Solo en vivo", disabled=en_vivo_df.empty)

df_view = df.copy()
if sede_sel != "Todas":
    df_view = df_view[df_view["sede"].astype(str) == sede_sel]
if carrera_sel != "Todas":
    df_view = df_view[df_view["career"].astype(str) == carrera_sel]
if solo_live:
    df_view = df_view[df_view["en_vivo"]]
if busqueda.strip():
    q = busqueda.strip().lower()
    df_view = df_view[
        df_view["full_name"].astype(str).str.lower().str.contains(q, na=False)
        | df_view["first_name"].astype(str).str.lower().str.contains(q, na=False)
        | df_view["last_name"].astype(str).str.lower().str.contains(q, na=False)
    ]

cols = [
    "pos",
    "full_name",
    "riot_id",
    "sede",
    "career",
    "rango",
    "lp",
    "wins",
    "losses",
    "wr_num",
    "racha",
    "live_badge",
    "twitch_url",
]
st.dataframe(
    df_view[cols],
    hide_index=True,
    width="stretch",
    column_config={
        "pos": st.column_config.NumberColumn("#", width="small"),
        "full_name": st.column_config.TextColumn("Nombre"),
        "riot_id": st.column_config.TextColumn("Riot ID"),
        "sede": st.column_config.TextColumn("Sede"),
        "career": st.column_config.TextColumn("Carrera"),
        "rango": st.column_config.TextColumn("Rango SoloQ"),
        "lp": st.column_config.NumberColumn("LP", format="%d"),
        "wins": st.column_config.NumberColumn("V", width="small"),
        "losses": st.column_config.NumberColumn("D", width="small"),
        "wr_num": st.column_config.NumberColumn("Winrate", format="%.1f%%"),
        "racha": st.column_config.TextColumn("Racha", width="small"),
        "live_badge": st.column_config.TextColumn("Live", width="small"),
        "twitch_url": st.column_config.LinkColumn(
            "Twitch",
            display_text=r"https://twitch\.tv/(.*)",
        ),
    },
)

if df_view.empty:
    st.warning("No hay jugadores que coincidan con esos filtros.")

st.caption(
    "SoloQ Challenge USS no está respaldado por Riot Games y no refleja las opiniones "
    "ni puntos de vista de Riot Games ni de nadie involucrado oficialmente en la producción "
    "o gestión de League of Legends."
)
