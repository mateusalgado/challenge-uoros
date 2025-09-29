#!/usr/bin/env python3
"""
Test script to verify if SDTI is working correctly
"""

import sys
import os
import traceback
from datetime import datetime, timedelta

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

def test_imports():
    """Tests if all modules can be imported."""
    print("🧪 Testing imports...")
    
    try:
        from src.connectors.base_connector import BaseConnector
        print("  ✅ BaseConnector imported")
        
        from src.connectors.sage50_connector import Sage50Connector
        print("  ✅ Sage50Connector imported")
        
        from src.connectors.bank_connector import BankConnector
        print("  ✅ BankConnector imported")
        
        from src.connectors.excel_connector import ExcelConnector
        print("  ✅ ExcelConnector imported")
        
        from src.core.unified_model import UDMTransaction, UDMNormalizer
        print("  ✅ UDMTransaction and UDMNormalizer imported")
        
        from src.core.orchestrator import SDTIOrchestrator
        print("  ✅ SDTIOrchestrator imported")
        
        from src.core.events import EventBus, EventLogger
        print("  ✅ EventBus and EventLogger imported")
        
        from src.utils.config import load_config
        print("  ✅ load_config imported")
        
        from src.utils.logger import setup_logging
        print("  ✅ setup_logging imported")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Error importing: {e}")
        traceback.print_exc()
        return False


def test_config():
    """Tests configuration loading."""
    print("\n🧪 Testing configurations...")
    
    try:
        from src.utils.config import load_config
        
        config = load_config()
        print("  ✅ Configurations loaded")
        
        # Check required sections
        required_sections = ['api', 'database', 'connectors']
        for section in required_sections:
            if section in config:
                print(f"  ✅ Section '{section}' found")
            else:
                print(f"  ❌ Section '{section}' missing")
                return False
        
        return True
        
    except Exception as e:
        print(f"  ❌ Error loading configurations: {e}")
        return False


def test_logging():
    """Tests logging system."""
    print("\n🧪 Testing logging system...")
    
    try:
        from src.utils.logger import setup_logging, get_logger
        
        setup_logging()
        print("  ✅ Logging configured")
        
        logger = get_logger("test")
        logger.info("Logging test")
        print("  ✅ Logger working")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Error in logging: {e}")
        return False


def test_udm():
    """Tests unified data models."""
    print("\n🧪 Testing UDM...")
    
    try:
        from src.core.unified_model import UDMTransaction, UDMNormalizer
        from datetime import datetime
        
        # Create test transaction
        transaction_data = {
            'id': 'TEST_001',
            'date': datetime.now(),
            'amount': 1000.50,
            'description': 'Test transaction',
            'type': 'test',
            'source_system': 'test_system'
        }
        
        transaction = UDMNormalizer.normalize_transaction(transaction_data, 'test_system')
        print("  ✅ UDMTransaction created")
        
        # Check required fields
        assert transaction.id == 'TEST_001'
        assert transaction.amount == 1000.50
        assert transaction.source_system == 'test_system'
        print("  ✅ Required fields validated")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Error in UDM: {e}")
        return False


def test_connectors():
    """Tests connectors."""
    print("\n🧪 Testing connectors...")
    
    try:
        from src.connectors.sage50_connector import Sage50Connector
        from src.connectors.bank_connector import BankConnector
        from src.connectors.excel_connector import ExcelConnector
        
        # Test Sage50Connector
        sage_config = {
            "type": "sage50",
            "dsn": "TestDSN",
            "database": "TestDB",
            "username": "test",
            "password": "test"
        }
        
        sage_connector = Sage50Connector(sage_config)
        print("  ✅ Sage50Connector created")
        
        # Test BankConnector
        bank_config = {
            "type": "bank",
            "csv_path": "test.csv",
            "bank_name": "Test Bank"
        }
        
        bank_connector = BankConnector(bank_config)
        print("  ✅ BankConnector created")
        
        # Test ExcelConnector
        excel_config = {
            "type": "excel",
            "file_path": "test.xlsx",
            "data_type": "historical"
        }
        
        excel_connector = ExcelConnector(excel_config)
        print("  ✅ ExcelConnector created")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Error in connectors: {e}")
        return False


def test_orchestrator():
    """Tests orchestrator."""
    print("\n🧪 Testing orchestrator...")
    
    try:
        from src.core.orchestrator import SDTIOrchestrator
        
        # Test configuration
        test_config = {
            "connectors": {
                "test_bank": {
                    "type": "bank",
                    "csv_path": "test.csv",
                    "bank_name": "Test Bank"
                }
            }
        }
        
        orchestrator = SDTIOrchestrator(test_config)
        print("  ✅ SDTIOrchestrator created")
        
        # Test connector status
        status = orchestrator.get_connector_status()
        print(f"  ✅ Connector status: {len(status)} connectors")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Error in orchestrator: {e}")
        return False


def test_events():
    """Tests event system."""
    print("\n🧪 Testing event system...")
    
    try:
        from src.core.events import EventBus, EventLogger
        
        # Test EventBus
        event_bus = EventBus()
        print("  ✅ EventBus created")
        
        # Test callback
        def test_callback(event_data):
            print(f"  📡 Event received: {event_data['event_type']}")
        
        event_bus.subscribe("test_event", test_callback)
        print("  ✅ Callback registered")
        
        # Emit test event
        event_bus.emit("test_event", {"message": "Test"})
        print("  ✅ Event emitted")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Error in event system: {e}")
        return False


def test_api():
    """Tests API (import only)."""
    print("\n🧪 Testing API...")
    
    try:
        from src.api.server import app
        print("  ✅ FastAPI app created")
        
        # Check if app has expected routes
        routes = [route.path for route in app.routes]
        expected_routes = ["/", "/health", "/sync", "/data/unified"]
        
        for route in expected_routes:
            if route in routes:
                print(f"  ✅ Route '{route}' found")
            else:
                print(f"  ❌ Route '{route}' missing")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Error in API: {e}")
        return False


def main():
    """Executes all tests."""
    print("🚀 Starting SDTI tests...\n")
    
    tests = [
        test_imports,
        test_config,
        test_logging,
        test_udm,
        test_connectors,
        test_orchestrator,
        test_events,
        test_api
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"  ❌ Unexpected error: {e}")
    
    print(f"\n📊 Test results:")
    print(f"  ✅ Passed: {passed}/{total}")
    print(f"  ❌ Failed: {total - passed}/{total}")
    
    if passed == total:
        print("\n🎉 All tests passed! SDTI is working correctly.")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Check the errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
