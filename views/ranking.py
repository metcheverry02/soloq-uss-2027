from supabase import create_client
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from config import CARRERAS, SEDES
from services import cargar_leaderboard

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

if df.empty:
    st.info("Aún no hay jugadores inscritos.")
    st.page_link("views/inscribirse.py", label="Sé el primero en inscribirte", icon="📝")
    st.stop()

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
top1 = df.iloc[0]

m1, m2, m3, m4 = st.columns(4)
m1.metric("Inscritos", len(df))
m2.metric("Partidas totales", int(df["partidas"].sum()))
m3.metric("Top 1 actual", top1["full_name"], f"{top1['rango']} · {int(top1['lp'])} LP")
m4.metric("Última sync (Chile)", ultima_txt)

st.divider()

f1, f2, f3 = st.columns([1.1, 1.4, 2])
sedes_opciones = ["Todas"] + sorted(set(SEDES) | set(df["sede"].dropna().astype(str).unique()))
carreras_opciones = ["Todas"] + sorted(set(CARRERAS) | set(df["career"].dropna().astype(str).unique()))

sede_sel = f1.selectbox("Sede", sedes_opciones)
carrera_sel = f2.selectbox("Carrera", carreras_opciones)
busqueda = f3.text_input("Buscar por nombre", placeholder="Ej: Matías Etcheverry")

df_view = df.copy()
if sede_sel != "Todas":
    df_view = df_view[df_view["sede"].astype(str) == sede_sel]
if carrera_sel != "Todas":
    df_view = df_view[df_view["career"].astype(str) == carrera_sel]
if busqueda.strip():
    q = busqueda.strip().lower()
    df_view = df_view[
        df_view["full_name"].astype(str).str.lower().str.contains(q, na=False)
        | df_view["first_name"].astype(str).str.lower().str.contains(q, na=False)
        | df_view["last_name"].astype(str).str.lower().str.contains(q, na=False)
    ]

cols = ["pos", "full_name", "riot_id", "sede", "career", "rango", "lp", "wins", "losses", "wr_num", "racha"]
st.dataframe(
    df_view[cols],
    hide_index=True,
    use_container_width=True,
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
    },
)

if df_view.empty:
    st.warning("No hay jugadores que coincidan con esos filtros.")

st.caption(
    "SoloQ Challenge USS no está respaldado por Riot Games y no refleja las opiniones "
    "ni puntos de vista de Riot Games ni de nadie involucrado oficialmente en la producción "
    "o gestión de League of Legends."
)
