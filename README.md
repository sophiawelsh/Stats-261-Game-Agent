# Web game evaluator

Python 3.10+; local Chromium browser and remote OpenAI API. Only use trusted games you have permission to automate. API usage is billed separately. Each trial starts with a fresh browser context and independent LLM requests; the checkpoint is not sent to the model.

## Windows setup (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
Copy-Item .env.example .env
```

Edit `.env` with your API key and available vision-capable model. Never commit `.env`.

## Configure games

Edit `games.csv` in Excel or a text editor. Give each game a unique ID, name, group (`own` or `existing`), URL, trial count, minutes and step limit. Set enabled to true only when ready. Save as CSV. Blank disabled rows are ignored. Keep budgets and model identical for fair comparisons.

## Run

```powershell
.\.venv\Scripts\python.exe run_all.py
```

The default seed is 42. Pending trials run in shuffled order. Restart the same command to skip completed trials; add `--retry-failed` to retry API/runtime errors (not insufficient evidence). Use `--output results_new` for a fresh experiment. Do not run concurrent processes against the same output directory. Close Excel during gameplay so reports can be updated. An interruption during a trial can leave an orphan screenshot folder; that trial is rerun on restart.

Results: `results/batch_scores.csv`, `results/game_evaluations.xlsx`, `results/experiment_state.json`, and individual session folders with screenshots, history and evaluations. Standalone `agent.py URL` still writes its original `scores.csv` separately. Regenerate batch reports with `python generate_report.py` (using the virtual environment). Unrated trials are excluded from means and standard deviations. Scores represent simulated preferences, not human enjoyment. Real-time games may exceed the agent's reaction capabilities. No live API or gameplay testing has been performed.

## Hybrid version
Use a new output directory (old checkpoints and CSV schemas are incompatible).
Update your local .env to OPENAI_MODEL=gpt-4.1-mini and OPENAI_EVALUATION_MODEL=gpt-4.1.
Run `python run_all.py --output results_hybrid`. Optional `--screenshot-interval 5` sets the periodic image interval for supported visible boards. Unsupported boards use images every step. Visible text changes and unchanged boards also trigger images. Local screenshots remain full size. API Usage sheet records reported tokens and estimated USD using hardcoded reference rates, not live billing; failed requests may not report usage. No hard spending cap. Use only trusted games. The 2048 DOM adapter is conservative and may fall back to images. Pilot all games before collecting data.
