import os
import tomllib
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[2] / "config"

ENVIRONMENT = os.environ.get("NORTHGROVE_ENV", "development")

settings = tomllib.loads((CONFIG / f"{ENVIRONMENT}.toml").read_text())
