"""
SDTI Connectors Tests
Tests functionality of all available connectors
"""

import pytest
import sys
import os
from datetime import datetime, timedelta
import pandas as pd

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.connectors.base_connector import BaseConnector
from src.connectors.bank_connector import BankConnector
from src.connectors.excel_connector import ExcelConnector


class TestBaseConnector:
    """Tests for BaseConnector."""
    
    def test_base_connector_abstract(self):
        """Tests that BaseConnector is abstract."""
        with pytest.raises(TypeError):
            BaseConnector({})
    
    def test_base_connector_interface(self):
        """Tests BaseConnector interface."""
        # Check abstract methods
        abstract_methods = ['connect', 'disconnect', 'fetch', 'push', 'validate_connection']
        
        for method in abstract_methods:
            assert hasattr(BaseConnector, method)
            assert getattr(BaseConnector, method).__isabstractmethod__


class TestBankConnector:
    """Tests for BankConnector."""
    
    @pytest.fixture
    def bank_config(self):
        """Test configuration for BankConnector."""
        return {
            "type": "bank",
            "csv_path": "test_data/bank_transactions.csv",
            "bank_name": "Test Bank"
        }
    
    @pytest.fixture
    def bank_connector(self, bank_config):
        """BankConnector instance for tests."""
        return BankConnector(bank_config)
    
    def test_bank_connector_creation(self, bank_connector):
        """Tests BankConnector creation."""
        assert bank_connector is not None
        assert bank_connector.config["bank_name"] == "Test Bank"
    
    def test_bank_connector_connect_no_file(self, bank_connector):
        """Tests connection without CSV file."""
        result = bank_connector.connect()
        assert result is False
    
    def test_bank_connector_disconnect(self, bank_connector):
        """Tests BankConnector disconnection."""
        result = bank_connector.disconnect()
        assert result is True
    
    def test_bank_connector_validate_connection(self, bank_connector):
        """Tests connection validation."""
        result = bank_connector.validate_connection()
        assert result is False  # Not connected
    
    def test_bank_connector_info(self, bank_connector):
        """Tests connector information."""
        info = bank_connector.get_connector_info()
        assert "name" in info
        assert "type" in info
        assert info["type"] == "bank"


class TestExcelConnector:
    """Tests for ExcelConnector."""
    
    @pytest.fixture
    def excel_config(self):
        """Test configuration for ExcelConnector."""
        return {
            "type": "excel",
            "file_path": "test_data/historical_data.xlsx",
            "data_type": "historical"
        }
    
    @pytest.fixture
    def excel_connector(self, excel_config):
        """ExcelConnector instance for tests."""
        return ExcelConnector(excel_config)
    
    def test_excel_connector_creation(self, excel_connector):
        """Tests ExcelConnector creation."""
        assert excel_connector is not None
        assert excel_connector.config["data_type"] == "historical"
    
    def test_excel_connector_connect_no_file(self, excel_connector):
        """Tests connection without Excel file."""
        result = excel_connector.connect()
        assert result is False
    
    def test_excel_connector_disconnect(self, excel_connector):
        """Tests ExcelConnector disconnection."""
        result = excel_connector.disconnect()
        assert result is True
    
    def test_excel_connector_validate_connection(self, excel_connector):
        """Tests connection validation."""
        result = excel_connector.validate_connection()
        assert result is False or result is None  # Not connected
    
    def test_excel_connector_info(self, excel_connector):
        """Tests connector information."""
        info = excel_connector.get_connector_info()
        assert "name" in info
        assert "type" in info
        assert info["type"] == "excel"


class TestConnectorIntegration:
    """Integration tests between connectors."""
    
    def test_connector_interface_compliance(self):
        """Tests that all connectors implement the interface correctly."""
        connectors = [
            (BankConnector, {"type": "bank", "csv_path": "test.csv", "bank_name": "Test"}),
            (ExcelConnector, {"type": "excel", "file_path": "test.xlsx", "data_type": "historical"})
        ]
        
        for connector_class, config in connectors:
            connector = connector_class(config)
            
            # Check required methods
            assert hasattr(connector, 'connect')
            assert hasattr(connector, 'disconnect')
            assert hasattr(connector, 'fetch')
            assert hasattr(connector, 'push')
            assert hasattr(connector, 'validate_connection')
            assert hasattr(connector, 'get_connector_info')
            assert hasattr(connector, 'get_last_sync')
            assert hasattr(connector, 'update_sync_timestamp')
    
    def test_connector_error_handling(self):
        """Tests error handling in connectors."""
        # Test BankConnector with invalid configuration
        bank_config = {"type": "bank", "bank_name": "Test"}
        bank_connector = BankConnector(bank_config)
        
        # Should fail to connect without CSV path
        assert bank_connector.connect() is False
        
        # Test ExcelConnector with non-existent file
        excel_config = {"type": "excel", "file_path": "nonexistent.xlsx"}
        excel_connector = ExcelConnector(excel_config)
        
        # Should fail to connect without file
        assert excel_connector.connect() is False


@pytest.mark.skipif(not os.path.exists("test_data"), reason="Test data not found")
class TestConnectorWithData:
    """Tests with real data (requires test files)."""
    
    def test_bank_connector_with_csv(self):
        """Tests BankConnector with real CSV file."""
        if not os.path.exists("test_data/bank_transactions.csv"):
            pytest.skip("Test file not found")
        
        config = {
            "type": "bank",
            "csv_path": "test_data/bank_transactions.csv",
            "bank_name": "Test Bank"
        }
        
        connector = BankConnector(config)
        assert connector.connect() is True
        
        # Test fetch
        data = connector.fetch()
        assert isinstance(data, pd.DataFrame)
        
        connector.disconnect()
    
    def test_excel_connector_with_file(self):
        """Tests ExcelConnector with real Excel file."""
        if not os.path.exists("test_data/historical_data.xlsx"):
            pytest.skip("Test file not found")
        
        config = {
            "type": "excel",
            "file_path": "test_data/historical_data.xlsx",
            "data_type": "historical"
        }
        
        connector = ExcelConnector(config)
        assert connector.connect() is True
        
        # Test fetch
        data = connector.fetch()
        assert isinstance(data, pd.DataFrame)
        
        connector.disconnect()


if __name__ == "__main__":
    pytest.main([__file__])
