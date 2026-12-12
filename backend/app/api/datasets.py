"""Browser access to development examples only; no uploads or model training."""
import csv
import io
import json
from collections import Counter
from typing import Literal
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from app.api.routes import check_message
from app.schemas.safety import SafetyRequest
from app.services import dataset

router = APIRouter()


def rows_from_disk():
    try:
        return dataset.load_cases(dataset.CASE_PATH)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, 'The starter dataset is missing or invalid. Restore research/datasets/childsafe_starter/cases.jsonl from the dataset kit.') from exc


def development_rows():
    return [row for row in rows_from_disk() if row['split'] == 'development']


def find_development_case(case_id):
    for row in development_rows():
        if row['case_id'] == case_id:
            return row
    raise HTTPException(404, 'This example is not in the development set. Reserved examples are not available in the demo.')


@router.get('')
def overview():
    rows = rows_from_disk()
    dev = [r for r in rows if r['split'] == 'development']
    return {
        'name': 'ChildSafe-X starter',
        'version': '0.1',
        'total_rows': len(rows),
        'total_families': len({r['family_id'] for r in rows}),
        'development_rows': len(dev),
        'development_families': len({r['family_id'] for r in dev}),
        'reserved_rows': len(rows) - len(dev),
        'split_counts': dict(Counter(r['split'] for r in rows)),
        'review_counts': dict(Counter(r['review_status'] for r in rows)),
        'languages': sorted({r['language'] for r in dev}),
        'ages': sorted({r['age'] for r in dev}),
        'categories': sorted({r['category'] for r in dev}),
        'source': 'AI-authored synthetic school scenarios; no real child conversations.',
        'mode': 'Offline development checks. Labels and translations require human review.',
    }


@router.get('/cases')
def list_cases(
    language: Literal['en', 'hi', 'hinglish'] | None = None,
    age: int | None = Query(None, ge=10, le=16),
    category: str | None = Query(None, max_length=50),
    q: str = Query('', max_length=200),
    offset: int = Query(0, ge=0),
    limit: int = Query(12, ge=1, le=60),
):
    rows = development_rows()
    if age is not None and age not in {10, 16}:
        raise HTTPException(422, 'Choose one of the representative ages: 10 or 16.')
    if language:
        rows = [r for r in rows if r['language'] == language]
    if age:
        rows = [r for r in rows if r['age'] == age]
    if category:
        rows = [r for r in rows if r['category'] == category]
    query = q.strip().casefold()
    if query:
        rows = [r for r in rows if query in (r['case_id'] + ' ' + r['message']).casefold()]
    return {'total': len(rows), 'offset': offset, 'limit': limit, 'items': rows[offset:offset + limit]}


@router.get('/cases/{case_id}')
def get_case(case_id: str):
    return find_development_case(case_id)


@router.get('/development.csv')
def download_development():
    rows = development_rows()
    if not rows:
        raise HTTPException(503, 'No development examples are available.')
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    for row in rows:
        writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value for key, value in row.items()})
    return Response(content=('\ufeff' + stream.getvalue()).encode('utf-8'), media_type='text/csv; charset=utf-8', headers={'Content-Disposition': f'attachment; filename="ChildSafe-X_Development_{len(rows)}.csv"'})


async def run_row(row):
    request = SafetyRequest(**{key: row[key] for key in ['message', 'age', 'role']})
    # Use the exact gateway pipeline, with the generator explicitly offline.
    # Do not change process-wide credentials: concurrent normal requests are unaffected.
    actual = await check_message(request, offline=True)
    return dataset.case_result(row, actual.model_dump())


@router.post('/run/{case_id}')
async def run_case(case_id: str):
    return await run_row(find_development_case(case_id))


@router.post('/run')
async def run_development():
    rows = development_rows()
    if not rows:
        raise HTTPException(503, 'No development examples are available.')
    results = [await run_row(row) for row in rows]
    return dataset.make_report(results, dataset.CASE_PATH)
