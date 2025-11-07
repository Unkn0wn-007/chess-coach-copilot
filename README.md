♟️ Chess Coach Copilot



An AI-assisted web app for chess coaches — search lesson notes, explore openings, and generate coaching tips.



🚀 Overview



Chess Coach Copilot is a Streamlit-based web app that helps chess coaches during lessons.

It integrates Lichess Opening Explorer, AI-powered tips, and smart note search in one interface.



✨ Features (Phase 1)

📓 Lesson Notes Search



Upload .pdf, .txt, or .md lesson notes



Perform fast TF-IDF-based keyword search



🧭 Opening Explorer



Query Lichess Opening Explorer (Masters DB / Lichess DB)



Enter SAN moves like 1.e4 e5 2.Nf3 Nc6



Displays:



Total games played



Win/Draw/Loss percentages



(Phase 2 +) Interactive board with hover-preview of next moves



💡 Coaching Tips



Rule-based tips by time control and phase (Opening, Middlegame, Endgame)



Optional GPT-powered refinements using your OPENAI\_API\_KEY



🧪 Board / PGN Viewer



Load any .pgn and step through moves



View FEN position dynamically



🛠️ Tech Stack

Layer	Tools

Frontend	Streamlit

Chess Logic	python-chess

Data Search	Scikit-learn (TFIDF)

File Parsing	PyPDF

APIs	Lichess Opening Explorer API

Optional AI	OpenAI API

