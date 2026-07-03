# Task A — MLOps Batch Job 📈

![Python](https://img.shields.io/badge/python-3.9+-blue.svg)
![Docker](https://img.shields.io/badge/docker-ready-blue.svg)
![Pandas](https://img.shields.io/badge/pandas-data%20processing-150458.svg)

## Overview
This repository contains a lightweight, self-contained batch processing job designed for MLOps environments. The script ingests historical stock closing prices, computes a rolling mean based on a configurable window, generates trading signals (`1` if close > rolling mean, else `0`), and finally calculates execution metrics. 

The primary design goal is **simplicity and robustness**: failing fast on bad inputs while always guaranteeing a structured JSON metric output.

---

## Architecture
- **Single-File Design:** The entire core pipeline lives in `run.py`. This avoids premature abstractions and keeps the footprint small.
- **Vectorized Math:** Utilizes `pandas` and `numpy` for C-optimized time-series math, avoiding slow native Python `for` loops.
- **Configuration-Driven:** Hardcoded values are eliminated. The script reads parameters (like `window` size and `seed`) from a strictly validated `config.yaml` file.
- **Containerized Execution:** Packaged securely into a `python:3.9-slim` Docker image for absolute reproducibility.

## Execution Flow
1. **CLI Parsing**: Standard `argparse` reads `--input`, `--config`, `--output`, and `--log-file`.
2. **Logging Initialization**: Standard library logging is configured to stream to both `stdout` and the specified log file.
3. **Boundary Validation**: 
   - `config.yaml` is parsed and checked for required schemas.
   - `data.csv` is parsed, checked for emptiness, and verified to contain the `close` column.
4. **Core Math**: A rolling mean is calculated, and conditional signals are generated.
5. **Metric Calculation**: The script calculates `latency_ms` and computes the average `signal_rate`.
6. **Output Generation**: A strictly formatted JSON response is written to the output path and printed to `stdout`.

## Validation
This system employs a strict **Fail-Fast** validation pattern. 
All inputs are validated *before* memory-intensive Pandas operations begin. We use a custom `ValidationError` to distinguish expected boundary failures (e.g., missing columns, empty files) from unexpected code crashes. 

Crucially, **any failure still produces the required `metrics.json` file** with `"status": "error"`, ensuring downstream MLOps pipelines do not hang waiting for a file that was never written.

## Logging
Logging relies entirely on the Python standard library. It avoids unhelpful spam (e.g., `Processing...`) and instead logs concrete state changes and metrics (e.g., `Loaded 10,000 rows`). Logs contain timestamps, log levels, and the module name to make debugging in production trivial.

## Assumptions / Design Notes
> [!NOTE]
> **Handling the `NaN` edge case for rolling windows**
> When calculating a rolling mean (e.g., with a window of 3), the first 2 rows inherently lack enough historical data to generate a valid average. Pandas correctly assigns these as `NaN`. 
> 
> **Decision:** Rather than dropping these rows (which would alter the `rows_processed` count) or filling them with `0` (which would generate mathematically false signals), this script intentionally skips signal generation for those specific rows, leaving their signals as `NaN`. When calculating the final `signal_rate` average, these `NaN` rows are automatically ignored. This results in a perfectly accurate `signal_rate` without sacrificing the true `rows_processed` count.

---

## How to Run (Local)

1. Ensure you have Python 3.9+ installed.
2. Install the required dependencies:
```bash
pip install -r requirements.txt
```
3. Execute the batch job via the CLI:
```bash
python run.py \
  --input data.csv \
  --config config.yaml \
  --output metrics.json \
  --log-file run.log
```

## How to Run (Docker)

The provided Dockerfile handles all dependencies and executes the required CLI command automatically.

1. Build the container image:
```bash
docker build -t mlops-task .
```
2. Run the container:
```bash
docker run --rm mlops-task
```

## Example Output

### `metrics.json` (Success)
```json
{
  "version": "1.0.0",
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
  "version": "1.0.0",
  "status": "error",
  "error_message": "Dataset is missing the required 'close' column."
}
```

*Note: `latency_ms` will vary depending on the host hardware, but `signal_rate` and `rows_processed` are strictly deterministic across runs.*
