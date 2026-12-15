"""Milestone 1 check: list Flash models, then make one Gemini call and print the reply."""
import os

from google import genai

from config import MODEL_NAME


def list_flash_models(client: genai.Client) -> list[str]:
    """Return the names of models that contain 'flash' and can generate content."""
    names = []
    for m in client.models.list():
        if "flash" in m.name and "generateContent" in (m.supported_actions or []):
            names.append(m.name)
    return names


def ask(client: genai.Client, prompt: str) -> str:
    """Send one prompt to MODEL_NAME and return the reply text, or an error text."""
    try:
        response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
        return response.text or "(empty reply)"
    except Exception as e:
        return f"ERROR: {e}"


if __name__ == "__main__":
    if not os.environ.get("GEMINI_API_KEY"):
        raise SystemExit("Set the GEMINI_API_KEY environment variable first.")
    client = genai.Client()  # reads GEMINI_API_KEY from the environment
    print("Flash models your key can use:")
    for name in list_flash_models(client):
        print(" ", name)
    print(f"\nAsking {MODEL_NAME}...")
    print(ask(client, "Say hello in one short sentence."))
