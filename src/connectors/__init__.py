"""
SDTI Connectors - Connectors module for integration with external systems
"""

from .base_connector import BaseConnector
from .bank_connector import BankConnector
from .excel_connector import ExcelConnector

# Import Sage50Connector only if ODBC is available
try:
    from .sage50_connector import Sage50Connector
    SAGE50_AVAILABLE = True
except ImportError:
    SAGE50_AVAILABLE = False
    Sage50Connector = None

__all__ = [
    'BaseConnector',
    'BankConnector',
    'ExcelConnector'
]

if SAGE50_AVAILABLE:
    __all__.append('Sage50Connector')
