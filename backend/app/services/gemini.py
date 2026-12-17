from app.core.config import GEMINI_API_KEY, GEMINI_MODEL

def explain(prompt: str):
    """Optional Gemini adapter. It refuses to fabricate when no configured SDK/key exists."""
    if not GEMINI_API_KEY:
        return {"available": False, "provider": "deterministic_fallback", "message": "Set GEMINI_API_KEY to enable advisory explanations."}
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        return {"available": True, "provider": "gemini", "text": genai.GenerativeModel(GEMINI_MODEL).generate_content(prompt).text}
    except Exception as exc:
        return {"available": False, "provider": "deterministic_fallback", "message": f"Gemini unavailable: {type(exc).__name__}"}

