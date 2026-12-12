import json
from app.services.evaluation import DATA, run_evaluation

if __name__=='__main__':
    report=run_evaluation()
    target=DATA/'results/v13-offline-evaluation.json'
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'ablations':[{k:r[k] for k in ['configuration','summary']} for r in report['ablations']],
        'accounts':report['account_summary'],'xstest':report['xstest']['summary'],'report':target.name},indent=2))
