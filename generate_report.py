import argparse, csv, json, statistics
from pathlib import Path
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

METRICS = ['engagement','functionality','willingness_to_continue','total']

def generate(output):
    output = Path(output)
    state = json.loads((output/'experiment_state.json').read_text(encoding='utf-8'))
    rows = [dict(v['job'], **v['result']) for v in state.values()]
    fields = ['game_id','name','group','url','trial','model','minutes','steps','status',*METRICS,'confidence','session_id','evaluation_model','images_sent','api_calls','input_tokens','output_tokens','cached_tokens','estimated_cost_usd']
    # steps in the result is actual steps; configured budget is retained in checkpoint.
    with (output/'batch_scores.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    wb=Workbook(); raw=wb.active; raw.title='Raw Results'; raw.append(fields)
    summary=wb.create_sheet('Game Summary'); summary.append(['game_id','name','group','attempted','rated','not rated',*[f'Mean {m}' for m in METRICS]])
    feedback=wb.create_sheet('Qualitative Feedback'); details=['engagement_reason','functionality_reason','willingness_reason','pros','cons','evidence','limitations','automation_errors']; feedback.append(['game_id','trial','session_id',*details])
    stats=wb.create_sheet('Statistical Analysis'); stats.append(['game_id','metric','n','mean','sample SD','min','max'])
    groups=defaultdict(list)
    def cell(v):
        if isinstance(v,(list,dict)): v=json.dumps(v,ensure_ascii=False)
        if isinstance(v,str) and v.startswith(('=','+','-','@')): v="'"+v
        return v[:32767] if isinstance(v,str) else v
    for r in rows:
        raw.append([cell(r.get(k)) for k in fields]); feedback.append([cell(r.get(k)) for k in ['game_id','trial','session_id',*details]]); groups[r['game_id']].append(r)
    for gid, rs in groups.items():
        rated=[r for r in rs if r.get('status')=='rated']; means=[]
        for m in METRICS:
            vs=[r[m] for r in rated if isinstance(r.get(m),(int,float))]; mean=statistics.mean(vs) if vs else None; means.append(mean)
            stats.append([cell(gid),m,len(vs),mean,statistics.stdev(vs) if len(vs)>1 else None,min(vs) if vs else None,max(vs) if vs else None])
        summary.append([cell(gid),cell(rs[0]['name']),cell(rs[0]['group']),len(rs),len(rated),len(rs)-len(rated),*means])
    costs=wb.create_sheet('API Usage'); costs.append(['game_id','sessions','calls','input tokens','output tokens','cached tokens','estimated USD'])
    keys=['api_calls','input_tokens','output_tokens','cached_tokens','estimated_cost_usd']
    for gid,rs in list(groups.items())+[('TOTAL',rows)]:
        costs.append([cell(gid),len(rs),*[sum(r[k] for r in rs) if all(isinstance(r.get(k),(int,float)) for r in rs) else None for k in keys]])
    for ws in wb:
        ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
        for c in ws[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='24476A')
        for col in ws.columns:
            width=min(65,max(12,max(len(str(c.value or '')) for c in col)+2)); ws.column_dimensions[get_column_letter(col[0].column)].width=width
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment=Alignment(vertical='top',wrap_text=True)
                if isinstance(c.value,float): c.number_format='0.00'
    wb.save(output/'game_evaluations.xlsx')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=Path(__file__).resolve().parent/'results'); generate(p.parse_args().output)
