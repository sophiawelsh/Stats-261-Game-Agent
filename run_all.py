import argparse, csv, json, random, os
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlparse
from agent import play, OpenAI, sync_playwright
from generate_report import generate

ROOT = Path(__file__).resolve().parent

def save(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2), encoding='utf-8')
    tmp.replace(path)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--games', type=Path, default=ROOT/'games.csv')
    p.add_argument('--output', type=Path, default=ROOT/'results')
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--headless', action='store_true')
    p.add_argument('--model', default=os.getenv('OPENAI_MODEL','gpt-4.1-mini'))
    p.add_argument('--evaluation-model', default=os.getenv('OPENAI_EVALUATION_MODEL','gpt-4.1'))
    p.add_argument('--screenshot-interval',type=int,default=5)
    p.add_argument('--retry-failed', action='store_true')
    a = p.parse_args()
    if a.screenshot_interval<1: p.error("Screenshot interval must be positive")
    jobs = []
    ids = set()
    with a.games.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            if row['enabled'].strip().lower() not in ('true','1','yes'): continue
            gid = row['game_id'].strip()
            if not gid or gid in ids: p.error('Game IDs must be unique and nonempty')
            ids.add(gid)
            url = row['url'].strip()
            if urlparse(url).scheme not in ('http','https') or not urlparse(url).hostname: p.error(f'Invalid URL for {gid}')
            trials, minutes, steps = int(row['trials']), float(row['minutes']), int(row['steps'])
            if min(trials, minutes, steps)<=0: p.error('Budgets must be positive')
            for trial in range(1,trials+1):
                jobs.append(dict(game_id=gid,name=row['name'],group=row['group'],url=url,trial=trial,minutes=minutes,steps=steps,model=a.model,evaluation_model=a.evaluation_model,screenshot_interval=a.screenshot_interval,agent_version="hybrid-1"))
    if not jobs: print('No enabled games. Edit games.csv first.'); return
    a.output.mkdir(parents=True,exist_ok=True)
    statepath = a.output/'experiment_state.json'
    state = json.loads(statepath.read_text(encoding='utf-8')) if statepath.exists() else {}
    random.Random(a.seed).shuffle(jobs)
    for job in jobs:
        key = f"{job['game_id']}:{job['trial']}"
        if key in state and state[key]['job'] != job: p.error(f'Changed configuration for {key}; use a new output folder or game ID')
    client = OpenAI(timeout=60,max_retries=1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=a.headless)
        for job in jobs:
            key = f"{job['game_id']}:{job['trial']}"
            if key in state and not (a.retry_failed and state[key]['result']['status']=='error'): continue
            print(f'Running {key}',flush=True)
            try:
                result = play(browser,client,SimpleNamespace(output=str(a.output),model=a.model,minutes=job['minutes'],steps=job['steps'],evaluation_model=a.evaluation_model,screenshot_interval=a.screenshot_interval),job['url'])
            except Exception as e:
                result = dict(status='error',automation_errors=[str(e)])
            state[key] = dict(job=job,result=result)
            save(statepath,state)
            try: generate(a.output)
            except Exception as e: print(f'Report update failed (checkpoint saved): {e}')
        browser.close()
    generate(a.output)

if __name__=='__main__': main()
