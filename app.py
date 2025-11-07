# app.py
# A lightweight Streamlit web app that assists chess coaches with:
# 1) Personal notes search (upload .txt/.md/.pdf) with semantic-ish keyword search
# 2) Opening Explorer lookup via Lichess Opening Explorer API (/masters and /lichess)
# 3) Quick-practical tips generation (rule-based) + optional LLM if OPENAI_API_KEY provided
# 4) Board visualization from FEN/PGN using python-chess SVG
#
# Run:  streamlit run app.py
# Python: 3.10+
#
# Requirements (put these in requirements.txt):
# streamlit
# requests
# python-chess
# pypdf
# scikit-learn
# numpy
# (optional) openai>=1.0.0
#
# NOTE: Internet lookup uses Lichess public Opening Explorer (explorer.lichess.ovh).
# Docs: https://lichess.org/api#tag/Opening-Explorer

import io
import os
import re
import json
import time
import base64
import textwrap
import requests
import streamlit as st
import numpy as np
from typing import List, Dict, Tuple, Optional

import chess
import chess.pgn
import chess.svg

from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# -----------------------------
# Utilities
# -----------------------------
LICHESS_EXPLORER_BASE = "https://explorer.lichess.ovh"

@st.cache_data(show_spinner=False)
def extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    texts = []
    for page in reader.pages:
        try:
            texts.append(page.extract_text() or "")
        except Exception:
            pass
    return "\n\n".join(texts)

@st.cache_data(show_spinner=False)
def build_tfidf_index(docs: List[str]):
    vectorizer = TfidfVectorizer(stop_words="english")
    X = vectorizer.fit_transform(docs)
    return vectorizer, X

def top_k_similar(query: str, vectorizer, X, docs: List[str], k: int = 5):
    if not query.strip():
        return []
    qv = vectorizer.transform([query])
    sims = cosine_similarity(qv, X).ravel()
    idx = np.argsort(-sims)[:k]
    return [(int(i), float(sims[i]), docs[int(i)]) for i in idx]

def fen_from_moves(moves_san: str) -> Optional[str]:
    """Take a SAN string like '1.e4 e5 2.Nf3 Nc6 3.Bb5' or simple 'e4 e5 Nf3 Nc6' and return final FEN."""
    board = chess.Board()
    tokens = re.split(r"\s+", moves_san.strip())
    # Strip move numbers and ellipses
    clean = [t for t in tokens if not re.match(r"^\d+\.*$|^\d+\.\.{3}$", t)]
    try:
        for san in clean:
            if not san:
                continue
            # allow SAN or UCI
            if re.fullmatch(r"[a-h][1-8][a-h][1-8][qrbn]?", san):
                move = chess.Move.from_uci(san)
            else:
                move = board.parse_san(san)
            if move not in board.legal_moves:
                # If SAN parsing created illegal move, parse as UCI
                if isinstance(move, chess.Move) and move in board.legal_moves:
                    pass
            board.push(move)
        return board.fen()
    except Exception:
        return None

@st.cache_data(show_spinner=False)
def fetch_lichess_explorer(endpoint: str, params: Dict) -> Dict:
    """Call Lichess Opening Explorer endpoints: /masters, /lichess, /player"""
    url = f"{LICHESS_EXPLORER_BASE}/{endpoint.lstrip('/')}"
    r = requests.get(url, params=params, timeout=10)
    r.raise_for_status()
    return r.json()

def render_board_svg(board: chess.Board, lastmove: Optional[chess.Move] = None) -> None:
    svg = chess.svg.board(board=board, lastmove=lastmove, coordinates=True)
    b64 = base64.b64encode(svg.encode("utf-8")).decode("utf-8")
    st.markdown(
        f"""
        <div style='display:flex;justify-content:center;'>
          <img src='data:image/svg+xml;base64,{b64}' width='420'>
        </div>
        """,
        unsafe_allow_html=True,
    )

# -----------------------------
# Sidebar
# -----------------------------
st.set_page_config(page_title="Chess Coach Copilot", page_icon="♟️", layout="wide")

st.sidebar.title("♟️ Chess Coach Copilot")
st.sidebar.caption("Assistant for lessons: notes, openings lookup, quick tips.")

with st.sidebar.expander("Settings", expanded=True):
    use_masters = st.toggle("Use Masters DB (Opening Explorer)", value=True)
    use_lichess = st.toggle("Use Lichess DB (by rating/speed)", value=False)
    speeds = st.multiselect("Speeds (Lichess)", ["bullet","blitz","rapid","classical"], default=["blitz","rapid","classical"])    
    ratings = st.multiselect("Ratings buckets (Lichess)", ["0","1000","1200","1400","1600","1800","2000","2200","2500"], default=["1600","1800","2000","2200"])    
    openai_api_key = st.text_input("Optional: OPENAI_API_KEY (for richer tips)", type="password")

# -----------------------------
# Tabs
# -----------------------------
TAB1, TAB2, TAB3, TAB4 = st.tabs(["📓 Prep Notes", "🧭 Opening Explorer", "💡 Coach Tips", "🧪 Board / PGN"])

# -----------------------------
# Tab 1: Prep Notes (Upload & search)
# -----------------------------
with TAB1:
    st.subheader("Prep Notes: upload your lesson material and search it fast")
    st.write("Upload .txt / .md / .pdf (PGN coming via Tab 4). We'll index locally for quick retrieval during class.")

    uploaded = st.file_uploader("Upload files", type=["txt","md","pdf"], accept_multiple_files=True)

    if uploaded:
        docs = []
        names = []
        for f in uploaded:
            names.append(f.name)
            if f.type == "application/pdf" or f.name.lower().endswith(".pdf"):
                text = extract_text_from_pdf(f.read())
            else:
                text = f.read().decode("utf-8", errors="ignore")
            # Normalize whitespace
            text = re.sub(r"\s+", " ", text).strip()
            docs.append(text)
        st.success(f"Loaded {len(docs)} file(s). Building index…")
        vectorizer, X = build_tfidf_index(docs)
        st.session_state["notes_index"] = (vectorizer, X, docs, names)

    q = st.text_input("Search your notes (keywords or short phrase)")
    if q and "notes_index" in st.session_state:
        vectorizer, X, docs, names = st.session_state["notes_index"]
        results = top_k_similar(q, vectorizer, X, docs, k=5)
        st.write("### Top matches")
        for i, score, chunk in results:
            with st.expander(f"{names[i]} — similarity {score:.2f}"):
                st.write(textwrap.fill(chunk[:2000], 100))
    elif q:
        st.info("Upload notes first to enable search.")

# -----------------------------
# Tab 2: Opening Explorer
# -----------------------------
with TAB2:
    st.subheader("Opening Explorer lookup (Lichess)")
    st.caption("Enter moves (SAN like 'e4 e5 Nf3 Nc6' or full '1.e4 e5 2.Nf3 Nc6'). We'll query Masters and/or Lichess DB.")

    moves_input = st.text_input("Moves (SAN/notation)", value="e4 e5 Nf3 Nc6")
    col_a, col_b = st.columns([1,1])

    with col_a:
        if st.button("Compute FEN & Show Board", use_container_width=True):
            fen = fen_from_moves(moves_input)
            if not fen:
                st.error("Couldn't parse moves. Try simple SAN like 'e4 e5 Nf3 Nc6'.")
            else:
                board = chess.Board(fen)
                render_board_svg(board)
                st.code(fen, language="text")
                st.session_state["last_fen"] = fen

    with col_b:
        if st.button("Query Opening Explorer", use_container_width=True):
            fen = st.session_state.get("last_fen") or fen_from_moves(moves_input)
            if not fen:
                st.error("Couldn't parse moves — no FEN to query.")
            else:
                cols = st.columns(1)
                with st.spinner("Contacting Lichess Explorer…"):
                    blocks = []
                    if use_masters:
                        try:
                            data_m = fetch_lichess_explorer("/masters", {"fen": fen})
                            blocks.append(("Masters DB", data_m))
                        except Exception as e:
                            st.warning(f"Masters query failed: {e}")
                    if use_lichess:
                        try:
                            data_l = fetch_lichess_explorer("/lichess", {
                                "fen": fen,
                                "speeds": ",".join(speeds) if speeds else None,
                                "ratings": ",".join(ratings) if ratings else None,
                                "topGames": 0,
                            })
                            blocks.append(("Lichess DB", data_l))
                        except Exception as e:
                            st.warning(f"Lichess query failed: {e}")

                for title, data in blocks:
                    st.write(f"### {title}")
                    # Show top reply moves with stats if present
                    moves = data.get("moves", [])
                    if not moves:
                        st.info("No moves found for this position.")
                        continue
                    for m in moves[:12]:
                        san = m.get("san") or m.get("uci")
                        white = m.get("white", 0)
                        draws = m.get("draws", 0)
                        black = m.get("black", 0)
                        total = max(1, white + draws + black)
                        w = 100.0 * white/total
                        d = 100.0 * draws/total
                        b = 100.0 * black/total
                        st.write(f"**{san}** — {total} games  |  W {w:.1f}%  D {d:.1f}%  B {b:.1f}%")

# -----------------------------
# Tab 3: Coach Tips
# -----------------------------
with TAB3:
    st.subheader("Quick practical tips")
    st.caption("Get quick reminders tailored by time control, level, and phase. Optional LLM if API key is set.")
    col1, col2, col3 = st.columns(3)
    with col1:
        time_control = st.selectbox("Time control", ["bullet","blitz","rapid","classical"], index=2)
    with col2:
        level = st.selectbox("Typical student level", ["U1000","1000-1400","1400-1800","1800-2200","2200+"], index=1)
    with col3:
        phase = st.selectbox("Phase", ["opening","middlegame","endgame"])    

    def rules_based_tips(tc, lvl, ph):
        tips = []
        if ph == "opening":
            tips += [
                "Control the center with pawns (e4/d4) or pieces; develop knights before bishops.",
                "Castle early; connect rooks by move 12–15.",
                "Don't hunt pawns—complete development first.",
            ]
            if lvl in ("U1000","1000-1400"):
                tips += ["Avoid moving the same piece twice without reason.", "No early queen adventures—tempo matters!"]
        if ph == "middlegame":
            tips += ["Identify the worst placed piece and improve it.", "Create threats aligned with your plan, not random tactics."]
            if tc in ("bullet","blitz"):
                tips += ["Favor simple, safe plans over long calculations.", "Use premoves only in forced recaptures."]
        if ph == "endgame":
            tips += ["Activate the king; passed pawns must be pushed (safely).", "Rook behind passed pawns—yours or theirs."]
            if lvl in ("1000-1400","1400-1800"):
                tips += ["Basic mates: KQ vs K, KR vs K, KBB vs K. Drill them."]
        return tips

    base_tips = rules_based_tips(time_control, level, phase)
    if not openai_api_key:
        st.write("### Tips")
        for t in base_tips:
            st.write(f"• {t}")
    else:
        try:
            # Optional: enhance tips with an LLM (OpenAI). Minimal inline call to avoid extra deps.
            from openai import OpenAI
            client = OpenAI(api_key=openai_api_key)
            prompt = (
                "You are a concise chess coach. Combine these baseline tips with 3 additional, specific cues "
                f"for {time_control}, level {level}, phase {phase}. Bullet list, 8 items max.\nBaseline: "
                + " | ".join(base_tips)
            )
            with st.spinner("Asking LLM for refinements…"):
                resp = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role":"user","content":prompt}],
                    temperature=0.4,
                )
            enhanced = resp.choices[0].message.content.strip()
            st.write("### Tips")
            st.write(enhanced)
        except Exception as e:
            st.warning(f"LLM enhancement failed, falling back to rule-based. ({e})")
            for t in base_tips:
                st.write(f"• {t}")

# -----------------------------
# Tab 4: Board / PGN tools
# -----------------------------
with TAB4:
    st.subheader("Load a PGN and step through moves")
    pgn_file = st.file_uploader("Upload PGN", type=["pgn"], accept_multiple_files=False, key="pgn")
    if pgn_file:
        try:
            game = chess.pgn.read_game(io.StringIO(pgn_file.read().decode("utf-8", errors="ignore")))
            board = game.board()
            move_list = list(game.mainline_moves())
            idx = st.number_input("Move index", 0, len(move_list), 0, 1)
            for i, mv in enumerate(move_list[:idx]):
                board.push(mv)
            render_board_svg(board, lastmove=move_list[idx-1] if idx>0 else None)
            if game.headers:
                white = game.headers.get("White","?")
                black = game.headers.get("Black","?")
                result = game.headers.get("Result","?")
                st.caption(f"{white} vs {black} — {result}")
        except Exception as e:
            st.error(f"PGN parse failed: {e}")

# -----------------------------
# Footer
# -----------------------------
st.markdown(
    """
    <hr/>
    <p style='font-size:0.9em;opacity:0.8;'>
    Data sources: Lichess Opening Explorer (masters & lichess DB). Board rendering via python-chess.
    </p>
    """,
    unsafe_allow_html=True,
)
