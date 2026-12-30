import streamlit as st

from services import cargar_leaderboard

st.title("🏅 Premios y Líderes — SoloQ Challenge USS 2027")
st.caption(
    "Actualizado automáticamente según el estado actual del Ranking (Solo/Dúo · LAS). "
    "Los premios son acumulables."
)

try:
    df = cargar_leaderboard()
except Exception as exc:
    print(f"[PREMIOS] Error leyendo Supabase: {exc}")
    st.error("No se pudo cargar la tabla de premios en este momento.")
    st.stop()

if df.empty:
    st.info("Aún no hay jugadores inscritos.")
    st.stop()

# Asegurar que el orden general esté por mayor elo primero
df_general = df.copy()
if {"tier_rank", "div_rank", "lp", "wr_num", "wins"}.issubset(df_general.columns):
    df_general = df_general.sort_values(
        by=["tier_rank", "div_rank", "lp", "wr_num", "wins"],
        ascending=[False, False, False, False, False],
    ).reset_index(drop=True)

top_general = df_general.iloc[0]

df_wins = df_general.sort_values(
    by=["wins", "wr_num", "tier_rank", "div_rank", "lp"],
    ascending=[False, False, False, False, False],
).reset_index(drop=True)
top_wins = df_wins.iloc[0]

df_wr = df_general[df_general["partidas"] >= 100].sort_values(
    by=["wr_num", "partidas", "wins", "tier_rank", "div_rank", "lp"],
    ascending=[False, False, False, False, False, False],
).reset_index(drop=True)

# --- Tracker automático de Pleno Perfecto ---
lider_general_id = top_general["riot_id"]
lider_wins_id = top_wins["riot_id"]
lider_wr_id = df_wr.iloc[0]["riot_id"] if not df_wr.empty else None

sede_lider = df_general[df_general["sede"] == top_general["sede"]].iloc[0]["riot_id"]
carrera_lider = df_general[df_general["career"] == top_general["career"]].iloc[0]["riot_id"]

premios_top_general = 1  # General
if sede_lider == lider_general_id:
    premios_top_general += 1
if carrera_lider == lider_general_id:
    premios_top_general += 1
if lider_wins_id == lider_general_id:
    premios_top_general += 1
if lider_wr_id == lider_general_id:
    premios_top_general += 1

if premios_top_general == 5:
    st.success(
        f"🏆 **¡ALERTA DE PLENO PERFECTO!** **{top_general['full_name']}** "
        f"(`{lider_general_id}`) lidera actualmente las **5 categorías** "
        f"(General, Victorias, WR, Sede y Carrera) y se llevaría el **premio extra**."
    )
elif premios_top_general >= 4:
    faltan = []
    if lider_wins_id != lider_general_id:
        faltan.append("Victorias absolutas")
    if lider_wr_id != lider_general_id:
        faltan.append("Mayor WR (100+ partidas)")
    st.info(
        f"🔥 **{top_general['full_name']}** (`{lider_general_id}`) lleva "
        f"**{premios_top_general}/5 categorías** para el **Pleno Perfecto** "
        f"(solo le falta: {', '.join(faltan)})."
    )

# --- 1. Principales premios individuales ---
c1, c2, c3 = st.columns(3)
with c1:
    with st.container(border=True):
        st.markdown("#### 👑 1er Lugar General")
        st.markdown(f"**{top_general['full_name']}** (`{top_general['riot_id']}`)")
        st.caption(
            f"{top_general['rango']} · {int(top_general['lp'])} LP  \n"
            f"{top_general['sede']} · {top_general['career']}"
        )

with c2:
    with st.container(border=True):
        st.markdown("#### ⚔️ Más Victorias Absolutas")
        st.markdown(f"**{top_wins['full_name']}** (`{top_wins['riot_id']}`)")
        st.caption(
            f"**{int(top_wins['wins'])} victorias** ({top_wins['wr_num']:.1f}% WR)  \n"
            f"{top_wins['sede']} · {top_wins['career']}"
        )

with c3:
    with st.container(border=True):
        st.markdown("#### 📈 Mayor WR General")
        if df_wr.empty:
            st.markdown("**Sin clasificados aún**")
            st.caption("Se requiere un mínimo de **100 partidas** registradas.")
        else:
            top_wr = df_wr.iloc[0]
            st.markdown(f"**{top_wr['full_name']}** (`{top_wr['riot_id']}`)")
            st.caption(
                f"**{top_wr['wr_num']:.1f}% WR** ({int(top_wr['wins'])}V / {int(top_wr['losses'])}D · "
                f"{int(top_wr['partidas'])} partidas)  \n"
                f"{top_wr['sede']} · {top_wr['career']}"
            )

# --- 2. Top 5 de Victorias y Top 5 de Winrate ---
st.divider()
col_wins, col_wr = st.columns(2)

with col_wins:
    st.subheader("⚔️ Top 5 — Victorias Absolutas")
    top5_wins = df_wins.head(5).copy()
    top5_wins.insert(0, "#", range(1, len(top5_wins) + 1))
    st.dataframe(
        top5_wins[["#", "full_name", "riot_id", "wins", "partidas", "wr_num"]],
        hide_index=True,
        use_container_width=True,
        column_config={
            "#": st.column_config.NumberColumn("#", width="small"),
            "full_name": st.column_config.TextColumn("Nombre"),
            "riot_id": st.column_config.TextColumn("Riot ID"),
            "wins": st.column_config.NumberColumn("V", format="%d", width="small"),
            "partidas": st.column_config.NumberColumn("PJ", format="%d", width="small"),
            "wr_num": st.column_config.NumberColumn("Winrate", format="%.1f%%"),
        },
    )

with col_wr:
    st.subheader("📈 Top 5 — Mayor WR (100+ partidas)")
    if df_wr.empty:
        st.info("Aún nadie alcanza el mínimo de **100 partidas** registradas.")
    else:
        top5_wr = df_wr.head(5).copy()
        top5_wr.insert(0, "#", range(1, len(top5_wr) + 1))
        st.dataframe(
            top5_wr[["#", "full_name", "riot_id", "wr_num", "wins", "losses", "partidas"]],
            hide_index=True,
            use_container_width=True,
            column_config={
                "#": st.column_config.NumberColumn("#", width="small"),
                "full_name": st.column_config.TextColumn("Nombre"),
                "riot_id": st.column_config.TextColumn("Riot ID"),
                "wr_num": st.column_config.NumberColumn("Winrate", format="%.1f%%"),
                "wins": st.column_config.NumberColumn("V", format="%d", width="small"),
                "losses": st.column_config.NumberColumn("D", format="%d", width="small"),
                "partidas": st.column_config.NumberColumn("PJ", format="%d", width="small"),
            },
        )

# --- 3. 1er lugar por cada Sede ---
st.divider()
st.subheader("🏛️ 1er Lugar por Sede")
df_sedes = df_general.drop_duplicates(subset=["sede"], keep="first").sort_values("sede")
st.dataframe(
    df_sedes[["sede", "full_name", "riot_id", "career", "rango", "lp", "wins", "wr_num"]],
    hide_index=True,
    use_container_width=True,
    column_config={
        "sede": st.column_config.TextColumn("Sede"),
        "full_name": st.column_config.TextColumn("Nombre"),
        "riot_id": st.column_config.TextColumn("Riot ID"),
        "career": st.column_config.TextColumn("Carrera"),
        "rango": st.column_config.TextColumn("Rango SoloQ"),
        "lp": st.column_config.NumberColumn("LP", format="%d"),
        "wins": st.column_config.NumberColumn("V", format="%d", width="small"),
        "wr_num": st.column_config.NumberColumn("Winrate", format="%.1f%%"),
    },
)

# --- 4. 1er lugar por cada Carrera (general, sin filtro de sede) ---
st.subheader("🎓 1er Lugar por Carrera (General)")
df_carreras = df_general.drop_duplicates(subset=["career"], keep="first").sort_values("career")
st.dataframe(
    df_carreras[["career", "full_name", "riot_id", "sede", "rango", "lp", "wins", "wr_num"]],
    hide_index=True,
    use_container_width=True,
    column_config={
        "career": st.column_config.TextColumn("Carrera"),
        "full_name": st.column_config.TextColumn("Nombre"),
        "riot_id": st.column_config.TextColumn("Riot ID"),
        "sede": st.column_config.TextColumn("Sede"),
        "rango": st.column_config.TextColumn("Rango SoloQ"),
        "lp": st.column_config.NumberColumn("LP", format="%d"),
        "wins": st.column_config.NumberColumn("V", format="%d", width="small"),
        "wr_num": st.column_config.NumberColumn("Winrate", format="%.1f%%"),
    },
)

st.caption(
    "Solo se muestran sedes y carreras que ya cuentan con al menos 1 estudiante inscrito. "
    "Una misma persona puede ganar más de una categoría; si logra el pleno total "
    "(General, Victorias, WR, Sede y Carrera), recibirá un premio extra."
)
