"""
Excel Connector - Connects to Excel files for historical data and forecasts
Implements BaseConnector interface for transparent integration
"""

import pandas as pd
from typing import Dict, Any, Optional
from datetime import datetime
import logging
import os
from .base_connector import BaseConnector


class ExcelConnector(BaseConnector):
    """
    Connector for Excel files.
    
    Reads historical data, forecasts and configurations from Excel files
    and normalizes to UDM format.
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.file_path = config.get("file_path", "")
        self.sheet_name = config.get("sheet_name", 0)
        self.data_type = config.get("data_type", "historical")  # historical, forecast, config
        self.logger = logging.getLogger(__name__)
    
    def connect(self) -> bool:
        """Validates if Excel file exists and is accessible."""
        try:
            if not self.file_path or not os.path.exists(self.file_path):
                self.logger.error(f"Excel file not found: {self.file_path}")
                return False
            
            # Test if file can be read
            test_df = pd.read_excel(self.file_path, sheet_name=self.sheet_name, nrows=1)
            self.connection = True
            self.logger.info(f"Excel connection established: {self.file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error connecting to Excel: {e}")
            return False
    
    def disconnect(self) -> bool:
        """Closes connection (not applicable for files)."""
        self.connection = None
        return True
    
    def validate_connection(self) -> bool:
        """Validates if file still exists and is accessible."""
        return self.connection and os.path.exists(self.file_path)
    
    def fetch(self, query_params: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
        """
        Fetches data from Excel and normalizes to UDM.
        
        Args:
            query_params: Date filters, data type, etc.
            
        Returns:
            DataFrame normalized to UDM format
        """
        if not self.validate_connection():
            raise ConnectionError("Excel file is not accessible")
        
        try:
            # Read data from Excel
            df = pd.read_excel(self.file_path, sheet_name=self.sheet_name)
            
            # Apply filters if provided
            if query_params:
                df = self._apply_filters(df, query_params)
            
            # Normalize to UDM based on data type
            if self.data_type == "historical":
                udm_data = self._normalize_historical_to_udm(df)
            elif self.data_type == "forecast":
                udm_data = self._normalize_forecast_to_udm(df)
            elif self.data_type == "config":
                udm_data = self._normalize_config_to_udm(df)
            else:
                udm_data = self._normalize_generic_to_udm(df)
            
            self.update_sync_timestamp()
            self.logger.info(f"Fetched {len(udm_data)} records from Excel")
            
            return udm_data
            
        except Exception as e:
            self.logger.error(f"Error fetching data from Excel: {e}")
            raise
    
    def push(self, data: pd.DataFrame) -> bool:
        """
        Saves data to Excel (future implementation).
        
        Args:
            data: DataFrame in UDM format
            
        Returns:
            bool: True if save was successful
        """
        # Future implementation for saving data to Excel
        self.logger.warning("Push to Excel not implemented yet")
        return False
    
    def _apply_filters(self, df: pd.DataFrame, query_params: Dict[str, Any]) -> pd.DataFrame:
        """Applies filters to Excel data."""
        filtered_df = df.copy()
        
        if "start_date" in query_params and "date" in filtered_df.columns:
            filtered_df = filtered_df[filtered_df['date'] >= query_params["start_date"]]
        
        if "end_date" in query_params and "date" in filtered_df.columns:
            filtered_df = filtered_df[filtered_df['date'] <= query_params["end_date"]]
        
        if "min_amount" in query_params and "amount" in filtered_df.columns:
            filtered_df = filtered_df[filtered_df['amount'] >= query_params["min_amount"]]
        
        if "category" in query_params and "category" in filtered_df.columns:
            filtered_df = filtered_df[filtered_df['category'] == query_params["category"]]
        
        return filtered_df
    
    def _normalize_historical_to_udm(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalizes historical data to UDM."""
        udm_data = pd.DataFrame()
        
        # Map common historical data columns
        udm_data['id'] = df.index
        udm_data['date'] = pd.to_datetime(df.get('date', df.get('Date', df.index)))
        udm_data['amount'] = pd.to_numeric(df.get('amount', df.get('Amount', 0)), errors='coerce')
        udm_data['description'] = df.get('description', df.get('Description', '')).fillna('').astype(str)
        udm_data['type'] = df.get('type', df.get('Type', 'historical')).fillna('historical').astype(str)
        udm_data['category'] = df.get('category', df.get('Category', '')).fillna('').astype(str)
        udm_data['status'] = df.get('status', df.get('Status', 'completed')).fillna('completed').astype(str)
        udm_data['source_system'] = 'Excel_Historical'
        udm_data['created_at'] = datetime.now()
        udm_data['updated_at'] = datetime.now()
        
        return udm_data
    
    def _normalize_forecast_to_udm(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalizes forecast data to UDM."""
        udm_data = pd.DataFrame()
        
        # Map forecast columns
        udm_data['id'] = df.index
        udm_data['date'] = pd.to_datetime(df.get('forecast_date', df.get('Date', df.index)))
        udm_data['amount'] = pd.to_numeric(df.get('forecast_amount', df.get('Amount', 0)), errors='coerce').fillna(0.0)
        udm_data['description'] = df.get('description', df.get('Description', 'Forecast')).fillna('Forecast').astype(str)
        udm_data['type'] = 'forecast'
        udm_data['category'] = df.get('category', df.get('Category', 'forecast')).fillna('forecast').astype(str)
        udm_data['confidence'] = pd.to_numeric(df.get('confidence', df.get('Confidence', 0.8)), errors='coerce').fillna(0.8)
        udm_data['status'] = 'forecast'
        udm_data['source_system'] = 'Excel_Forecast'
        udm_data['created_at'] = datetime.now()
        udm_data['updated_at'] = datetime.now()
        
        return udm_data
    
    def _normalize_config_to_udm(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalizes configuration data to UDM."""
        udm_data = pd.DataFrame()
        
        # Map configuration columns
        udm_data['id'] = df.index
        udm_data['key'] = df.get('key', df.get('Key', df.index)).fillna('').astype(str)
        udm_data['value'] = df.get('value', df.get('Value', '')).fillna('').astype(str)
        udm_data['description'] = df.get('description', df.get('Description', '')).fillna('').astype(str)
        udm_data['type'] = 'config'
        udm_data['category'] = df.get('category', df.get('Category', 'system')).fillna('system').astype(str)
        udm_data['status'] = 'active'
        udm_data['source_system'] = 'Excel_Config'
        udm_data['created_at'] = datetime.now()
        udm_data['updated_at'] = datetime.now()
        
        # Add required fields for UDM
        udm_data['date'] = datetime.now()
        udm_data['amount'] = 0.0
        
        return udm_data
    
    def _normalize_generic_to_udm(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalizes generic data to UDM."""
        udm_data = pd.DataFrame()
        
        # Map generic columns
        udm_data['id'] = df.index
        udm_data['date'] = pd.to_datetime(df.get('date', datetime.now()))
        udm_data['amount'] = pd.to_numeric(df.get('amount', 0), errors='coerce')
        udm_data['description'] = df.get('description', '').fillna('').astype(str)
        udm_data['type'] = df.get('type', 'generic').fillna('generic').astype(str)
        udm_data['status'] = df.get('status', 'active').fillna('active').astype(str)
        udm_data['source_system'] = 'Excel_Generic'
        udm_data['created_at'] = datetime.now()
        udm_data['updated_at'] = datetime.now()
        
        return udm_data
    
    def get_forecast_data(self, start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """
        Fetches forecast data for a specific period.
        
        Args:
            start_date: Start date
            end_date: End date
            
        Returns:
            DataFrame with forecast data
        """
        query_params = {
            "start_date": start_date,
            "end_date": end_date
        }
        
        return self.fetch(query_params)
    
    def get_historical_totals(self, start_date: datetime, end_date: datetime) -> float:
        """
        Calculates total historical revenue.
        
        Args:
            start_date: Start date
            end_date: End date
            
        Returns:
            float: Total revenue
        """
        query_params = {
            "start_date": start_date,
            "end_date": end_date
        }
        
        data = self.fetch(query_params)
        return data['amount'].sum() if not data.empty else 0.0
