import yaml
import time
import numpy as np
import pandas as pd
from pathlib import Path

class ValidationError(Exception):
    """Custom exception for all validation failures."""
    pass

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
        # Catch any unexpected pandas parsing errors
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

if __name__ == "__main__":
    # Temporary test block for Phases 2, 3, and 4
    try:
        config_path = Path("config.yaml")
        data_path = Path("data.csv")
        
        start_time = time.time()
        
        print("--- Testing Phase 2 (Config) ---")
        config = load_configuration(config_path)
        validate_configuration(config)
        print(f"SUCCESS: Config loaded -> {config}")
        
        print("\n--- Testing Phase 3 (Data) ---")
        df = load_dataset(data_path)
        validate_dataset(df)
        print(f"SUCCESS: Data loaded -> {len(df)} rows found. Head:\n{df.head(2)}")
        
        print("\n--- Testing Phase 4 (Core Logic) ---")
        rolling_mean = calculate_rolling_mean(df["close"], config["window"])
        signals = generate_signals(df["close"], rolling_mean)
        metrics = compute_metrics(signals, start_time, config)
        print("SUCCESS: Generated Metrics Dictionary:")
        print(metrics)
        
    except ValidationError as e:
        print(f"Validation Error: {e}")
