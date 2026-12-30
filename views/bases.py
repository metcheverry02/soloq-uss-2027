import streamlit as st

from config import DISCORD_URL, USS_DOMAIN

st.title("📜 Bases Oficiales — SoloQ Challenge USS 2027")
st.caption(
    "Reglamento, calendario de splits y sistema de premios del torneo universitario "
    "de clasificatorias Solo/Dúo (Servidor LAS)."
)

# --- 1. Elegibilidad y Formato ---
with st.container(border=True):
    st.subheader("1. Elegibilidad y Formato")
    st.markdown(
        f"""
* **Quiénes participan:** Estudiantes vigentes de la **Universidad San Sebastián** de todas sus sedes (**Santiago**, **Concepción**, **Valdivia**, **De la Patagonia** y **Campus Virtual**).
* **Verificación:** Toda inscripción exige un correo institucional `@{USS_DOMAIN}` válido y una cuenta de League of Legends registrada en el servidor **LAS**.
* **Modalidad:** Clasificatoria **Solo/Dúo** (`RANKED_SOLO/DÚO`). El ranking se ordena estrictamente según el elo oficial de Riot Games (**Tier → División → LP**), usando winrate y victorias como criterios de desempate.
* **Cuenta única:** Cada estudiante puede inscribir únicamente **una (1) cuenta** de League of Legends.
        """
    )

# --- 2. Splits y Fechas de Cierre ---
st.subheader("2. Calendario: 3 Splits Independientes")
st.markdown(
    "La competencia **inicia el miércoles 6 de enero**, junto con el reinicio de temporada. "
    "Se divide en **3 splits**, cada uno con sus propios ganadores y reparto "
    "de los premios o fondos acumulados hasta esa fecha:"
)

c1, c2, c3 = st.columns(3)
with c1:
    with st.container(border=True):
        st.markdown("#### Split 1 — First Stand")
        st.caption(
            "Inicia el **6 de enero** (reinicio de temporada) y finaliza "
            "el mismo día de la **Final de First Stand**."
        )
with c2:
    with st.container(border=True):
        st.markdown("#### Split 2 — MSI")
        st.caption("Finaliza el mismo día de la **Final de MSI**.")
with c3:
    with st.container(border=True):
        st.markdown("#### Split 3 — Worlds")
        st.caption("Finaliza el mismo día de la **Final de Worlds**.")

st.info(
    "El corte de resultados de cada split se realizará automáticamente al término de la "
    "gran final del torneo internacional correspondiente, repartiendo el pozo y los premios "
    "acumulados hasta ese momento."
)

# --- 3. Categorías Premiadas y Acumulación ---
st.divider()
st.subheader("3. Categorías Premiadas")
st.markdown(
    """
| Categoría | Criterio de orden | Desempate |
| :--- | :--- | :--- |
| **👑 1er Lugar General** | Mayor elo oficial (Tier → División → LP) | Winrate → Victorias |
| **⚔️ Más Victorias Absolutas** | Mayor cantidad de partidas ganadas (`V`) | Winrate → Elo |
| **🏛️ 1er Lugar por Sede** | Mayor elo dentro de cada una de las 5 sedes | Winrate → Victorias |
| **🎓 1er Lugar por Carrera** | Mayor elo en cada carrera (ranking general sin filtro de sede) | Winrate → Victorias |
| **📈 Mayor WR General** | Mayor winrate con un mínimo de **100 partidas** registradas | Partidas → Victorias → Elo |
    """
)
st.markdown(
    "**Acumulación y Pleno Perfecto (5/5):** Los premios son **acumulables**; una misma persona "
    "puede ganar más de una categoría a la vez. Si un jugador logra liderar las **5 categorías** "
    "(General, Victorias, Mayor WR, Sede y Carrera) al cierre de un split, se adjudica el "
    "**premio especial de Pleno Perfecto**."
)

# --- 4. Premios Iniciales (Financiamiento Privado) ---
st.divider()
with st.container(border=True):
    st.subheader("4. Premios Iniciales (Financiados de forma privada)")
    st.markdown(
        """
* **Anillo de League of Legends:** Para el ganador de cada categoría premiada (**1er lugar general**, **más victorias absolutas**, **mayor WR general** y **1er lugar de cada sede**).
* **Diploma oficial:** Para el **1er lugar de cada carrera** (ranking general sin filtro de sede).
* **Premio Pleno Perfecto (5/5):** Una **skin épica de 1350 RP a elección** para cualquier jugador que logre ganar simultáneamente las 5 categorías en un mismo split.
        """
    )

# --- 5. Fondos Concursables y Pozo en Dinero ---
with st.container(border=True):
    st.subheader("5. Fondos Concursables y Reparto de Excedentes")
    st.markdown(
        """
Una vez iniciado el semestre académico, el proyecto será postulado a **fondos concursables**. En caso de adjudicarse dichos fondos, el dinero obtenido se asignará en el siguiente orden:

1. **Recuperación de inversión:** En primer lugar, se cubrirá el costo de la inversión privada inicial realizada para los premios base.
2. **Reparto del excedente (100% restante):** Todo el dinero sobrante se repartirá en dinero efectivo/transferencia entre los **1ros lugares de cada sede**, siguiendo esta proporción:
    * **40%** para el **1er lugar general** (que a su vez corresponde al 1er lugar de su sede).
    * **15%** para el **1er lugar de cada una de las 4 sedes restantes** (60% en total).
        """
    )

# --- 6. Verificación de Identidad ---
with st.container(border=True):
    st.subheader("6. Verificación de Identidad y Entrega de Premios")
    st.markdown(
        """
Una vez finalizado cada split, y **de forma previa a la entrega de cualquier premio** (anillos, diplomas, skin legendaria o dinero proveniente de fondos concursables), la organización realizará una **verificación de identidad obligatoria** a todos los ganadores.

Esto tiene como objetivo confirmar que el estudiante corresponde efectivamente al titular de la cuenta inscrita, de su correo institucional y de la sede y carrera declaradas. En caso de no superar o rechazar esta verificación, el premio pasará al siguiente lugar correspondiente en el ranking.
        """
    )

# --- 7. Nota Legal y Comunidad ---
st.divider()
col_a, col_b = st.columns(2)
with col_a:
    st.page_link("views/premios.py", label="Ver líderes actuales", icon="🏅", use_container_width=True)
with col_b:
    st.page_link("views/ranking.py", label="Ir al Ranking General", icon="🏆", use_container_width=True)

if DISCORD_URL and "REEMPLAZAR" not in DISCORD_URL:
    st.caption(f"Dudas o reportes de conducta: [Discord oficial del torneo]({DISCORD_URL})")

st.caption(
    "SoloQ Challenge USS no está respaldado por Riot Games y no refleja las opiniones "
    "ni puntos de vista de Riot Games ni de nadie involucrado oficialmente en la producción "
    "o gestión de League of Legends."
)
