"""
Bank Connector - Connects to banking APIs and CSV files
Implements BaseConnector interface for transparent integration
"""

import pandas as pd
import requests
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import logging
import csv
import os
from .base_connector import BaseConnector


class BankConnector(BaseConnector):
    """
    Connector for banking systems via API or CSV files.
    
    Supports multiple banks and normalizes data to UDM format.
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.api_url = config.get("api_url", "")
        self.api_key = config.get("api_key", "")
        self.csv_path = config.get("csv_path", "")
        self.bank_name = config.get("bank_name", "Unknown")
        self.logger = logging.getLogger(__name__)
    
    def connect(self) -> bool:
        """Validates connection configuration."""
        try:
            if self.api_url and self.api_key:
                # Test API connection
                response = requests.get(
                    f"{self.api_url}/health",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    timeout=10
                )
                self.connection = response.status_code == 200
                
            elif self.csv_path and os.path.exists(self.csv_path):
                # Validate CSV file
                self.connection = True
                
            else:
                self.connection = False
                self.logger.warning("No banking data source configured")
            
            if self.connection:
                self.logger.info(f"Connection with {self.bank_name} established")
            
            return self.connection
            
        except Exception as e:
            self.logger.error(f"Error connecting to {self.bank_name}: {e}")
            return False
    
    def disconnect(self) -> bool:
        """Closes connection (not applicable for APIs/CSV)."""
        self.connection = None
        return True
    
    def validate_connection(self) -> bool:
        """Validates if connection is active."""
        return self.connection is not None
    
    def fetch(self, query_params: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
        """
        Fetches banking data and normalizes to UDM.
        
        Args:
            query_params: Date filters, transaction type, etc.
            
        Returns:
            DataFrame normalized to UDM format
        """
        if not self.validate_connection():
            raise ConnectionError(f"Connection with {self.bank_name} is not active")
        
        try:
            if self.api_url and self.api_key:
                df = self._fetch_from_api(query_params)
            elif self.csv_path:
                df = self._fetch_from_csv(query_params)
            else:
                raise ValueError("No data source configured")
            
            # Normalize to UDM
            udm_data = self._normalize_to_udm(df)
            
            self.update_sync_timestamp()
            self.logger.info(f"Fetched {len(udm_data)} records from {self.bank_name}")
            
            return udm_data
            
        except Exception as e:
            self.logger.error(f"Error fetching data from {self.bank_name}: {e}")
            raise
    
    def push(self, data: pd.DataFrame) -> bool:
        """
        Sends data to bank (future implementation).
        
        Args:
            data: DataFrame in UDM format
            
        Returns:
            bool: True if send was successful
        """
        # Future implementation for banking data sending
        self.logger.warning("Push to bank not implemented yet")
        return False
    
    def _fetch_from_api(self, query_params: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
        """Fetches data via banking API."""
        headers = {"Authorization": f"Bearer {self.api_key}"}
        
        # Query parameters
        params = {}
        if query_params:
            params.update(query_params)
        
        # Fetch transactions
        response = requests.get(
            f"{self.api_url}/transactions",
            headers=headers,
            params=params,
            timeout=30
        )
        response.raise_for_status()
        
        data = response.json()
        return pd.DataFrame(data.get("transactions", []))
    
    def _fetch_from_csv(self, query_params: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
        """Fetches data from CSV file."""
        df = pd.read_csv(self.csv_path)
        
        # Convert date column to datetime
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
        
        # Apply filters if provided
        if query_params:
            if "start_date" in query_params:
                start_date = pd.to_datetime(query_params["start_date"])
                df = df[df['date'] >= start_date]
            if "end_date" in query_params:
                end_date = pd.to_datetime(query_params["end_date"])
                df = df[df['date'] <= end_date]
            if "min_amount" in query_params:
                df = df[df['amount'] >= query_params["min_amount"]]
        
        return df
    
    def _normalize_to_udm(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalizes banking data to UDM format.
        
        Args:
            df: DataFrame with banking data
            
        Returns:
            DataFrame normalized to UDM format
        """
        udm_data = pd.DataFrame()
        
        # Map columns to UDM (adjust according to bank structure)
        udm_data['id'] = df.get('transaction_id', df.index)
        udm_data['date'] = pd.to_datetime(df.get('date', df.get('transaction_date')))
        udm_data['amount'] = pd.to_numeric(df.get('amount', df.get('value')), errors='coerce').fillna(0.0)
        udm_data['description'] = df.get('description', df.get('memo', '')).fillna('').astype(str)
        udm_data['type'] = df.get('type', 'bank_transaction').fillna('bank_transaction').astype(str)
        udm_data['reference'] = df.get('reference', df.get('transaction_id')).fillna('').astype(str)
        udm_data['status'] = df.get('status', 'completed').fillna('completed').astype(str)
        udm_data['source_system'] = self.bank_name
        udm_data['created_at'] = datetime.now()
        udm_data['updated_at'] = datetime.now()
        
        # Add bank-specific fields
        udm_data['account_number'] = df.get('account_number', '').fillna('').astype(str)
        udm_data['bank_code'] = df.get('bank_code', '').fillna('').astype(str)
        udm_data['is_reconciled'] = df.get('is_reconciled', False).fillna(False)
        
        return udm_data
    
    def get_unreconciled_transactions(self, min_amount: float = 10000.0) -> pd.DataFrame:
        """
        Fetches unreconciled transactions above minimum amount.
        
        Args:
            min_amount: Minimum amount to filter transactions
            
        Returns:
            DataFrame with unreconciled transactions
        """
        query_params = {
            "min_amount": min_amount,
            "is_reconciled": False
        }
        
        return self.fetch(query_params)
    
    def calculate_total_unreconciled(self, min_amount: float = 10000.0) -> float:
        """
        Calculates total of unreconciled transactions.
        
        Args:
            min_amount: Minimum amount to filter transactions
            
        Returns:
            float: Total of unreconciled transactions
        """
        unreconciled = self.get_unreconciled_transactions(min_amount)
        return unreconciled['amount'].sum() if not unreconciled.empty else 0.0
