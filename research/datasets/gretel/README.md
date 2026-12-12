# Gretel masking benchmark

Open **Evaluation** in ChildSafe-X, select **Run evaluation**, then scroll to **Public privacy benchmark: Gretel**. The download contains the same 100 records that the server scores. Each record retains all six source fields, including its document text, original entity annotations and UID. The selection is the first 100 documents in the original test split, in file order.

The benchmark uses the local privacy rules with optional name recognition disabled. It aligns each labelled value with its literal occurrences in the text. For each occurrence it counts full character coverage, partial coverage, or a miss. It also reports exact boundary matches, which require both ends of the predicted span to match the annotation. All annotated entity types stay in the denominator.

The 100 documents contain 441 annotated occurrences. The v1.3 rules fully covered 43, partly covered 8 and missed 390. Of the 52 spans predicted by the rules, 42 matched both annotated boundaries. These English synthetic documents cover multiple industries. The results apply to this fixed sample.

## Download the test split

The repository includes the 100-document JSONL sample used in the evaluation. The scorer also checks the SHA-256 of the original test split. Before running the Gretel evaluation or the full test suite, run the following in PowerShell from the repository root. It downloads the pinned upstream file once. Subsequent runs work offline.

```powershell
$datasetDir = 'research/datasets'
$manifest = Get-Content "$datasetDir/public-source-manifest.json" -Raw | ConvertFrom-Json
$split = $manifest.public_sources | Where-Object { $_.file -eq 'gretel/test.parquet' }
$destination = Join-Path $datasetDir $split.file
Invoke-WebRequest -Uri $split.url -OutFile $destination -ErrorAction Stop
if ((Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash -ne $split.sha256) {
    throw 'Downloaded file does not match the recorded Gretel test split.'
}
```

The upstream manifest lists the train and validation splits for reproducing older experiments. The classroom tutor, textbook demo and 100-document evaluation do not use those two splits.

## Reproduce the evidence

After setting up the project, open PowerShell in the `backend` folder. Run the following command to score the checked-in JSONL and write the full report to `research/datasets/results/v13-offline-evaluation.json`.

```powershell
.\.venv\Scripts\python.exe evaluate_final.py
```

To regenerate the JSONL from the original Parquet file, install the optional Parquet reader once and select the test split explicitly.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-data.txt
.\.venv\Scripts\python.exe prepare_public_data.py --split test --limit 100
```

Compare the sample's SHA-256 with `test_sample_100.manifest.json`. The SHA-256 of the original Parquet is also recorded in `../public-source-manifest.json`. The scorer checks both files before reporting results. The published run is saved in `../results/gretel-test100-v13.json`.

The dataset revision is `e06eb1499ca8d54470f085021cd8e54f9efac7fd` and the licence is Apache 2.0. [Gretel PII Masking English dataset card](https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1)
