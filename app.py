import base64
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="SoloQ Challenge USS 2027",
    page_icon="logo.png",
    layout="wide",
)


def aplicar_fondo_y_estilos(ruta_imagen: str = "fondo.jpeg", opacidad: float = 0.20):
    archivo = Path(__file__).resolve().parent / ruta_imagen
    if archivo.exists():
        b64 = base64.b64encode(archivo.read_bytes()).decode("utf-8")
        bg_div = '<div class="soloq-bg-layer"></div>'
        bg_css = f"""
        .soloq-bg-layer {{
            position: fixed;
            inset: 0;
            background-image: url("data:image/jpeg;base64,{b64}");
            background-size: cover;
            background-position: center top;
            background-repeat: no-repeat;
            opacity: {opacidad};
            filter: blur(1.5px);
            pointer-events: none;
            z-index: 0;
        }}
        """
    else:
        bg_div = ""
        bg_css = ""

    st.markdown(
        f"""
        {bg_div}
        <style>
        /* Fondo base oscuro y contenedores transparentes */
        html, body, .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stAppViewContainer"] > .main,
        section[data-testid="stMain"],
        [data-testid="stMainBlockContainer"],
        [data-testid="stHeader"] {{
            background: transparent !important;
        }}

        .stApp {{
            background-color: #0b1020 !important;
        }}

        section[data-testid="stSidebar"] {{
            background-color: rgba(11, 16, 32, 0.90) !important;
        }}

        {bg_css}

        /* Mantiene todo el contenido nítido por encima del fondo */
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        [data-testid="stHeader"] {{
            position: relative;
            z-index: 1;
        }}

        /* Botones principales: celeste sobrio estilo O'Higgins con letras blancas */
        button[kind="primary"],
        button[data-testid="baseButton-primary"],
        div[data-testid="stFormSubmitButton"] > button {{
            background-color: #0284c7 !important;
            border: 1px solid #38bdf8 !important;
            color: #ffffff !important;
            font-weight: 600 !important;
            border-radius: 8px !important;
            transition: background-color 0.2s ease, border-color 0.2s ease !important;
        }}

        button[kind="primary"]:hover,
        button[data-testid="baseButton-primary"]:hover,
        div[data-testid="stFormSubmitButton"] > button:hover {{
            background-color: #0369a1 !important;
            border-color: #7dd3fc !important;
            color: #ffffff !important;
        }}

        /* Botones secundarios */
        button[kind="secondary"],
        button[data-testid="baseButton-secondary"] {{
            background-color: rgba(15, 23, 42, 0.75) !important;
            border: 1px solid rgba(56, 189, 248, 0.45) !important;
            color: #e2e8f0 !important;
            border-radius: 8px !important;
        }}

        button[kind="secondary"]:hover,
        button[data-testid="baseButton-secondary"]:hover {{
            border-color: #38bdf8 !important;
            color: #ffffff !important;
        }}

        /* Bloquea visualmente la selección de texto, el cursor y el espacio del iframe oculto */
        div[data-baseweb="select"] input {{
            caret-color: transparent !important;
            user-select: none !important;
            -webkit-user-select: none !important;
            pointer-events: none !important;
            cursor: pointer !important;
        }}
        div[data-baseweb="select"] input::selection {{
            background: transparent !important;
        }}
        div[data-testid="stElementContainer"]:has(iframe[height="0"]),
        div.element-container:has(iframe[height="0"]) {{
            position: absolute !important;
            width: 0 !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: hidden !important;
            pointer-events: none !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


aplicar_fondo_y_estilos("fondo.jpeg", opacidad=0.20)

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
