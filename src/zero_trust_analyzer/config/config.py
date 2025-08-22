"""
Comprehensive configuration module for Zero-Trust Network Mesh Analyzer.

This module provides environment-based configuration with performance tuning parameters,
security policies, and system settings. All parameters are validated using Pydantic.
"""

import os
from typing import Dict, List, Optional, Union
from pathlib import Path
from enum import Enum

from pydantic import BaseSettings, Field, validator, root_validator
from pydantic.types import SecretStr


class Environment(str, Enum):
    """Application environment enumeration."""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class NetworkInterfaceConfig(BaseSettings):
    """
    Network interface configuration settings.
    
    Performance Impact:
    - Multiple interfaces increase memory usage linearly
    - Each interface requires dedicated capture thread
    - Higher MTU values improve throughput but increase memory per packet
    """
    
    # Primary network interface for packet capture
    # Impact: Determines which NIC receives traffic; wrong interface = no data
    primary_interface: str = Field(
        default="eth0",
        description="Primary network interface for packet capture"
    )
    
    # Additional interfaces for multi-homed systems
    # Impact: Each interface adds ~10-15% CPU overhead for packet processing
    secondary_interfaces: List[str] = Field(
        default_factory=list,
        description="Additional network interfaces to monitor"
    )
    
    # Promiscuous mode enables capture of all network traffic
    # Impact: Significantly increases packet volume (2-5x); essential for mesh analysis
    promiscuous_mode: bool = Field(
        default=True,
        description="Enable promiscuous mode for interfaces"
    )
    
    # Maximum Transmission Unit size
    # Impact: Larger MTU = fewer packets but more memory per packet (1500 typical, 9000 for jumbo)
    mtu_size: int = Field(
        default=1500,
        ge=576,
        le=9000,
        description="Maximum Transmission Unit size in bytes"
    )
    
    # BPF filter for packet capture
    # Impact: Good filters reduce CPU by 50-80% by dropping unwanted packets in kernel
    capture_filter: str = Field(
        default="tcp or udp or icmp",
        description="Berkeley Packet Filter expression"
    )
    
    # Hardware offloading settings
    # Impact: Disabling can increase CPU by 20-30% but ensures accurate timestamps
    disable_offloading: bool = Field(
        default=False,
        description="Disable NIC hardware offloading for accurate analysis"
    )
    
    class Config:
        env_prefix = "NETWORK_"


class PerformanceTuningConfig(BaseSettings):
    """
    Performance tuning parameters for system optimization.
    
    These settings directly impact memory usage, CPU utilization,
    and overall system throughput.
    """
    
    # Packet buffer size in bytes (per interface)
    # Impact: Larger buffer prevents packet loss but uses more RAM
    # Formula: buffer_size = packet_rate * max_packet_size * buffer_time
    # Example: 10k pps * 1500 bytes * 1 sec = 15MB minimum
    packet_buffer_size: int = Field(
        default=67108864,  # 64MB
        ge=1048576,  # 1MB minimum
        le=1073741824,  # 1GB maximum
        description="Packet capture buffer size in bytes"
    )
    
    # Maximum concurrent connections to track
    # Impact: Each connection uses ~2KB memory; 100k connections = 200MB RAM
    # Higher values enable tracking more flows but increase memory usage
    max_concurrent_connections: int = Field(
        default=100000,
        ge=1000,
        le=10000000,
        description="Maximum number of concurrent connections to track"
    )
    
    # Connection timeout in seconds
    # Impact: Longer timeouts = more memory for inactive connections
    # Shorter timeouts may drop long-lived connections prematurely
    connection_timeout: int = Field(
        default=3600,  # 1 hour
        ge=60,
        le=86400,
        description="Connection tracking timeout in seconds"
    )
    
    # Worker threads for packet processing
    # Impact: More threads = better parallelism but higher context switching
    # Optimal: CPU cores - 2 (reserve for system/capture)
    worker_threads: int = Field(
        default=8,
        ge=1,
        le=128,
        description="Number of worker threads for packet processing"
    )
    
    # Batch size for packet processing
    # Impact: Larger batches improve throughput but increase latency
    # Sweet spot: 100-500 packets balances throughput and responsiveness
    packet_batch_size: int = Field(
        default=256,
        ge=1,
        le=10000,
        description="Number of packets to process in a single batch"
    )
    
    # Ring buffer slots for zero-copy packet capture
    # Impact: More slots = smoother capture but more memory locked
    # Must be power of 2; typical: 4096-32768
    ring_buffer_slots: int = Field(
        default=8192,
        description="Number of ring buffer slots for packet capture"
    )
    
    # Memory pool pre-allocation in MB
    # Impact: Pre-allocation reduces allocation overhead but reserves memory
    memory_pool_size: int = Field(
        default=512,  # 512MB
        ge=64,
        le=8192,
        description="Pre-allocated memory pool size in MB"
    )
    
    # CPU affinity for packet capture threads
    # Impact: Pinning to specific CPUs reduces cache misses by 20-30%
    cpu_affinity_capture: Optional[List[int]] = Field(
        default=None,
        description="CPU cores for packet capture threads"
    )
    
    # CPU affinity for processing threads
    # Impact: Separate from capture CPUs to avoid contention
    cpu_affinity_processing: Optional[List[int]] = Field(
        default=None,
        description="CPU cores for processing threads"
    )
    
    # Enable NUMA optimization
    # Impact: 10-15% performance gain on NUMA systems, negligible overhead otherwise
    numa_optimization: bool = Field(
        default=True,
        description="Enable NUMA-aware memory allocation"
    )
    
    @validator("ring_buffer_slots")
    def validate_power_of_two(cls, v):
        """Ensure ring buffer slots is a power of 2."""
        if v & (v - 1) != 0:
            raise ValueError("ring_buffer_slots must be a power of 2")
        return v
    
    class Config:
        env_prefix = "PERF_"


class MLModelConfig(BaseSettings):
    """
    Machine Learning model configuration and thresholds.
    
    These settings control anomaly detection sensitivity and model behavior.
    """
    
    # Anomaly detection threshold
    # Impact: Lower values = more sensitive (more false positives)
    # Higher values = less sensitive (may miss real threats)
    # Typical: 0.7-0.9 depending on environment
    anomaly_threshold: float = Field(
        default=0.85,
        ge=0.0,
        le=1.0,
        description="Threshold for anomaly detection (0-1)"
    )
    
    # Threat score threshold for alerting
    # Impact: Determines when to trigger security alerts
    # Too low = alert fatigue; too high = missed threats
    threat_score_threshold: float = Field(
        default=0.75,
        ge=0.0,
        le=1.0,
        description="Minimum threat score to trigger alerts"
    )
    
    # Model inference batch size
    # Impact: Larger batches = better GPU utilization but higher latency
    # CPU: 32-64 optimal; GPU: 128-512 optimal
    inference_batch_size: int = Field(
        default=64,
        ge=1,
        le=1024,
        description="Batch size for model inference"
    )
    
    # Feature extraction window in seconds
    # Impact: Longer windows = better pattern detection but more memory
    # Short windows may miss slow attacks
    feature_window: int = Field(
        default=300,  # 5 minutes
        ge=10,
        le=3600,
        description="Time window for feature extraction in seconds"
    )
    
    # Model update frequency in seconds
    # Impact: Frequent updates = adaptive but CPU intensive
    # Rare updates = stable but may miss new patterns
    model_update_interval: int = Field(
        default=3600,  # 1 hour
        ge=60,
        le=86400,
        description="Model retraining interval in seconds"
    )
    
    # Confidence threshold for predictions
    # Impact: Higher confidence = fewer but more reliable predictions
    confidence_threshold: float = Field(
        default=0.6,
        ge=0.0,
        le=1.0,
        description="Minimum confidence for predictions"
    )
    
    # Enable online learning
    # Impact: Allows model to adapt but uses 20-30% more CPU
    online_learning: bool = Field(
        default=True,
        description="Enable online model learning"
    )
    
    # Model cache size in MB
    # Impact: Larger cache = faster inference for repeated patterns
    model_cache_size: int = Field(
        default=256,
        ge=32,
        le=2048,
        description="Model cache size in MB"
    )
    
    # Feature dimensionality reduction
    # Impact: Lower dimensions = faster but less accurate
    # Higher dimensions = slower but more accurate
    feature_dimensions: int = Field(
        default=128,
        ge=16,
        le=1024,
        description="Number of feature dimensions after reduction"
    )
    
    class Config:
        env_prefix = "ML_"


class SecurityPolicyConfig(BaseSettings):
    """
    Security policy defaults and enforcement settings.
    
    Controls zero-trust policies and security behaviors.
    """
    
    # Zero-trust enforcement level
    # Impact: STRICT = all traffic denied by default (secure but may break services)
    # MODERATE = known good traffic allowed (balanced)
    # PERMISSIVE = only known bad traffic blocked (compatible but less secure)
    enforcement_level: str = Field(
        default="MODERATE",
        regex="^(STRICT|MODERATE|PERMISSIVE)$",
        description="Zero-trust enforcement level"
    )
    
    # Default action for unknown traffic
    # Impact: DENY = secure but may block legitimate traffic
    # ALLOW = compatible but security risk
    default_action: str = Field(
        default="DENY",
        regex="^(ALLOW|DENY|INSPECT)$",
        description="Default action for unclassified traffic"
    )
    
    # Session encryption requirement
    # Impact: Enforcing encryption adds 5-10% CPU overhead but ensures confidentiality
    require_encryption: bool = Field(
        default=True,
        description="Require encrypted sessions"
    )
    
    # Maximum authentication attempts
    # Impact: Lower = more secure but may lock out legitimate users
    max_auth_attempts: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum authentication attempts before lockout"
    )
    
    # Authentication timeout in seconds
    # Impact: Shorter = more secure but frequent re-authentication
    auth_timeout: int = Field(
        default=900,  # 15 minutes
        ge=60,
        le=7200,
        description="Authentication session timeout"
    )
    
    # IP reputation checking
    # Impact: Adds 10-20ms latency per new connection but blocks known threats
    ip_reputation_check: bool = Field(
        default=True,
        description="Enable IP reputation checking"
    )
    
    # DNS filtering
    # Impact: Adds 5-10ms per DNS query but prevents malicious domains
    dns_filtering: bool = Field(
        default=True,
        description="Enable DNS-based filtering"
    )
    
    # Rate limiting per IP (requests per minute)
    # Impact: Prevents DoS but may affect legitimate high-volume clients
    rate_limit_per_ip: int = Field(
        default=1000,
        ge=10,
        le=100000,
        description="Maximum requests per minute per IP"
    )
    
    # Quarantine duration for suspicious hosts (seconds)
    # Impact: Longer = better protection but may impact false positives
    quarantine_duration: int = Field(
        default=3600,  # 1 hour
        ge=60,
        le=86400,
        description="Quarantine duration for suspicious hosts"
    )
    
    # Enable behavioral analysis
    # Impact: Uses 30-40% more CPU but detects sophisticated attacks
    behavioral_analysis: bool = Field(
        default=True,
        description="Enable behavioral analysis"
    )
    
    class Config:
        env_prefix = "SECURITY_"


class LoggingConfig(BaseSettings):
    """
    Logging configuration for debugging and auditing.
    
    Controls log verbosity, storage, and rotation policies.
    """
    
    # Log level
    # Impact: DEBUG = verbose (10x more I/O), INFO = balanced, ERROR = minimal
    log_level: str = Field(
        default="INFO",
        regex="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$",
        description="Logging level"
    )
    
    # Log format
    # Impact: JSON = structured (better for analysis but 2x size)
    # TEXT = human-readable (smaller but harder to parse)
    log_format: str = Field(
        default="JSON",
        regex="^(JSON|TEXT)$",
        description="Log output format"
    )
    
    # Log buffer size in KB
    # Impact: Larger buffer = fewer writes (better performance) but potential data loss
    log_buffer_size: int = Field(
        default=64,
        ge=1,
        le=1024,
        description="Log buffer size in KB"
    )
    
    # Log rotation size in MB
    # Impact: Smaller = more files but prevents huge files
    log_rotation_size: int = Field(
        default=100,
        ge=1,
        le=1024,
        description="Log file rotation size in MB"
    )
    
    # Log retention days
    # Impact: Longer retention = more disk space but better forensics
    log_retention_days: int = Field(
        default=30,
        ge=1,
        le=365,
        description="Log retention period in days"
    )
    
    # Enable performance logging
    # Impact: Adds 5-10% overhead but provides performance metrics
    performance_logging: bool = Field(
        default=True,
        description="Enable performance metrics logging"
    )
    
    # Enable audit logging
    # Impact: Critical for compliance but adds I/O overhead
    audit_logging: bool = Field(
        default=True,
        description="Enable security audit logging"
    )
    
    # Async logging
    # Impact: Better performance but potential message loss on crash
    async_logging: bool = Field(
        default=True,
        description="Enable asynchronous logging"
    )
    
    # Syslog integration
    # Impact: Centralizes logs but adds network overhead
    syslog_enabled: bool = Field(
        default=False,
        description="Enable syslog forwarding"
    )
    
    syslog_host: Optional[str] = Field(
        default=None,
        description="Syslog server hostname"
    )
    
    syslog_port: int = Field(
        default=514,
        ge=1,
        le=65535,
        description="Syslog server port"
    )
    
    class Config:
        env_prefix = "LOG_"


class RedisCacheConfig(BaseSettings):
    """
    Redis cache configuration for performance optimization.
    
    Controls caching behavior and memory management.
    """
    
    # Redis connection URL
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL"
    )
    
    # Connection pool size
    # Impact: More connections = better concurrency but more memory
    # Rule of thumb: 2 * worker_threads
    pool_size: int = Field(
        default=20,
        ge=1,
        le=1000,
        description="Redis connection pool size"
    )
    
    # Maximum connections
    # Impact: Hard limit to prevent connection exhaustion
    max_connections: int = Field(
        default=50,
        ge=10,
        le=10000,
        description="Maximum Redis connections"
    )
    
    # Cache TTL in seconds
    # Impact: Longer TTL = better hit rate but stale data risk
    # Shorter TTL = fresh data but more cache misses
    default_ttl: int = Field(
        default=300,  # 5 minutes
        ge=1,
        le=86400,
        description="Default cache TTL in seconds"
    )
    
    # Cache key prefix
    # Impact: Prevents collisions in shared Redis instances
    key_prefix: str = Field(
        default="ztna:",
        description="Cache key prefix"
    )
    
    # Enable cache compression
    # Impact: Reduces memory 60-70% but adds CPU overhead (5-10%)
    compression: bool = Field(
        default=True,
        description="Enable cache compression"
    )
    
    # Compression threshold in bytes
    # Impact: Only compress large values to optimize CPU usage
    compression_threshold: int = Field(
        default=1024,
        ge=64,
        le=1048576,
        description="Minimum size for compression in bytes"
    )
    
    # Max memory for cache in MB
    # Impact: Limits cache size to prevent OOM
    max_memory: int = Field(
        default=1024,  # 1GB
        ge=64,
        le=65536,
        description="Maximum memory for cache in MB"
    )
    
    # Eviction policy
    # Impact: LRU = keeps hot data; LFU = keeps frequently used
    # RANDOM = unpredictable but fast
    eviction_policy: str = Field(
        default="allkeys-lru",
        regex="^(noeviction|allkeys-lru|allkeys-lfu|volatile-lru|volatile-lfu|allkeys-random)$",
        description="Cache eviction policy"
    )
    
    # Enable cache warming
    # Impact: Preloads critical data but increases startup time
    cache_warming: bool = Field(
        default=True,
        description="Enable cache warming on startup"
    )
    
    # Pipeline batch size
    # Impact: Larger batches = fewer round trips but more memory
    pipeline_batch_size: int = Field(
        default=100,
        ge=1,
        le=10000,
        description="Redis pipeline batch size"
    )
    
    class Config:
        env_prefix = "REDIS_"


class APIRateLimitConfig(BaseSettings):
    """
    API rate limiting configuration for DDoS protection.
    
    Controls request throttling and burst handling.
    """
    
    # Global rate limit (requests per second)
    # Impact: Protects against DDoS but may limit legitimate traffic
    global_rate_limit: int = Field(
        default=10000,
        ge=10,
        le=1000000,
        description="Global requests per second limit"
    )
    
    # Per-user rate limit (requests per minute)
    # Impact: Prevents single user abuse
    per_user_limit: int = Field(
        default=1000,
        ge=1,
        le=100000,
        description="Per-user requests per minute"
    )
    
    # Per-IP rate limit (requests per minute)
    # Impact: Prevents IP-based attacks
    per_ip_limit: int = Field(
        default=500,
        ge=1,
        le=100000,
        description="Per-IP requests per minute"
    )
    
    # Burst allowance
    # Impact: Allows temporary spikes but prevents sustained abuse
    burst_multiplier: float = Field(
        default=1.5,
        ge=1.0,
        le=5.0,
        description="Burst allowance multiplier"
    )
    
    # Rate limit window in seconds
    # Impact: Shorter = more granular control but more overhead
    window_size: int = Field(
        default=60,
        ge=1,
        le=3600,
        description="Rate limit window in seconds"
    )
    
    # Enable adaptive rate limiting
    # Impact: Dynamically adjusts limits based on load (CPU intensive)
    adaptive_limiting: bool = Field(
        default=True,
        description="Enable adaptive rate limiting"
    )
    
    # Whitelist IPs (no rate limiting)
    # Impact: Allows trusted sources unlimited access
    whitelist_ips: List[str] = Field(
        default_factory=list,
        description="IPs exempt from rate limiting"
    )
    
    # Rate limit response delay in ms
    # Impact: Slows down attackers without dropping connections
    response_delay: int = Field(
        default=100,
        ge=0,
        le=5000,
        description="Delay for rate-limited requests in ms"
    )
    
    # Enable distributed rate limiting
    # Impact: Consistent limits across multiple instances (adds latency)
    distributed: bool = Field(
        default=True,
        description="Enable distributed rate limiting"
    )
    
    # Rate limit storage backend
    # Impact: REDIS = distributed but network overhead
    # MEMORY = fast but per-instance only
    storage_backend: str = Field(
        default="REDIS",
        regex="^(REDIS|MEMORY)$",
        description="Rate limit storage backend"
    )
    
    class Config:
        env_prefix = "RATELIMIT_"


class ApplicationConfig(BaseSettings):
    """
    Main application configuration aggregating all settings.
    
    Provides environment-based configuration management.
    """
    
    # Application environment
    # Impact: Determines which settings to load and security posture
    environment: Environment = Field(
        default=Environment.DEVELOPMENT,
        description="Application environment"
    )
    
    # Application name
    app_name: str = Field(
        default="Zero-Trust Network Mesh Analyzer",
        description="Application name"
    )
    
    # Application version
    version: str = Field(
        default="1.0.0",
        description="Application version"
    )
    
    # Debug mode
    # Impact: Enables verbose output and debugging endpoints (security risk)
    debug: bool = Field(
        default=False,
        description="Enable debug mode"
    )
    
    # Secret key for cryptographic operations
    # Impact: Critical for security; must be unique per deployment
    secret_key: SecretStr = Field(
        default=SecretStr("change-me-in-production"),
        min_length=32,
        description="Secret key for cryptographic operations"
    )
    
    # Database URL
    database_url: str = Field(
        default="postgresql://user:pass@localhost/ztna",
        description="Database connection URL"
    )
    
    # Component configurations
    network: NetworkInterfaceConfig = Field(
        default_factory=NetworkInterfaceConfig,
        description="Network interface settings"
    )
    
    performance: PerformanceTuningConfig = Field(
        default_factory=PerformanceTuningConfig,
        description="Performance tuning parameters"
    )
    
    ml: MLModelConfig = Field(
        default_factory=MLModelConfig,
        description="Machine learning settings"
    )
    
    security: SecurityPolicyConfig = Field(
        default_factory=SecurityPolicyConfig,
        description="Security policy defaults"
    )
    
    logging: LoggingConfig = Field(
        default_factory=LoggingConfig,
        description="Logging configuration"
    )
    
    redis: RedisCacheConfig = Field(
        default_factory=RedisCacheConfig,
        description="Redis cache settings"
    )
    
    rate_limit: APIRateLimitConfig = Field(
        default_factory=APIRateLimitConfig,
        description="API rate limiting configuration"
    )
    
    @root_validator
    def validate_environment_settings(cls, values):
        """Apply environment-specific settings."""
        env = values.get("environment")
        
        if env == Environment.PRODUCTION:
            # Production overrides for security and performance
            values["debug"] = False
            if values.get("security"):
                values["security"].enforcement_level = "STRICT"
                values["security"].require_encryption = True
            if values.get("logging"):
                values["logging"].log_level = "WARNING"
            if values.get("performance"):
                values["performance"].worker_threads = os.cpu_count() - 2
                
        elif env == Environment.STAGING:
            # Staging configuration
            if values.get("logging"):
                values["logging"].log_level = "INFO"
            if values.get("security"):
                values["security"].enforcement_level = "MODERATE"
                
        elif env == Environment.DEVELOPMENT:
            # Development configuration
            values["debug"] = True
            if values.get("logging"):
                values["logging"].log_level = "DEBUG"
            if values.get("security"):
                values["security"].enforcement_level = "PERMISSIVE"
        
        return values
    
    @validator("secret_key")
    def validate_secret_key(cls, v, values):
        """Ensure secret key is changed in production."""
        env = values.get("environment")
        if env == Environment.PRODUCTION and v.get_secret_value() == "change-me-in-production":
            raise ValueError("Secret key must be changed for production deployment")
        return v
    
    class Config:
        env_prefix = "ZTNA_"
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


def load_config(environment: Optional[str] = None) -> ApplicationConfig:
    """
    Load configuration for specified environment.
    
    Args:
        environment: Target environment (dev/staging/prod)
        
    Returns:
        Validated application configuration
    """
    env = environment or os.getenv("ZTNA_ENVIRONMENT", "development")
    
    # Map string to enum
    env_map = {
        "dev": Environment.DEVELOPMENT,
        "development": Environment.DEVELOPMENT,
        "staging": Environment.STAGING,
        "prod": Environment.PRODUCTION,
        "production": Environment.PRODUCTION,
    }
    
    env_enum = env_map.get(env.lower(), Environment.DEVELOPMENT)
    
    return ApplicationConfig(environment=env_enum)


# Global configuration instance
config = load_config()


# Environment-specific configuration presets
DEVELOPMENT_CONFIG = {
    "debug": True,
    "security": {
        "enforcement_level": "PERMISSIVE",
        "default_action": "INSPECT",
        "rate_limit_per_ip": 10000,
    },
    "logging": {
        "log_level": "DEBUG",
        "performance_logging": True,
    },
    "performance": {
        "worker_threads": 4,
        "packet_buffer_size": 16777216,  # 16MB
    },
}

STAGING_CONFIG = {
    "debug": False,
    "security": {
        "enforcement_level": "MODERATE",
        "default_action": "INSPECT",
        "rate_limit_per_ip": 5000,
    },
    "logging": {
        "log_level": "INFO",
        "audit_logging": True,
    },
    "performance": {
        "worker_threads": 8,
        "packet_buffer_size": 33554432,  # 32MB
    },
}

PRODUCTION_CONFIG = {
    "debug": False,
    "security": {
        "enforcement_level": "STRICT",
        "default_action": "DENY",
        "require_encryption": True,
        "rate_limit_per_ip": 1000,
        "behavioral_analysis": True,
    },
    "logging": {
        "log_level": "WARNING",
        "audit_logging": True,
        "syslog_enabled": True,
    },
    "performance": {
        "worker_threads": os.cpu_count() - 2 if os.cpu_count() else 8,
        "packet_buffer_size": 67108864,  # 64MB
        "numa_optimization": True,
    },
    "ml": {
        "anomaly_threshold": 0.9,
        "threat_score_threshold": 0.8,
        "online_learning": True,
    },
}