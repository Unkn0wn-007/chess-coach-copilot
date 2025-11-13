from openai import OpenAI

def explain_move(openai_key, move, eval_data, fen, student_level):
    client = OpenAI(api_key=openai_key)
    cp = eval_data.get("value") if eval_data else "0"
    prompt = f"""
    The engine recommends {move} in position {fen} (evaluation {cp} centipawns).
    Explain why this move is strategically strong for a student rated around {student_level}.
    Be concise and coach-like.
    """
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.5,
    )
    return response.choices[0].message.content.strip()
