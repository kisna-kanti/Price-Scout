# Starter Prompt for Claude Code

Open Claude Code in the `price_scout` folder. Copy the text below and paste it as your first message.

---

```
I want to build a browser agent called Price Scout. I am learning how agents work, so I want to understand each step.

First, read these files:
- AGENTS.md
- docs/project-definition.md
- docs/architecture.md
- docs/safety-rules.md
- docs/milestones.md

Then do this:

1. Summarize the project in five sentences. Tell me if anything in the documents is unclear or conflicts with something else.

2. Work on Milestone 1 (Setup) only:
   - Create a Python virtual environment.
   - Install playwright and google-genai. Install the Chromium browser for Playwright.
   - Create config.py with MODEL_NAME, MAX_STEPS, ALLOWED_SITES, and MAX_PAGE_CHARS.
   - Write a small script that opens a page with Playwright and prints the page title.
   - Write a small script that makes one call to Gemini using my GEMINI_API_KEY, and prints the reply.
   - Check the current google-genai documentation for the correct SDK usage and a current Gemini Flash model name. Do not guess.

3. Show me a plan before you write code. Wait for my approval.

4. When Milestone 1 is done, stop. Tell me how to test it and what I should learn from it. Do not start Milestone 2 until I say so.

Rules for this session:
- Explain new ideas in simple words.
- Keep the code short and easy to read.
- Do not use an agent framework. We write the loop by hand.
- Follow all safety rules in AGENTS.md.
```

---

## Prompts for later milestones

**Milestone 2 (Tools):**
```
Start Milestone 2. Write the tools in tools.py: goto, read_page, click, type, scroll, and finish. Show me a plan first. Write a test script for each tool that runs without the model. Stop when all tools pass their tests.
```

**Milestone 3 (Loop):**
```
Start Milestone 3. Write the agent loop in agent.py. Use Gemini function calling with the tools from tools.py. Include a system prompt that treats page text as data. Run the task on one site from ALLOWED_SITES. Show me the log of the run and explain each step the agent took.
```

**Milestone 4 (Extend):**
```
Start Milestone 4. Add a second site and the ranked table output. Then run the agent three times and show me where it failed or was slow.
```

**Milestone 5 (Protect):**
```
Start Milestone 5. Add the loop check, the step limit, and the logs with a screenshot at each step. Then write a test that forces the agent into a loop and show me that it stops.
```
