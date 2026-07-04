# Task A: MLOps Batch Job

## Overview
This is a small, self-contained batch processing job for MLOps environments. It reads historical stock prices, calculates a rolling mean over a given window, and outputs trading signals (1 if close > rolling mean, otherwise 0). Finally, it writes out performance metrics.

We kept things fairly simple here. The goal was just to get a robust script that fails cleanly on bad inputs and guarantees a structured JSON output, even when it crashes.

## Architecture
- **Single-File Setup:** Everything is in `run.py` to keep it easy to read and deploy.
- **Pandas Math:** We use `pandas` for the time-series calculations so it runs quickly.
- **Configuration:** We read settings like `window` and `seed` from `config.yaml` rather than hardcoding them.
- **Docker:** It's packaged in a `python:3.9-slim` image so it runs exactly the same way everywhere.

## Execution Flow
1. We parse the CLI arguments (`--input`, `--config`, `--output`, `--log-file`).
2. We set up basic Python logging to stream to both the console and the log file.
3. We load and validate the YAML config and the CSV file. If anything is missing, we raise a custom `ValidationError`.
4. We compute the rolling mean and signals.
5. We calculate the `signal_rate` and execution time, and dump it to JSON.

## Validation
We try to catch errors early. The script validates inputs before doing any heavy Pandas math. If it hits an error (like an empty file), it catches our `ValidationError` and still writes out the `metrics.json` file with `"status": "error"`. This way, whatever pipeline is running this job won't hang waiting for a file that never gets created.

## Design Notes: Handling NaNs
When calculating a rolling mean (like a window of 3), the first 2 rows don't have enough history, so Pandas leaves them as `NaN`. Instead of dropping them (which messes up our `rows_processed` count) or filling them with zeros (which generates mathematically false signals), we just leave the signals for those rows as `NaN`. When we take the mean for our final `signal_rate`, Pandas automatically ignores the `NaN` rows. We get an accurate signal rate while preserving the true row count.

## How to Run (Local)

1. Make sure Python 3.9+ is installed.
2. Install dependencies:
```bash
pip install -r requirements.txt
```
3. Run the script:
```bash
python run.py \
  --input data.csv \
  --config config.yaml \
  --output metrics.json \
  --log-file run.log
```

## How to Run (Docker)

1. Build the image:
```bash
docker build -t mlops-task .
```
2. Run it:
```bash
docker run --rm mlops-task
```

## Example Output

### `metrics.json` (Success)
```json
{
  "version": "v1",
  "rows_processed": 5,
  "metric": "signal_rate",
  "value": 0.6667,
  "latency_ms": 7.78,
  "seed": 42,
  "status": "success"
}
```

### `metrics.json` (Error)
```json
{
  "version": "v1",
  "status": "error",
  "error_message": "Dataset is missing the required 'close' column."
}
```
