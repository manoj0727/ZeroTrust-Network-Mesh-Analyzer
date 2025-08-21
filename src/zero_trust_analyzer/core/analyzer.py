"""Main network analyzer module."""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime

from scapy.all import sniff, IP, TCP, UDP
import numpy as np
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class NetworkMetrics(BaseModel):
    """Network performance metrics."""
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    packets_captured: int = 0
    bytes_processed: int = 0
    protocols: Dict[str, int] = Field(default_factory=dict)
    top_talkers: List[str] = Field(default_factory=list)
    anomalies_detected: int = 0
    threat_score: float = 0.0


@dataclass
class AnalysisConfig:
    """Configuration for network analysis."""
    
    interface: str = "eth0"
    capture_filter: str = "tcp or udp"
    packet_count: int = 0  # 0 for continuous
    timeout: Optional[int] = None
    buffer_size: int = 1048576
    enable_ml: bool = True
    strict_mode: bool = False


class NetworkAnalyzer:
    """Main network analyzer for Zero-Trust architecture."""
    
    def __init__(self, config: Optional[AnalysisConfig] = None):
        """Initialize the network analyzer.
        
        Args:
            config: Analysis configuration
        """
        self.config = config or AnalysisConfig()
        self.metrics = NetworkMetrics()
        self._running = False
        self._packet_buffer: List[Any] = []
        
    async def start_analysis(self) -> None:
        """Start network analysis."""
        logger.info(f"Starting network analysis on {self.config.interface}")
        self._running = True
        
        try:
            await self._capture_packets()
        except KeyboardInterrupt:
            logger.info("Analysis interrupted by user")
        finally:
            await self.stop_analysis()
    
    async def stop_analysis(self) -> None:
        """Stop network analysis."""
        logger.info("Stopping network analysis")
        self._running = False
        await self._generate_report()
    
    async def _capture_packets(self) -> None:
        """Capture and analyze network packets."""
        def packet_handler(packet):
            if not self._running:
                return
            
            self.metrics.packets_captured += 1
            
            if IP in packet:
                self.metrics.bytes_processed += len(packet)
                
                # Track protocols
                if TCP in packet:
                    self.metrics.protocols["TCP"] = self.metrics.protocols.get("TCP", 0) + 1
                elif UDP in packet:
                    self.metrics.protocols["UDP"] = self.metrics.protocols.get("UDP", 0) + 1
                
                # Store packet for ML analysis
                if self.config.enable_ml:
                    self._packet_buffer.append(packet)
        
        # Start packet sniffing
        sniff(
            iface=self.config.interface,
            filter=self.config.capture_filter,
            prn=packet_handler,
            count=self.config.packet_count,
            timeout=self.config.timeout,
            store=False
        )
    
    async def _generate_report(self) -> Dict[str, Any]:
        """Generate analysis report.
        
        Returns:
            Analysis report dictionary
        """
        report = {
            "timestamp": self.metrics.timestamp.isoformat(),
            "duration": (datetime.utcnow() - self.metrics.timestamp).total_seconds(),
            "packets_captured": self.metrics.packets_captured,
            "bytes_processed": self.metrics.bytes_processed,
            "protocols": self.metrics.protocols,
            "threat_score": self.metrics.threat_score,
            "anomalies_detected": self.metrics.anomalies_detected
        }
        
        logger.info(f"Analysis complete: {report}")
        return report
    
    def get_metrics(self) -> NetworkMetrics:
        """Get current network metrics.
        
        Returns:
            Current network metrics
        """
        return self.metrics