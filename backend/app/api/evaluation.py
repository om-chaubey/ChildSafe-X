from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from app.services.evaluation import DATA, run_evaluation

router=APIRouter()


@router.post('/run')
def run():
    try:return run_evaluation()
    except (OSError, ValueError, KeyError):raise HTTPException(503,'Evaluation files are missing or invalid. Restore them from the project package.')


@router.get('/sequences')
def sequences():
    return FileResponse(DATA/'school_sequences/cases.json',media_type='application/json',filename='ChildSafe-X_16_Sequences.json')


@router.get('/gretel-sample')
def gretel_sample():
    from app.services.gretel_benchmark import SAMPLE
    return FileResponse(SAMPLE, media_type='application/x-ndjson', filename=SAMPLE.name)
