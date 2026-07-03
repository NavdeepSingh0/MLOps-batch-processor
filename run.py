import yaml
import time
import numpy as np
import pandas as pd
import json
import logging
import argparse
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

class ValidationError(Exception):
    """Custom exception for all validation failures."""
    pass

def configure_logging(log_file: Path) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )

def load_configuration(config_path: Path) -> dict:
    try:
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)
            if not isinstance(config, dict):
                raise ValidationError("Config file must contain a YAML dictionary.")
            return config
    except FileNotFoundError:
        raise ValidationError(f"Config file not found at {config_path}")
    except yaml.YAMLError as e:
        raise ValidationError(f"Failed to parse config YAML: {e}")

def validate_configuration(config: dict) -> None:
    required_fields = {
        "seed": int,
        "window": int,
        "version": str
    }
    
    for field, expected_type in required_fields.items():
        if field not in config:
            raise ValidationError(f"Missing required field in config: '{field}'")
        if not isinstance(config[field], expected_type):
            raise ValidationError(f"Invalid type for field '{field}': expected {expected_type.__name__}, got {type(config[field]).__name__}")

def load_dataset(input_path: Path) -> pd.DataFrame:
    try:
        if not input_path.exists():
            raise ValidationError(f"Dataset file not found at {input_path}")
        if input_path.stat().st_size == 0:
            raise ValidationError("Dataset file is empty.")
            
        df = pd.read_csv(input_path)
        return df
    except pd.errors.EmptyDataError:
        raise ValidationError("Dataset file is empty or unparsable.")
    except Exception as e:
        raise ValidationError(f"Failed to parse dataset CSV: {e}")

def validate_dataset(df: pd.DataFrame) -> None:
    if df.empty:
        raise ValidationError("Dataset contains no data rows.")
    if "close" not in df.columns:
        raise ValidationError("Dataset is missing the required 'close' column.")

def calculate_rolling_mean(close: pd.Series, window: int) -> pd.Series:
    return close.rolling(window=window).mean()

def generate_signals(close: pd.Series, rolling_mean: pd.Series) -> pd.Series:
    """
    Generate signals where 1 indicates close > rolling_mean, else 0.
    The first `window - 1` rows where rolling_mean is NaN will remain NaN.
    """
    signals = pd.Series(index=close.index, dtype=float)
    valid_mask = rolling_mean.notna()
    signals[valid_mask] = np.where(close[valid_mask] > rolling_mean[valid_mask], 1.0, 0.0)
    return signals

def compute_metrics(signals: pd.Series, start_time: float, config: dict) -> dict:
    rows_processed = len(signals)
    valid_signals = signals.dropna()
    signal_rate = float(valid_signals.mean()) if not valid_signals.empty else 0.0
    latency_ms = (time.time() - start_time) * 1000

    return {
        "version": config["version"],
        "rows_processed": rows_processed,
        "metric": "signal_rate",
        "value": round(signal_rate, 4),
        "latency_ms": round(latency_ms, 2),
        "seed": config["seed"],
        "status": "success"
    }

def write_metrics(metrics: dict, output_path: Path) -> None:
    with open(output_path, "w") as f:
        json.dump(metrics, f, indent=2)

def main():
    parser = argparse.ArgumentParser(description="MLOps Batch Job Task A")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--log-file", type=Path, required=True, dest="log_file")
    args = parser.parse_args()

    configure_logging(args.log_file)
    logger.info("Starting MLOps batch job")
    start_time = time.time()
    
    config_version = "unknown"
    
    try:
        config = load_configuration(args.config)
        config_version = config.get("version", "unknown")
        validate_configuration(config)
        logger.info(f"Loaded config: seed={config['seed']}, window={config['window']}")
        
        df = load_dataset(args.input)
        validate_dataset(df)
        logger.info(f"Loaded {len(df)} rows from dataset")
        
        rolling_mean = calculate_rolling_mean(df["close"], config["window"])
        signals = generate_signals(df["close"], rolling_mean)
        
        metrics = compute_metrics(signals, start_time, config)
        write_metrics(metrics, args.output)
        
        logger.info(f"Successfully processed {metrics['rows_processed']} rows with signal rate {metrics['value']}")
        print(json.dumps(metrics, indent=2))
        sys.exit(0)
        
    except ValidationError as e:
        logger.exception(f"Validation Error: {e}")
        error_metrics = {
            "version": config_version,
            "status": "error",
            "error_message": str(e)
        }
        write_metrics(error_metrics, args.output)
        print(json.dumps(error_metrics, indent=2))
        sys.exit(1)
    except Exception as e:
        logger.exception(f"Unexpected Error: {e}")
        error_metrics = {
            "version": config_version,
            "status": "error",
            "error_message": "An unexpected error occurred."
        }
        write_metrics(error_metrics, args.output)
        print(json.dumps(error_metrics, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
