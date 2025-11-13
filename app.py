import streamlit as st
import pandas as pd
import requests
import chess
import chess.svg
import streamlit.components.v1 as components
from openai import OpenAI
from utils.db_utils import (
    init_db, add_student, get_students, delete_student,
    add_repertoire, get_repertoires, delete_repertoire
)
from utils.engine_utils import analyze_fen
from utils.ai_utils import explain_move

# -----------------------------
# 🧭 App Configuration
# -----------------------------
st.set_page_config(page_title="Chess Coach Copilot", page_icon="♟️", layout="wide")

st.sidebar.title("♟️ Chess Coach Copilot — AI Coach")
st.sidebar.markdown("Smart chess assistant for coaches and players.")
openai_api_key = st.sidebar.text_input("🔑 OpenAI API Key (optional)", type="password")

# -----------------------------
# 🧱 Main Tabs
# -----------------------------
TAB1, TAB2, TAB3, TAB4, TAB5, TAB6, TAB7 = st.tabs([
    "📓 Prep Notes",
    "🧭 Opening Explorer",
    "💡 Coach Tips",
    "🧪 Board / PGN",
    "🧍 Students & Repertoires",
    "📖 AI Lesson Planner",
    "📘 About"
])


# =====================================================
# 🧩 TAB 1: Prep Notes (Phase 1)
# =====================================================
with TAB1:
    st.header("📓 Opening / Preparation Notes")
    uploaded_file = st.file_uploader("Upload a text file or PGN with notes", type=["txt", "pgn"])
    if uploaded_file:
        content = uploaded_file.read().decode("utf-8")
        st.text_area("Your Notes", content, height=300)

    st.markdown("Save notes for your prep, upload future games, or annotate lines.")

# =====================================================
# 🧭 TAB 2: Opening Explorer (Phase 1)
# =====================================================
with TAB2:
    st.header("🧭 Opening Explorer (Lichess DB)")
    st.markdown("Query real master games to explore the best moves in any opening.")
    fen_input = st.text_input("Enter FEN or starting move (e.g., e4 e5 Nf3 Nc6 Bb5)")
    if st.button("🔍 Query Lichess Opening Explorer"):
        if fen_input.strip():
            url = f"https://explorer.lichess.ovh/master?fen={fen_input}"
            try:
                data = requests.get(url).json()
                st.subheader("Masters DB")
                for move in data.get("moves", []):
                    st.write(f"**{move['san']}** — {move['white']} wins | {move['draws']} draws | {move['black']} losses")
            except Exception as e:
                st.error("Error fetching data from Lichess. Check your input.")
        else:
            st.warning("Enter a valid move or FEN.")

# =====================================================
# 💡 TAB 3: Coach Tips (Phase 1 AI)
# =====================================================
with TAB3:
    st.header("💡 AI Coaching Tips Generator")
    st.markdown("Get position- and rating-specific training suggestions.")

    time_control = st.selectbox("Time Control", ["Blitz", "Rapid", "Classical"])
    rating_band = st.selectbox("Player Rating Range", ["<1000", "1000–1500", "1500–2000", "2000+"])
    phase = st.selectbox("Game Phase", ["Opening", "Middlegame", "Endgame"])

    if st.button("🧠 Generate Tips"):
        base_tips = {
            "Opening": ["Develop pieces early", "Control the center", "Castle early"],
            "Middlegame": ["Find your worst piece and improve it", "Look for tactics", "Create weaknesses in opponent's camp"],
            "Endgame": ["Activate your king", "Push passed pawns", "Simplify when ahead"]
        }[phase]

        tips = "\n".join(f"• {tip}" for tip in base_tips)
        st.markdown(f"### 📋 Baseline Tips for {phase}")
        st.write(tips)

        if openai_api_key:
            client = OpenAI(api_key=openai_api_key)
            prompt = (
                f"You are a concise chess coach. Give 3 practical tips for a {rating_band} player "
                f"playing a {time_control} {phase}. Base ideas: {', '.join(base_tips)}"
            )
            try:
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.5,
                )
                st.markdown("### 💬 AI-Enhanced Coaching Tips")
                st.info(response.choices[0].message.content.strip())
            except Exception as e:
                st.error(f"API error: {e}")
        else:
            st.warning("Enter your OpenAI key in the sidebar to enhance with AI tips.")

# =====================================================
# 🧪 TAB 4: Board / PGN Viewer (Phase 1)
# =====================================================
with TAB4:
    st.header("🧪 Chessboard & FEN Viewer")
    fen = st.text_input("Enter FEN to display a position", value="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1")
    try:
        board = chess.Board(fen)
        st.write("### Current Position:")
        components.html(chess.svg.board(board), height=350)
    except Exception:
        st.error("Invalid FEN format.")

# =====================================================
# 🧍 TAB 5: Students & Repertoires (Phase 2)
# =====================================================
with TAB5:
    st.header("🎓 Student Profiles and Openings")
    init_db()

    # --- Add new student
    with st.expander("➕ Add New Student", expanded=False):
        with st.form("add_student_form"):
            name = st.text_input("Full Name")
            rating = st.number_input("Rating", min_value=0, max_value=3000, step=50)
            focus = st.text_input("Focus Area (e.g., Openings, Endgames)")
            goals = st.text_area("Goals / Notes")
            submitted = st.form_submit_button("Add Student")
            if submitted and name.strip():
                add_student(name, rating, focus, goals)
                st.success(f"✅ Added {name}")
                st.rerun()

    st.divider()
    st.markdown("### 🧾 Existing Students")

    students = get_students()
    if not students:
        st.info("No students yet. Add one above.")
    else:
        for sid, name, rating, focus, goals, created in students:
            with st.expander(f"🎓 {name} | Rating: {rating or 'Unrated'}", expanded=False):
                st.markdown(f"**🧩 Focus Area:** {focus or '—'}")
                st.markdown(f"**🎯 Goals:** {goals or '—'}")
                st.caption(f"🕒 Added on {created}")

                # Add repertoire
                with st.form(f"add_rep_{sid}"):
                    st.markdown("##### ➕ Add Opening / Repertoire")
                    rname = st.text_input("Opening Name", key=f"name_{sid}")
                    fen = st.text_input("FEN Position", key=f"fen_{sid}")
                    notes = st.text_area("Notes", key=f"notes_{sid}", placeholder="Coaching notes or ideas...")
                    addrep = st.form_submit_button("💾 Save Opening")
                    if addrep and rname.strip() and fen.strip():
                        add_repertoire(sid, rname, fen, notes)
                        st.success(f"✅ Added {rname} for {name}")
                        st.rerun()

                # Display saved repertoires
                repertoires = get_repertoires(sid)
                if repertoires:
                    st.markdown("#### 📘 Repertoires")
                    for rid, rname, fen, notes, created in repertoires:
                        st.markdown(f"**♟️ {rname}** — *{created}*")
                        st.caption(f"FEN: `{fen}`")
                        if notes:
                            st.write(notes)
                        try:
                            board = chess.Board(fen)
                            svg = chess.svg.board(board)
                            components.html(svg, height=350)
                        except Exception:
                            st.error("Invalid FEN.")

                        # --- AI Analyze button
                        if st.button(f"🔍 Analyze {rname}", key=f"analyze_{rid}"):
                            st.info("Analyzing position...")
                            best_move, eval_data = analyze_fen(fen)
                            if not best_move:
                                st.error("Engine failed.")
                            else:
                                st.success(f"**Best Move:** {best_move}")
                                st.caption(f"**Evaluation:** {eval_data}")
                                if openai_api_key:
                                    explanation = explain_move(openai_api_key, best_move, eval_data, fen, rating or 1500)
                                    st.info(explanation)
                                else:
                                    st.warning("Enter API key to enable AI explanation.")

                        if st.button(f"🗑️ Delete {rname}", key=f"delrep_{rid}"):
                            delete_repertoire(rid)
                            st.warning(f"Deleted {rname}")
                            st.rerun()
                else:
                    st.info("No openings saved yet.")

                if st.button(f"🗑️ Delete Student {name}", key=f"delstudent_{sid}"):
                    delete_student(sid)
                    st.warning(f"Deleted {name}")
                    st.rerun()

# =====================================================
# 📘 TAB 6: About
# =====================================================
with TAB6:
    st.markdown("""
    ## ♟️ Chess Coach Copilot  
    - **Phase 1:** Openings, Tips, and Board Analysis  
    - **Phase 2:** Students, Repertoires, and AI Integration  
    - **Phase 3:** Semantic Search & Lesson Generator (coming soon)

    🧠 Powered by:
    - [Streamlit](https://streamlit.io)
    - [Stockfish](https://stockfishchess.org)
    - [OpenAI GPT-4o](https://openai.com)
    - [Lichess Database](https://lichess.org)
    """)
    
    
# =====================================================
# 📖 TAB 7: AI Lesson Planner
# =====================================================
with TAB7:
    st.header("📖 AI Lesson Planner")
    st.markdown("Generate structured lesson plans for any student using AI insights.")

    init_db()
    students = get_students()

    if not students:
        st.info("No students available yet. Add them under 'Students & Repertoires'.")
    else:
        # Student selector
        selected_name = st.selectbox(
            "Select a student to generate a lesson plan:",
            [s[1] for s in students],
        )

        if selected_name:
            # Pull data for selected student
            student = next(s for s in students if s[1] == selected_name)
            sid, name, rating, focus, goals, created = student
            reps = get_repertoires(sid)

            # Display context summary
            st.markdown(f"### 🧍 {name} (Rating: {rating or 'Unrated'})")
            st.markdown(f"**Focus Area:** {focus or '—'}")
            st.markdown(f"**Goals:** {goals or '—'}")
            st.markdown(f"**Repertoires Saved:** {len(reps)}")

            # Generate plan button
            if st.button("🧠 Generate Lesson Plan"):
                if not openai_api_key:
                    st.warning("Enter your OpenAI API key in the sidebar first.")
                else:
                    try:
                        client = OpenAI(api_key=openai_api_key)
                        openings_summary = ", ".join([r[1] for r in reps]) if reps else "No repertoires yet"
                        prompt = f"""
                        You are a professional chess coach.
                        Create a 30-minute personalized training plan for the student:
                        - Name: {name}
                        - Rating: {rating or 'Unrated'}
                        - Focus area: {focus or 'General improvement'}
                        - Goals: {goals or 'None provided'}
                        - Repertoires: {openings_summary}

                        Structure it into sections:
                        1. Warm-up (tactics, puzzles)
                        2. Core Study (explanation or theme)
                        3. Practice (positions or drills)
                        4. Feedback & Reflection
                        Keep it motivational, concise, and actionable.
                        """

                        response = client.chat.completions.create(
                            model="gpt-4o-mini",
                            messages=[{"role": "user", "content": prompt}],
                            temperature=0.6,
                        )
                        plan = response.choices[0].message.content.strip()
                        st.success(f"### 📚 Lesson Plan for {name}")
                        st.markdown(plan)
                    except Exception as e:
                        st.error(f"API Error: {e}")
