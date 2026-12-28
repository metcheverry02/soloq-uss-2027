import streamlit as st

st.set_page_config(
    page_title="SoloQ Challenge USS 2027",
    page_icon="🏆",
    layout="wide",
)

pg = st.navigation(
    [
        st.Page("views/inicio.py", title="Inicio", icon="🏠", default=True),
        st.Page("views/inscribirse.py", title="Inscribirse", icon="📝"),
        st.Page("views/ranking.py", title="Ranking", icon="🏆"),
    ]
)

pg.run()
