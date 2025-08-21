"""Application settings and configuration."""

from typing import List, Optional
from pathlib import Path

from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class NetworkSettings(BaseSettings):
    """Network configuration settings."""
    
    interfaces: List[str] = Field(default=["eth0"], description="Network interfaces to monitor")
    capture_filter: str = Field(default="tcp or udp", description="Packet capture filter")
    buffer_size: int = Field(default=1048576, description="Capture buffer size")
    analysis_threads: int = Field(default=8, description="Number of analysis threads")
    pcap_storage_path: Path = Field(default=Path("/tmp/pcaps"), description="PCAP storage path")
    
    model_config = SettingsConfigDict(env_prefix="NETWORK_")


class SecuritySettings(BaseSettings):
    """Security configuration settings."""
    
    zero_trust_enabled: bool = Field(default=True, description="Enable zero-trust mode")
    strict_mode: bool = Field(default=False, description="Enable strict security mode")
    secret_key: str = Field(default="change-me-in-production", description="Secret key")
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    jwt_expiration: int = Field(default=3600, description="JWT expiration in seconds")
    encryption_enabled: bool = Field(default=True, description="Enable data encryption")
    
    model_config = SettingsConfigDict(env_prefix="SECURITY_")
    
    @validator("secret_key")
    def validate_secret_key(cls, v):
        if v == "change-me-in-production":
            import warnings
            warnings.warn("Using default secret key. Change in production!")
        return v


class DatabaseSettings(BaseSettings):
    """Database configuration settings."""
    
    database_url: str = Field(
        default="postgresql://user:pass@localhost/ztna",
        description="Database connection URL"
    )
    redis_url: str = Field(
        default="redis://localhost:6379",
        description="Redis connection URL"
    )
    pool_size: int = Field(default=10, description="Connection pool size")
    max_overflow: int = Field(default=20, description="Maximum overflow connections")
    pool_timeout: int = Field(default=30, description="Pool timeout in seconds")
    
    model_config = SettingsConfigDict(env_prefix="DB_")


class APISettings(BaseSettings):
    """API configuration settings."""
    
    host: str = Field(default="0.0.0.0", description="API host")
    port: int = Field(default=8000, description="API port")
    workers: int = Field(default=4, description="Number of API workers")
    reload: bool = Field(default=False, description="Enable auto-reload")
    cors_origins: List[str] = Field(
        default=["http://localhost:3000"],
        description="CORS allowed origins"
    )
    api_prefix: str = Field(default="/api/v1", description="API prefix")
    docs_enabled: bool = Field(default=True, description="Enable API documentation")
    
    model_config = SettingsConfigDict(env_prefix="API_")


class MLSettings(BaseSettings):
    """Machine Learning configuration settings."""
    
    model_path: Path = Field(
        default=Path("./models/threat_detection.pkl"),
        description="ML model path"
    )
    threshold: float = Field(default=0.85, description="Detection threshold")
    batch_size: int = Field(default=32, description="Processing batch size")
    update_frequency: int = Field(default=3600, description="Model update frequency")
    feature_extraction: bool = Field(default=True, description="Enable feature extraction")
    
    model_config = SettingsConfigDict(env_prefix="ML_")


class LoggingSettings(BaseSettings):
    """Logging configuration settings."""
    
    level: str = Field(default="INFO", description="Log level")
    format: str = Field(default="json", description="Log format")
    file_path: Optional[Path] = Field(default=None, description="Log file path")
    rotation: str = Field(default="1 day", description="Log rotation")
    retention: str = Field(default="30 days", description="Log retention")
    
    model_config = SettingsConfigDict(env_prefix="LOG_")


class Settings(BaseSettings):
    """Main application settings."""
    
    app_name: str = Field(
        default="Zero-Trust Network Mesh Analyzer",
        description="Application name"
    )
    version: str = Field(default="1.0.0", description="Application version")
    environment: str = Field(default="development", description="Environment")
    debug: bool = Field(default=False, description="Debug mode")
    
    # Sub-settings
    network: NetworkSettings = Field(default_factory=NetworkSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    api: APISettings = Field(default_factory=APISettings)
    ml: MLSettings = Field(default_factory=MLSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )
    
    @validator("environment")
    def validate_environment(cls, v):
        allowed = ["development", "staging", "production"]
        if v not in allowed:
            raise ValueError(f"Environment must be one of {allowed}")
        return v


# Global settings instance
settings = Settings()