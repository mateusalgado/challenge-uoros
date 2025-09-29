"""
Sage 50 Connector - Connects to Sage 50 via ODBC
Implements BaseConnector interface for transparent integration
"""

import pandas as pd
import pyodbc
from typing import Dict, Any, Optional
from datetime import datetime
import logging
from .base_connector import BaseConnector


class Sage50Connector(BaseConnector):
    """
    Connector for Sage 50 via ODBC.
    
    Connects to Sage 50 database and normalizes data
    to UDM (Unified Data Model) format.
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.dsn = config.get("dsn", "Sage50")
        self.database = config.get("database", "")
        self.username = config.get("username", "")
        self.password = config.get("password", "")
        self.logger = logging.getLogger(__name__)
    
    def connect(self) -> bool:
        """Establishes ODBC connection with Sage 50."""
        try:
            connection_string = (
                f"DSN={self.dsn};"
                f"DATABASE={self.database};"
                f"UID={self.username};"
                f"PWD={self.password};"
            )
            
            self.connection = pyodbc.connect(connection_string)
            self.logger.info("Connection with Sage 50 established successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error connecting to Sage 50: {e}")
            return False
    
    def disconnect(self) -> bool:
        """Closes ODBC connection."""
        try:
            if self.connection:
                self.connection.close()
                self.connection = None
                self.logger.info("Connection with Sage 50 closed")
            return True
        except Exception as e:
            self.logger.error(f"Error disconnecting from Sage 50: {e}")
            return False
    
    def validate_connection(self) -> bool:
        """Validates if connection is active."""
        try:
            if not self.connection:
                return False
            
            cursor = self.connection.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
            return True
            
        except Exception:
            return False
    
    def fetch(self, query_params: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
        """
        Fetches data from Sage 50 and normalizes to UDM.
        
        Args:
            query_params: Date filters, transaction type, etc.
            
        Returns:
            DataFrame normalized to UDM format
        """
        if not self.validate_connection():
            raise ConnectionError("Connection with Sage 50 is not active")
        
        try:
            # Base query to fetch transactions/invoices
            base_query = """
            SELECT 
                t.TRANSACTION_ID,
                t.DATE,
                t.AMOUNT,
                t.DESCRIPTION,
                t.TYPE,
                c.CUSTOMER_NAME,
                c.CUSTOMER_CODE,
                t.STATUS,
                t.CREATED_DATE
            FROM TRANSACTIONS t
            LEFT JOIN CUSTOMERS c ON t.CUSTOMER_ID = c.CUSTOMER_ID
            WHERE 1=1
            """
            
            # Apply filters if provided
            params = []
            if query_params:
                if "start_date" in query_params:
                    base_query += " AND t.DATE >= ?"
                    params.append(query_params["start_date"])
                
                if "end_date" in query_params:
                    base_query += " AND t.DATE <= ?"
                    params.append(query_params["end_date"])
                
                if "transaction_type" in query_params:
                    base_query += " AND t.TYPE = ?"
                    params.append(query_params["transaction_type"])
            
            base_query += " ORDER BY t.DATE DESC"
            
            # Execute query
            df = pd.read_sql(base_query, self.connection, params=params)
            
            # Normalize to UDM
            udm_data = self._normalize_to_udm(df)
            
            self.update_sync_timestamp()
            self.logger.info(f"Fetched {len(udm_data)} records from Sage 50")
            
            return udm_data
            
        except Exception as e:
            self.logger.error(f"Error fetching data from Sage 50: {e}")
            raise
    
    def push(self, data: pd.DataFrame) -> bool:
        """
        Sends data to Sage 50.
        
        Args:
            data: DataFrame in UDM format
            
        Returns:
            bool: True if send was successful
        """
        if not self.validate_connection():
            raise ConnectionError("Connection with Sage 50 is not active")
        
        try:
            # Convert UDM to Sage 50 format
            sage_data = self._convert_from_udm(data)
            
            cursor = self.connection.cursor()
            
            for _, row in sage_data.iterrows():
                insert_query = """
                INSERT INTO TRANSACTIONS 
                (DATE, AMOUNT, DESCRIPTION, TYPE, CUSTOMER_ID, STATUS, CREATED_DATE)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """
                
                cursor.execute(insert_query, (
                    row['date'],
                    row['amount'],
                    row['description'],
                    row['type'],
                    row['customer_id'],
                    row['status'],
                    datetime.now()
                ))
            
            self.connection.commit()
            cursor.close()
            
            self.logger.info(f"Sent {len(sage_data)} records to Sage 50")
            return True
            
        except Exception as e:
            self.logger.error(f"Error sending data to Sage 50: {e}")
            return False
    
    def _normalize_to_udm(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalizes Sage 50 data to UDM format.
        
        Args:
            df: DataFrame with Sage 50 data
            
        Returns:
            DataFrame normalized to UDM format
        """
        udm_data = pd.DataFrame()
        
        # Map columns to UDM
        udm_data['id'] = df['TRANSACTION_ID']
        udm_data['date'] = pd.to_datetime(df['DATE'])
        udm_data['amount'] = df['AMOUNT'].astype(float)
        udm_data['description'] = df['DESCRIPTION'].astype(str)
        udm_data['type'] = df['TYPE'].astype(str)
        udm_data['customer_name'] = df['CUSTOMER_NAME'].astype(str)
        udm_data['customer_code'] = df['CUSTOMER_CODE'].astype(str)
        udm_data['status'] = df['STATUS'].astype(str)
        udm_data['source_system'] = 'Sage50'
        udm_data['created_at'] = pd.to_datetime(df['CREATED_DATE'])
        udm_data['updated_at'] = datetime.now()
        
        return udm_data
    
    def _convert_from_udm(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Converts UDM data to Sage 50 format.
        
        Args:
            df: DataFrame in UDM format
            
        Returns:
            DataFrame in Sage 50 format
        """
        sage_data = pd.DataFrame()
        
        sage_data['date'] = df['date']
        sage_data['amount'] = df['amount']
        sage_data['description'] = df['description']
        sage_data['type'] = df['type']
        sage_data['customer_id'] = df['customer_code']  # Assuming mapping
        sage_data['status'] = df['status']
        
        return sage_data
