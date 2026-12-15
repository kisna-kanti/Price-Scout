# Setup

## Requirements
- Python 3.10 or later
- A Google AI Studio API key

## Steps
1. Create and start a virtual environment:
   ```
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   ```
2. Install the packages:
   ```
   pip install playwright google-genai
   playwright install chromium
   ```
3. Set the API key:
   ```
   export GEMINI_API_KEY="your-key-here"    # Windows (PowerShell): $env:GEMINI_API_KEY="your-key-here"
   ```
4. Do a test. Open a page with Playwright and print its title.

## Notes
- Do not commit the API key to version control.
- Add `.venv/` and `logs/` to `.gitignore`.
