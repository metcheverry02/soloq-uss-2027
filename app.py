import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="SoloQ Challenge USS 2027",
    page_icon="logo.png",
    layout="wide",
)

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
