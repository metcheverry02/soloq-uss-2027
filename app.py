import base64
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="SoloQ Challenge USS 2027",
    page_icon="logo.png",
    layout="wide",
)

def aplicar_fondo(ruta_imagen: str, opacidad: float = 0.18):
    archivo = Path(__file__).resolve().parent / ruta_imagen
    if not archivo.exists():
        return
    ext = archivo.suffix.lower().lstrip(".")
    mime = "jpeg" if ext in ("jpg", "jpeg") else "png"
    b64 = base64.b64encode(archivo.read_bytes()).decode("utf-8")

    st.markdown(
        f"""
        <style>
        /* Fondo base oscuro */
        [data-testid="stAppViewContainer"] {{
            background-color: #0b1020;
            position: relative;
        }}

        /* Imagen de fondo lejana con opacidad reducida */
        [data-testid="stAppViewContainer"]::before {{
            content: "";
            position: fixed;
            inset: 0;
            background-image: url("data:image/{mime};base64,{b64}");
            background-size: cover;
            background-position: center top;
            background-repeat: no-repeat;
            opacity: {opacidad};
            filter: blur(1.5px);
            pointer-events: none;
            z-index: 0;
        }}

        /* Mantiene todo el contenido nítido por encima del fondo */
        [data-testid="stAppViewContainer"] > .main,
        [data-testid="stMainBlockContainer"],
        section.main {{
            position: relative;
            z-index: 1;
            background: transparent;
        }}

        /* Header superior transparente para que no tape la imagen */
        [data-testid="stHeader"] {{
            background: transparent;
        }}

        /* Fondo sólido para bloques con borde, formularios, expanders y métricas */
        div[data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stForm"],
        div[data-testid="stExpander"],
        div[data-testid="stMetric"] {{
            background-color: #0b1020 !important;
            border: 1px solid rgba(148, 163, 184, 0.22) !important;
            border-radius: 10px !important;
        }}

        /* Evita doble fondo o bordes internos raros */
        div[data-testid="stVerticalBlockBorderWrapper"] > div,
        div[data-testid="stExpander"] details {{
            background-color: transparent !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

# Ajusta el nombre del archivo si la subiste como fondo.png
aplicar_fondo("fondo.jpeg", opacidad=0.18)

def aplicar_fondo_sidebar(ruta_imagen: str = "fondo_sidebar.jpg", opacidad_oscura: float = 0.75):
    archivo = Path(__file__).resolve().parent / ruta_imagen
    if not archivo.exists():
        return
    ext = archivo.suffix.lower().lstrip(".")
    mime = "jpeg" if ext in ("jpg", "jpeg") else "png"
    b64 = base64.b64encode(archivo.read_bytes()).decode("utf-8")

    st.markdown(
        f"""
        <style>
        section[data-testid="stSidebar"] {{
            background-image: linear-gradient(
                rgba(11, 16, 32, {opacidad_oscura}),
                rgba(11, 16, 32, {opacidad_oscura})
            ), url("data:image/{mime};base64,{b64}");
            background-size: cover;
            background-position: center;
            background-repeat: no-repeat;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

aplicar_fondo_sidebar("fondo_sidebar.jpeg", opacidad_oscura=0.75)

# Bloquea visualmente la selección de texto, el cursor y el espacio del iframe oculto
st.markdown(
    """
    <style>
    div[data-baseweb="select"] input {
        caret-color: transparent !important;
        user-select: none !important;
        -webkit-user-select: none !important;
        pointer-events: none !important;
        cursor: pointer !important;
    }
    div[data-baseweb="select"] input::selection {
        background: transparent !important;
    }
    div[data-testid="stElementContainer"]:has(iframe[height="0"]),
    div.element-container:has(iframe[height="0"]) {
        position: absolute !important;
        width: 0 !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        pointer-events: none !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Impide escribir en los selectbox (PC) y evita que se abra el teclado (móvil)
components.html(
    """
    <script>
    const doc = window.parent.document;

    function bloquearSelects() {
        doc.querySelectorAll('div[data-baseweb="select"] input').forEach((input) => {
            if (!input.hasAttribute('readonly')) {
                input.setAttribute('readonly', 'true');
                input.setAttribute('inputmode', 'none');
            }
        });
    }

    bloquearSelects();

    if (!window.parent.__soloqSelectObserver) {
        const observer = new MutationObserver(() => bloquearSelects());
        observer.observe(doc.body, { childList: true, subtree: true });
        window.parent.__soloqSelectObserver = observer;
    }
    </script>
    """,
    height=0,
)

pg = st.navigation(
    [
        st.Page("views/inicio.py", title="Inicio", icon="🏠", default=True),
        st.Page("views/inscribirse.py", title="Inscribirse", icon="📝"),
        st.Page("views/ranking.py", title="Ranking", icon="🏆"),
        st.Page("views/premios.py", title="Premios", icon="🏅"),
        st.Page("views/overlay.py", title="Overlay OBS", icon="🎥"),
        st.Page("views/mi_perfil.py", title="Mi Perfil", icon="👤"),
        st.Page("views/bases.py", title="Bases", icon="📜"),
    ]
)

pg.run()
