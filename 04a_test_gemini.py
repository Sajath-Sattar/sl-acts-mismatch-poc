"""Script 04a: check that the Gemini API key works, and find which models are free for you.
The key is read from the GEMINI_API_KEY setting on your laptop (never put it in code)."""
from google import genai

client = genai.Client()   # finds GEMINI_API_KEY automatically

# Text models to try, best first. Each test uses 1 request of your free quota.
CANDIDATES = [
    "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash",
    "gemini-2.5-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite",
    "gemini-2.5-flash-lite", "gemma-4-31b-it",
]

working = []
for model in CANDIDATES:
    try:
        reply = client.models.generate_content(model=model, contents="Reply with just the word OK.")
        print(f"WORKS    {model}: {reply.text.strip()}")
        working.append(model)
    except Exception as e:
        code = getattr(e, "code", "")
        reason = {403: "not allowed", 404: "not found", 429: "no free quota"}.get(code, str(e)[:80])
        print(f"no       {model}: {reason}")

print("\nFree models you can use:", ", ".join(working) if working else "NONE")
