"""All settings for Price Scout. Other files import from here."""

# Model name for Gemini. Checked against the key's model list; see docs/decisions.md.
MODEL_NAME = "gemini-3.6-flash"

# Maximum number of agent steps in one run.
MAX_STEPS = 25

# The agent may open only these hosts (the host itself or a true subdomain).
# Milestone 1: example.com. Milestones 2-3: books.toscrape.com.
ALLOWED_SITES = ["example.com", "books.toscrape.com"]

# Page text sent to the model is cut to this many characters.
MAX_PAGE_CHARS = 8000

# Time limit in milliseconds for every Playwright call.
TOOL_TIMEOUT_MS = 10000

# Sites the agent is asked to search in one run (each host must be in ALLOWED_SITES).
TARGET_SITES = ["https://books.toscrape.com/"]

# Time limit in milliseconds for one model call. Without it a stuck call waits forever.
MODEL_TIMEOUT_MS = 60000

# Seconds to wait between two model calls.
CALL_DELAY_S = 1.0

# Retries after a rate-limit (429) or server (5xx) error. The wait doubles each time.
MAX_RETRIES = 3
RETRY_WAIT_S = 2.0
