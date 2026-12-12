from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from app.services.privacy_review import DATA_DIR, compare

router=APIRouter()


@router.post('/run')
def run_comparison():
    try:
        return compare()
    except (OSError, ValueError, KeyError):
        raise HTTPException(503,'Restore the account_privacy dataset and frozen baseline from the project package.')


@router.get('/cases.csv')
def download_cases():
    path=DATA_DIR/'cases.csv'
    if not path.is_file():
        raise HTTPException(503,'Restore the account_privacy dataset from the project package.')
    return FileResponse(path,media_type='text/csv',filename='ChildSafe-X_Account_Privacy_48_Examples.csv')
