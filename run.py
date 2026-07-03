import yaml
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
