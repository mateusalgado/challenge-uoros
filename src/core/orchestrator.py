"""
Orchestrator - Orchestrates integration between all connectors
Manages data flow and ensures synchronization between systems
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
import asyncio

from ..connectors.base_connector import BaseConnector
from ..connectors.bank_connector import BankConnector
from ..connectors.excel_connector import ExcelConnector

# Import Sage50Connector only if available
try:
    from ..connectors.sage50_connector import Sage50Connector
    SAGE50_AVAILABLE = True
except ImportError:
    SAGE50_AVAILABLE = False
    Sage50Connector = None
from .unified_model import UDMTransaction, UDMNormalizer
from .events import EventBus


class SDTIOrchestrator:
    """
    Main SDTI Orchestrator.
    
    Manages all connectors and coordinates data synchronization
    between different systems, ensuring transparent migrations.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initializes the orchestrator with configurations.
        
        Args:
            config: Connector and system configurations
        """
        self.config = config
        self.connectors: Dict[str, BaseConnector] = {}
        self.event_bus = EventBus()
        self.logger = logging.getLogger(__name__)
        
        # Initialize connectors
        self._initialize_connectors()
    
    def _initialize_connectors(self):
        """Initializes all configured connectors."""
        connector_configs = self.config.get("connectors", {})
        
        # Mapping of connector types to classes
        connector_classes = {
            "bank": BankConnector,
            "excel": ExcelConnector,
        }
        
        # Add Sage50Connector only if available
        if SAGE50_AVAILABLE:
            connector_classes["sage50"] = Sage50Connector
        
        for name, config in connector_configs.items():
            connector_type = config.get("type")
            if connector_type in connector_classes:
                try:
                    connector = connector_classes[connector_type](config)
                    self.connectors[name] = connector
                    self.logger.info(f"Connector {name} ({connector_type}) initialized")
                except Exception as e:
                    self.logger.error(f"Error initializing connector {name}: {e}")
            else:
                self.logger.warning(f"Unsupported connector type: {connector_type}")
    
    def connect_all(self) -> Dict[str, bool]:
        """
        Connects all connectors.
        
        Returns:
            Dict with connection status of each connector
        """
        results = {}
        
        for name, connector in self.connectors.items():
            try:
                results[name] = connector.connect()
                if results[name]:
                    self.logger.info(f"Connector {name} connected successfully")
                else:
                    self.logger.error(f"Failed to connect connector {name}")
            except Exception as e:
                self.logger.error(f"Error connecting {name}: {e}")
                results[name] = False
        
        return results
    
    def disconnect_all(self) -> Dict[str, bool]:
        """
        Disconnects all connectors.
        
        Returns:
            Dict with disconnection status of each connector
        """
        results = {}
        
        for name, connector in self.connectors.items():
            try:
                results[name] = connector.disconnect()
                if results[name]:
                    self.logger.info(f"Connector {name} disconnected successfully")
            except Exception as e:
                self.logger.error(f"Error disconnecting {name}: {e}")
                results[name] = False
        
        return results
    
    def sync_all_systems(self, query_params: Optional[Dict[str, Any]] = None) -> Dict[str, pd.DataFrame]:
        """
        Synchronizes data from all systems.
        
        Args:
            query_params: Parameters to filter data
            
        Returns:
            Dict with DataFrames from each system
        """
        results = {}
        
        # Execute synchronization in parallel
        with ThreadPoolExecutor(max_workers=len(self.connectors)) as executor:
            future_to_connector = {
                executor.submit(self._sync_connector, name, connector, query_params): name
                for name, connector in self.connectors.items()
            }
            
            for future in as_completed(future_to_connector):
                connector_name = future_to_connector[future]
                try:
                    results[connector_name] = future.result()
                    self.logger.info(f"Synchronization of {connector_name} completed")
                except Exception as e:
                    self.logger.error(f"Error in synchronization of {connector_name}: {e}")
                    results[connector_name] = pd.DataFrame()
        
        # Emit synchronization event
        self.event_bus.emit("sync_completed", {
            "timestamp": datetime.now(),
            "results": {name: len(df) for name, df in results.items()}
        })
        
        return results
    
    def _sync_connector(self, name: str, connector: BaseConnector, query_params: Optional[Dict[str, Any]]) -> pd.DataFrame:
        """
        Synchronizes a specific connector.
        
        Args:
            name: Connector name
            connector: Connector instance
            query_params: Query parameters
            
        Returns:
            DataFrame with synchronized data
        """
        try:
            if not connector.validate_connection():
                self.logger.warning(f"Connector {name} is not connected, trying to reconnect...")
                if not connector.connect():
                    raise ConnectionError(f"Could not connect {name}")
            
            data = connector.fetch(query_params)
            self.logger.info(f"Connector {name} synchronized: {len(data)} records")
            return data
            
        except Exception as e:
            self.logger.error(f"Error synchronizing {name}: {e}")
            return pd.DataFrame()
    
    def get_unified_data(self, query_params: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
        """
        Gets unified data from all systems.
        
        Args:
            query_params: Parameters to filter data
            
        Returns:
            DataFrame unified in UDM format
        """
        # Synchronize all systems
        system_data = self.sync_all_systems(query_params)
        
        # Unify data
        unified_data = pd.DataFrame()
        
        for system_name, df in system_data.items():
            if not df.empty:
                # Ensure it has source_system column
                if 'source_system' not in df.columns:
                    df['source_system'] = system_name
                
                unified_data = pd.concat([unified_data, df], ignore_index=True)
        
        # Normalize to UDM
        if not unified_data.empty:
            unified_data = self._normalize_to_udm(unified_data)
            # Clean NaN values that cause JSON serialization problems
            unified_data = self._clean_nan_values(unified_data)
        
        self.logger.info(f"Unified data: {len(unified_data)} records from {len(system_data)} systems")
        return unified_data
    
    def _normalize_to_udm(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalizes DataFrame to UDM format.
        
        Args:
            df: DataFrame with data from multiple systems
            
        Returns:
            DataFrame normalized to UDM format
        """
        # Ensure required columns
        required_columns = ['id', 'date', 'amount', 'description', 'type', 'source_system']
        
        for col in required_columns:
            if col not in df.columns:
                if col == 'id':
                    df[col] = df.index.astype(str)
                elif col == 'date':
                    df[col] = datetime.now()
                elif col == 'amount':
                    df[col] = 0.0
                elif col == 'description':
                    df[col] = ''
                elif col == 'type':
                    df[col] = 'transaction'
                elif col == 'source_system':
                    df[col] = 'unknown'
        
        # Add timestamps if they don't exist
        if 'created_at' not in df.columns:
            df['created_at'] = datetime.now()
        if 'updated_at' not in df.columns:
            df['updated_at'] = datetime.now()
        
        return df
    
    def _clean_nan_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Cleans NaN values that cause JSON serialization problems.
        
        Args:
            df: DataFrame with possible NaN values
            
        Returns:
            DataFrame with NaN values replaced by default values
        """
        # Replace NaN in numeric columns with 0
        numeric_columns = df.select_dtypes(include=[np.number]).columns
        for col in numeric_columns:
            df[col] = df[col].fillna(0.0)
        
        # Replace NaN in string columns with empty string
        string_columns = df.select_dtypes(include=['object']).columns
        for col in string_columns:
            df[col] = df[col].fillna('')
        
        # Replace NaN in boolean columns with False
        bool_columns = df.select_dtypes(include=['bool']).columns
        for col in bool_columns:
            df[col] = df[col].fillna(False)
        
        return df
    
    def migrate_connector(self, old_connector_name: str, new_connector_name: str, new_config: Dict[str, Any]):
        """
        Migrates from one connector to another (e.g.: Sage50 → SAP).
        
        Args:
            old_connector_name: Old connector name
            new_connector_name: New connector name
            new_config: New connector configuration
        """
        try:
            # Disconnect old connector
            if old_connector_name in self.connectors:
                self.connectors[old_connector_name].disconnect()
                del self.connectors[old_connector_name]
                self.logger.info(f"Old connector {old_connector_name} removed")
            
            # Add new connector
            connector_type = new_config.get("type")
            if connector_type == "sage50" and SAGE50_AVAILABLE:
                new_connector = Sage50Connector(new_config)
            elif connector_type == "bank":
                new_connector = BankConnector(new_config)
            elif connector_type == "excel":
                new_connector = ExcelConnector(new_config)
            else:
                raise ValueError(f"Unsupported connector type: {connector_type}")
            
            # Connect new connector
            if new_connector.connect():
                self.connectors[new_connector_name] = new_connector
                self.logger.info(f"Migration completed: {old_connector_name} → {new_connector_name}")
                
                # Emit migration event
                self.event_bus.emit("connector_migrated", {
                    "old_connector": old_connector_name,
                    "new_connector": new_connector_name,
                    "timestamp": datetime.now()
                })
            else:
                raise ConnectionError(f"Failed to connect new connector {new_connector_name}")
                
        except Exception as e:
            self.logger.error(f"Error in connector migration: {e}")
            raise
    
    def get_connector_status(self) -> Dict[str, Dict[str, Any]]:
        """
        Gets status of all connectors.
        
        Returns:
            Dict with status information for each connector
        """
        status = {}
        
        for name, connector in self.connectors.items():
            try:
                status[name] = {
                    "connected": connector.validate_connection(),
                    "info": connector.get_connector_info(),
                    "last_sync": connector.get_last_sync()
                }
            except Exception as e:
                status[name] = {
                    "connected": False,
                    "error": str(e),
                    "last_sync": None
                }
        
        return status
    
    def calculate_tax_risk_ratio(self, start_date: datetime, end_date: datetime) -> float:
        """
        Calculates the Tax Risk Ratio (TRR) combining ERP + Bank + Excel data.
        
        TRR = (Σ transactions > €10k not reconciled in bank) 
              / (Σ declared revenue in ERP)
              * adjustment based on history (Excel)
        
        Args:
            start_date: Start date of the period
            end_date: End date of the period
            
        Returns:
            float: Tax Risk Ratio (0.0 to 1.0+)
        """
        try:
            query_params = {
                "start_date": start_date,
                "end_date": end_date
            }
            
            # Fetch data from all systems
            system_data = self.sync_all_systems(query_params)
            
            # Calculate unreconciled bank transactions
            bank_data = system_data.get("bank", pd.DataFrame())
            if not bank_data.empty:
                unreconciled_amount = bank_data[
                    (bank_data['amount'] > 10000) & 
                    (bank_data.get('is_reconciled', False) == False)
                ]['amount'].sum()
            else:
                unreconciled_amount = 0.0
            
            # Calculate declared revenue in ERP
            erp_data = system_data.get("sage50", pd.DataFrame())
            if not erp_data.empty:
                declared_revenue = erp_data[
                    erp_data['type'].str.contains('invoice|sale|receipt', case=False, na=False)
                ]['amount'].sum()
            else:
                declared_revenue = 1.0  # Avoid division by zero
            
            # Get historical adjustment from Excel
            excel_data = system_data.get("excel", pd.DataFrame())
            historical_adjustment = 1.0
            if not excel_data.empty:
                # Find adjustment factor based on history
                historical_factors = excel_data[
                    excel_data['type'] == 'historical_adjustment'
                ]
                if not historical_factors.empty:
                    historical_adjustment = historical_factors['amount'].mean()
            
            # Calculate TRR
            trr = (unreconciled_amount / declared_revenue) * historical_adjustment
            
            self.logger.info(f"TRR calculated: {trr:.4f} (Unreconciled: €{unreconciled_amount:,.2f}, Revenue: €{declared_revenue:,.2f})")
            
            return trr
            
        except Exception as e:
            self.logger.error(f"Error calculating TRR: {e}")
            return 0.0
    
    def check_tax_risk_alert(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """
        Checks if there is a tax risk alert based on TRR.
        
        Args:
            start_date: Start date of the period
            end_date: End date of the period
            
        Returns:
            Dict with alert information
        """
        trr = self.calculate_tax_risk_ratio(start_date, end_date)
        threshold = 0.15
        
        alert = {
            "trr": trr,
            "threshold": threshold,
            "is_alert": trr > threshold,
            "risk_level": "HIGH" if trr > threshold else "LOW",
            "message": f"Tax Risk Ratio: {trr:.4f} {'(ALERT!)' if trr > threshold else '(Normal)'}",
            "timestamp": datetime.now()
        }
        
        if alert["is_alert"]:
            self.event_bus.emit("tax_risk_alert", alert)
            self.logger.warning(f"TAX RISK ALERT: TRR = {trr:.4f}")
        
        return alert
