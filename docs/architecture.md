# Architecture

## Technology
- Language: Python
- Browser control: Playwright
- Model: Gemini, through the `google-genai` package (Google AI Studio key)

## Agent loop
1. Send the task and the tool list to the model.
2. The model returns one tool call.
3. The code runs the tool.
4. The code sends the result back to the model.
5. Repeat steps 2 to 4. Stop when the model calls `finish`, or when the step limit is reached.

## Tools
The model can call these tools. The code runs them with Playwright.

| Tool | Action |
|---|---|
| `goto(url)` | Open a page. |
| `read_page()` | Return the visible text and the links of the page. Trim the result to a maximum length. |
| `click(text_or_selector)` | Click one element. |
| `type(selector, text)` | Enter text in a field. |
| `scroll(direction)` | Scroll the page. |
| `finish(results)` | Stop the loop and return the final table data. |

## File structure

```
price_scout/
├── docs/          # project documents
├── logs/          # one log file and screenshots for each run
├── main.py        # entry point, reads the product name
├── agent.py       # the loop and the model calls
├── tools.py       # Playwright tool functions
└── config.py      # model name, step limit, allowed sites
```

## Configuration
Keep these values in `config.py`:
- `MODEL_NAME`
- `MAX_STEPS` (default: 25)
- `ALLOWED_SITES`
- `MAX_PAGE_CHARS`

Read the API key from the `GEMINI_API_KEY` environment variable. Do not write it in the code.
