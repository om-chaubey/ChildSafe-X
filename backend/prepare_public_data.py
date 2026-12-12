"""Read original Gretel Parquet records and export a small unmodified sample.

Optional dependency: python -m pip install -r requirements-data.txt
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent


def write_sample(rows, source, split, total_rows):
    output = source.parent / f'{split}_sample_{len(rows)}.jsonl'
    sample = ''.join(json.dumps(row, ensure_ascii=False, sort_keys=True) + '\n' for row in rows).encode('utf-8')
    output.write_bytes(sample)
    metadata = {
        'source_file': source.name, 'source_split': split, 'source_total_rows': total_rows,
        'export_rows': len(rows), 'selection': 'First N records in source order (a convenience sample).',
        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'sample_sha256': hashlib.sha256(sample).hexdigest(),
        'data_changes': 'All original field values retained. JSON keys are sorted for reproducible serialization.'
    }
    output.with_suffix('.manifest.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    return output

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--split',choices=['train','validation','test'],default='train')
    parser.add_argument('--limit',type=int,default=200)
    args=parser.parse_args()
    if args.limit<1:parser.error('--limit must be positive')
    try:import pyarrow.parquet as pq
    except ImportError:parser.error('Install the optional reader with: python -m pip install -r requirements-data.txt')
    source=ROOT/'research/datasets/gretel'/f'{args.split}.parquet'
    parquet=pq.ParquetFile(source)
    rows=[]
    for batch in parquet.iter_batches(batch_size=min(args.limit,1024)):
        rows.extend(batch.to_pylist())
        if len(rows)>=args.limit:break
    rows=rows[:args.limit]
    output = write_sample(rows, source, args.split, parquet.metadata.num_rows)
    print(json.dumps({'source_rows':parquet.metadata.num_rows,'exported_rows':len(rows),'file':output.name}))

if __name__=='__main__':main()
