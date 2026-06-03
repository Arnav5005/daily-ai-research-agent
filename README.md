# Daily AI Research Agent

A local, zero-recurring-cost autonomous research agent that collects recent AI papers, ranks them, summarizes the top 2 with Ollama, and emails a daily brief through Gmail SMTP.

No OpenAI, Anthropic, Gemini, or paid AI APIs are used. All LLM work runs locally through Ollama.

## What It Does

- Checks every day at 07:00 AM Asia/Kolkata.
- If your laptop was off, it catches up when the machine next starts.
- Sends exactly one report per local calendar day.
- Stores reports, deliveries, scores, and sent papers in SQLite.
- Prevents the same paper from being emailed twice.
- Uses Ollama model fallback: `qwen3:8b` -> `gemma3:latest` -> `llama3.3:8b`.

## Data Sources

- arXiv: `cs.AI`, `cs.LG`, `cs.CL`, `cs.CV`, `cs.RO`, `stat.ML`
- Hugging Face Papers RSS
- OpenAI Research RSS
- Anthropic RSS
- Google DeepMind RSS
- Meta AI Research RSS
- NVIDIA Research RSS
- Apple ML Research RSS
- Microsoft Research RSS

The non-arXiv sources are filtered conservatively to avoid marketing posts and press releases. arXiv is the strongest source for exact paper metadata.

## Setup

```bash
git clone https://github.com/Arnav5005/daily-ai-research-agent.git
cd daily-ai-research-agent
python -m venv .venv
.venv\Scripts\activate   # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

On Linux/macOS:

```bash
./setup.sh
```

Edit `.env`:

```bash
EMAIL_ADDRESS=your-gmail-address@gmail.com
EMAIL_PASSWORD=your-gmail-app-password
REPORT_RECIPIENT=rpaper5005@gmail.com
```

For Gmail, use a Gmail App Password, not your regular account password.

## Ollama

Install Ollama from [ollama.com/download](https://ollama.com/download), start it, then pull the preferred model:

```bash
ollama pull qwen3:8b
```

Optional fallback models:

```bash
ollama pull gemma3:latest
ollama pull llama3.3:8b
```

If a configured model is unavailable, the agent automatically tries the next configured model. You can change model names in `.env` with `OLLAMA_MODELS`.

## Run Manually

```bash
python run.py
```

Run only if today's scheduled report is due:

```bash
python run.py --check-due
```

Run lightweight background checks:

```bash
python run.py --daemon
```

## Startup Automation

Windows:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install_windows_startup.ps1
```

This creates a Scheduled Task named `DailyAIResearchAgent` with a daily 7 AM trigger and a logon trigger.

Linux systemd user timer:

```bash
bash scripts/install_linux_systemd.sh
```

The timer uses `Persistent=true`, so a missed 7 AM run executes after the next boot/login.

## Docker

Docker is optional. Ollama should run on the host machine.

```bash
docker compose up --build -d
```

## GitHub Deployment

Create a new repository at:

[https://github.com/new](https://github.com/new)

Recommended repository name:

```text
daily-ai-research-agent
```

Then run:

```bash
git init
git add .
git commit -m "Build local daily AI research agent"
git branch -M main
git remote add origin https://github.com/Arnav5005/daily-ai-research-agent.git
git push -u origin main
```

## Report Format

Subject:

```text
Daily AI Research Brief - YYYY-MM-DD
```

Each paper includes title, authors, publication date, research area, paper/PDF URLs, executive summary, why it matters, technical breakdown, innovations, findings, applications, limitations, difficulty, reading time, and takeaways for AI engineers.

The final section covers industry impact, possible startups, possible products, and engineer notes.

## Tests

```bash
pytest
```

## Cost

Recurring cost: ₹0.

The only external services used are free public paper sources, local Ollama, SQLite, and Gmail SMTP with your own Gmail account.
