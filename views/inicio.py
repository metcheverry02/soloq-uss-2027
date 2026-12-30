import streamlit as st

from config import BASES_URL, DISCORD_URL
from services import cargar_leaderboard

col_logo, col_titulo = st.columns([1, 10], gap="small", vertical_alignment="center")
with col_logo:
    st.image("logo.png", width=120)
with col_titulo:
    st.title("SoloQ Challenge USS — Temporada 2027")

st.subheader("¡Bienvenido a la competencia universitaria de Solo/Dúo en LAS!")

st.subheader("¡Bienvenido a la competencia universitaria de Solo/Dúo en LAS!")
st.info("🚀 **Inicio oficial:** miércoles **6 de enero**, junto con el reinicio de temporada.")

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
with st.container(border=True):
    st.subheader("🏅 Premios SoloQ Challenge USS 2027")
    st.markdown(
        """
* **1er lugar general** (mayor elo oficial Solo/Dúo en LAS)
* **1er lugar en victorias absolutas** (mayor cantidad de partidas ganadas)
* **1er lugar de cada sede** (Santiago, Concepción, Valdivia, De la Patagonia y Campus Virtual)
* **1er lugar de cada carrera** (ranking general sin filtro de sede)
* **Mayor winrate general** (mínimo 100 partidas registradas)

**Premios acumulables y Pleno Perfecto:** Una misma persona puede ganar más de una categoría. Si un jugador logra el **pleno total** (General, Victorias, Mayor WR, Sede y Carrera), recibirá un **premio extra especial**.
        """
    )
    st.page_link(
        "views/premios.py",
        label="Ver líderes y tabla de premios",
        icon="🏅",
        use_container_width=True,
    )
