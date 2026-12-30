from urllib.parse import quote

import streamlit as st

OVERLAY_BASE_URL = "https://metcheverry02.github.io/soloq-uss-2027/overlay.html"

st.title("🎥 Overlay para Streams (OBS) — SoloQ Challenge USS")
st.caption(
    "Muestra tu posición en el ranking, tu rango en español, LP y racha en vivo "
    "directamente en tu stream. Se actualiza automáticamente cada 10 minutos."
)

# --- 1. Generador de enlace ---
with st.container(border=True):
    st.subheader("1. Genera tu enlace personalizado")
    c1, c2 = st.columns([2, 1])
    riot_name = c1.text_input(
        "ID Riot (sin #)",
        value="MKP Etcheverry",
        placeholder="Ej: MKP Etcheverry",
    )
    riot_tag = c2.text_input(
        "Tag (sin #)",
        value="2002",
        placeholder="Ej: 2002",
    )

    clean_name = riot_name.strip()
    clean_tag = riot_tag.strip().lstrip("#")

    if clean_name and clean_tag:
        encoded_id = quote(f"{clean_name}#{clean_tag}", safe="")
        overlay_url = f"{OVERLAY_BASE_URL}?id={encoded_id}"

        st.markdown("**Copia este enlace para OBS:**")
        st.code(overlay_url, language=None)
        st.caption(
            "Los espacios y el `#` ya están codificados automáticamente (`%20` y `%23`) "
            "para que OBS no corte la dirección."
        )
    else:
        overlay_url = None
        st.info("Ingresa tu ID Riot y tu Tag para generar tu enlace.")

# --- 2. Vista previa en vivo ---
if overlay_url:
    with st.container(border=True):
        st.subheader("2. Vista previa en vivo")
        st.components.v1.iframe(overlay_url, width=400, height=110)

# --- 3. Guía paso a paso para OBS ---
with st.container(border=True):
    st.subheader("3. Cómo agregarlo en OBS Studio")
    st.markdown(
        """
1. Abre **OBS Studio** y selecciona la escena donde transmites League of Legends.
2. En el panel **Fuentes**, haz clic en **`+`** → **Navegador** (*Browser*).
3. Ponle un nombre (ej: `Overlay SoloQ USS`) y pulsa **Aceptar**.
4. En **URL**, pega el enlace exacto que copiaste arriba.
5. Configura el tamaño:
   * **Ancho:** `380`
   * **Alto:** `100`
6. Marca la casilla **Actualizar navegador cuando la escena se active**.
7. Haz clic en **Aceptar** y arrastra la tarjeta a la esquina que prefieras de tu pantalla.
        """
    )

st.info(
    "**¿No aparece tu jugador?** Asegúrate de estar inscrito en el torneo y "
    "revisa que tu **ID Riot** y **Tag** estén escritos igual que en la pestaña **Ranking**."
)

col_a, col_b = st.columns(2)
with col_a:
    st.page_link("views/ranking.py", label="Ver Ranking", icon="🏆", use_container_width=True)
with col_b:
    st.page_link("views/inscribirse.py", label="Inscribirse", icon="📝", use_container_width=True)
