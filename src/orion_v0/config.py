from logging import WARNING
from pathlib import Path

import yaml
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from orion_v0.errors import ConfigError

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config" / "app.yaml"


class GenerationConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2048, gt=0)


class AppInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    version: str
    environment: Literal["development", "production", "testing"]


class InferenceConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: Literal["local", "openai-compatible"]
    base_url: str = Field(min_length=1)
    model: str = Field(min_length=1)
    timeout: float = Field(default=120.0, gt=0)

    generation: GenerationConfig
    api_key_env: str | None = None


class DatabaseConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    host: str = Field(min_length=1)
    port: int = Field(default=5432, ge=1, le=65535)
    name: str = Field(min_length=1)
    user: str = Field(min_length=1)
    password_env: str = Field(min_length=1)


class AppConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    app: AppInfo
    inference: InferenceConfig
    database: DatabaseConfig



def load_config(config_path: Path = CONFIG_PATH) -> AppConfig:
    """Load and validate ORION application configuration"""

    # Read the YAML file
    try:
        raw_yaml = config_path.read_text(encoding="utf-8")

    except FileNotFoundError as exc:
        raise ConfigError(f"configuration file not found: {config_path}") from exc
    except OSError as exc:
        raise ConfigError(f"could not read configuration file: {exc}") from exc
    # Parse Yaml
    try:
        data = yaml.safe_load(raw_yaml)
    except yaml.YAMLError as exc:
        raise ConfigError(f"Invalid YAML syntax: {exc}") from exc
    # Check the top-level structure
    if not isinstance(data, dict):
        raise ConfigError("configuration must contain a yaml dictionary.")

    # Validate configuration using Pydantic
    try:
        return AppConfig.model_validate(data)

    except ValidationError as exc:
        raise ConfigError(f"Configuration validation failed:\n{exc}") from exc


if __name__ == "__main__":
    try:
        settings = load_config()

        print("ORION configuration loaded successfully.")
        print(settings)

    except ConfigError as exc:
        print(f"Configuration error: {exc}")
