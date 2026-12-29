import base64
from pathlib import Path
import streamlit as st

from config import BASES_URL, DISCORD_URL
from services import cargar_leaderboard

logo_b64 = base64.b64encode(Path("logo.png").read_bytes()).decode("utf-8")
st.markdown(
    f"""
    <div style="display: flex; align-items: center; gap: 14px; margin-bottom: 0.5rem;">
        <img src="data:image/png;base64,{logo_b64}" alt="Logo SoloQ Challenge USS"
             style="width: 56px; height: 56px; object-fit: contain; border-radius: 10px;" />
        <h1 style="margin: 0; padding: 0;">SoloQ Challenge USS — Temporada 1 2027</h1>
    </div>
    """,
    unsafe_allow_html=True,
)
st.subheader("¡Bienvenido a la competencia universitaria de Solo/Dúo en LAS!")

st.markdown(
    """
    El **SoloQ Challenge USS** reúne a estudiantes de la **Universidad San Sebastián** en una
    tabla oficial de clasificatorias **Solo/Dúo** en el servidor **LAS**. Inscríbete con tu
    correo institucional `@correo.uss.cl`, sube LP durante la temporada y compite por el primer
    lugar general, de tu sede y de tu carrera.

    **¿Cómo funciona?**
    1. Ve a **Inscribirse** en el menú izquierdo y completa tus datos junto a tu Riot ID.
    2. Verificamos automáticamente que tu cuenta exista en **LAS** y te enviamos un código a tu correo `@correo.uss.cl`.
    3. Confirma el código y quedarás dentro del **Ranking**, donde tus datos se actualizan automáticamente.
    """
)

try:
    df = cargar_leaderboard()
    total_inscritos = len(df)
    total_partidas = int(df["partidas"].sum()) if not df.empty else 0
except Exception:
    total_inscritos = 0
    total_partidas = 0

c1, c2 = st.columns(2)
c1.metric("Estudiantes inscritos", total_inscritos)
c2.metric("Partidas SoloQ registradas", total_partidas)

st.divider()

b1, b2 = st.columns(2)
with b1:
    st.page_link("views/inscribirse.py", label="Ir a Inscribirse", icon="📝", use_container_width=True)
with b2:
    st.page_link("views/ranking.py", label="Ver Ranking", icon="🏆", use_container_width=True)

enlaces = [f"[Discord del torneo]({DISCORD_URL})"]
if BASES_URL:
    enlaces.append(f"[Bases oficiales]({BASES_URL})")

st.caption(" · ".join(enlaces))
st.caption(
    "SoloQ Challenge USS no está respaldado por Riot Games y no refleja las opiniones "
    "ni puntos de vista de Riot Games ni de nadie involucrado oficialmente en la producción "
    "o gestión de League of Legends."
)
