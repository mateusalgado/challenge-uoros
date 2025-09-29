"""
Base Connector - Common interface for all connectors
Implements Adapter pattern to ensure compatibility between systems
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import pandas as pd
from datetime import datetime


class BaseConnector(ABC):
    """
    Base interface for all SDTI connectors.
    
    All connectors must implement this interface to ensure
    compatibility and allow transparent migrations between systems.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initializes the connector with specific configurations.
        
        Args:
            config: Dictionary with connection configurations
        """
        self.config = config
        self.connection = None
        self.last_sync = None
    
    @abstractmethod
    def connect(self) -> bool:
        """
        Establishes connection with external system.
        
        Returns:
            bool: True if connection was successful
        """
        pass
    
    @abstractmethod
    def disconnect(self) -> bool:
        """
        Closes connection with external system.
        
        Returns:
            bool: True if disconnection was successful
        """
        pass
    
    @abstractmethod
    def fetch(self, query_params: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
        """
        Fetches data from external system.
        
        Args:
            query_params: Parameters to filter/limit the search
            
        Returns:
            pd.DataFrame: Data normalized to UDM format
        """
        pass
    
    @abstractmethod
    def push(self, data: pd.DataFrame) -> bool:
        """
        Sends data to external system.
        
        Args:
            data: DataFrame with data in UDM format
            
        Returns:
            bool: True if send was successful
        """
        pass
    
    @abstractmethod
    def validate_connection(self) -> bool:
        """
        Validates if connection is active and functional.
        
        Returns:
            bool: True if connection is valid
        """
        pass
    
    def get_last_sync(self) -> Optional[datetime]:
        """
        Returns timestamp of last synchronization.
        
        Returns:
            datetime: Timestamp of last sync or None
        """
        return self.last_sync
    
    def update_sync_timestamp(self):
        """Updates timestamp of last synchronization."""
        self.last_sync = datetime.now()
    
    def get_connector_info(self) -> Dict[str, Any]:
        """
        Returns information about the connector.
        
        Returns:
            Dict with connector metadata
        """
        return {
            "name": self.__class__.__name__,
            "type": self.config.get("type", "unknown"),
            "version": self.config.get("version", "1.0.0"),
            "last_sync": self.last_sync,
            "status": "connected" if self.connection else "disconnected"
        }
