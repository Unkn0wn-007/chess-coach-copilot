from stockfish import Stockfish

def analyze_fen(fen, path="stockfish.exe"):
    try:
        engine = Stockfish(path=path)
        engine.set_fen_position(fen)
        best_move = engine.get_best_move()
        eval_data = engine.get_evaluation()
        return best_move, eval_data
    except Exception as e:
        return None, {"error": str(e)}
