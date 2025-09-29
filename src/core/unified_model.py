"""
Unified Data Model (UDM) - Unified data model for SDTI
Defines common data structure between all integrated systems
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
from pydantic import BaseModel, Field
import pandas as pd


class UDMTransaction(BaseModel):
    """
    Unified model for transactions from any system.
    
    This is the standard format that all connectors must use
    to ensure compatibility and transparent migrations.
    """
    
    # Identification
    id: str = Field(..., description="Unique transaction ID")
    source_system: str = Field(..., description="Source system (Sage50, Bank, Excel, etc.)")
    external_id: Optional[str] = Field(None, description="ID in external system")
    
    # Transaction data
    date: datetime = Field(..., description="Transaction date")
    amount: float = Field(..., description="Transaction amount")
    description: str = Field(..., description="Transaction description")
    type: str = Field(..., description="Transaction type")
    category: Optional[str] = Field(None, description="Transaction category")
    
    # Customer/supplier data
    customer_name: Optional[str] = Field(None, description="Customer name")
    customer_code: Optional[str] = Field(None, description="Customer code")
    customer_id: Optional[str] = Field(None, description="Customer ID in system")
    
    # Status and control
    status: str = Field(default="active", description="Transaction status")
    is_reconciled: bool = Field(default=False, description="If it was reconciled")
    is_exported: bool = Field(default=False, description="If it was exported")
    
    # Metadata
    reference: Optional[str] = Field(None, description="External reference")
    notes: Optional[str] = Field(None, description="Notes")
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    source_created_at: Optional[datetime] = Field(None, description="Creation date in source system")
    
    # System-specific fields (flexible)
    metadata: Dict[str, Any] = Field(default_factory=dict, description="System-specific metadata")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class UDMCustomer(BaseModel):
    """Unified model for customers."""
    
    id: str = Field(..., description="Unique customer ID")
    source_system: str = Field(..., description="Source system")
    external_id: Optional[str] = Field(None, description="ID in external system")
    
    # Basic data
    name: str = Field(..., description="Customer name")
    code: str = Field(..., description="Customer code")
    email: Optional[str] = Field(None, description="Customer email")
    phone: Optional[str] = Field(None, description="Customer phone")
    
    # Address
    address: Optional[str] = Field(None, description="Address")
    city: Optional[str] = Field(None, description="City")
    postal_code: Optional[str] = Field(None, description="Postal code")
    country: Optional[str] = Field(None, description="Country")
    
    # Tax data
    tax_id: Optional[str] = Field(None, description="Tax ID")
    vat_number: Optional[str] = Field(None, description="VAT number")
    
    # Status
    status: str = Field(default="active", description="Customer status")
    is_active: bool = Field(default=True, description="If it is active")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    
    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict)


class UDMProduct(BaseModel):
    """Unified model for products/services."""
    
    id: str = Field(..., description="Unique product ID")
    source_system: str = Field(..., description="Source system")
    external_id: Optional[str] = Field(None, description="ID in external system")
    
    # Basic data
    name: str = Field(..., description="Product name")
    code: str = Field(..., description="Product code")
    description: Optional[str] = Field(None, description="Product description")
    category: Optional[str] = Field(None, description="Product category")
    
    # Prices
    unit_price: float = Field(..., description="Unit price")
    currency: str = Field(default="EUR", description="Currency")
    
    # Status
    status: str = Field(default="active", description="Product status")
    is_active: bool = Field(default=True, description="If it is active")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    
    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict)


class UDMAuditLog(BaseModel):
    """Model for audit logs."""
    
    id: str = Field(..., description="Unique log ID")
    action: str = Field(..., description="Action performed")
    entity_type: str = Field(..., description="Entity type")
    entity_id: str = Field(..., description="Entity ID")
    source_system: str = Field(..., description="Source system")
    
    # Action data
    old_values: Dict[str, Any] = Field(default_factory=dict)
    new_values: Dict[str, Any] = Field(default_factory=dict)
    
    # User and context
    user_id: Optional[str] = Field(None, description="User ID")
    session_id: Optional[str] = Field(None, description="Session ID")
    
    # Timestamp
    created_at: datetime = Field(default_factory=datetime.now)
    
    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict)


class UDMNormalizer:
    """
    Class to normalize data from different systems to UDM format.
    """
    
    @staticmethod
    def normalize_transaction(data: Dict[str, Any], source_system: str) -> UDMTransaction:
        """
        Normalizes transaction data to UDM.
        
        Args:
            data: Transaction data in source system format
            source_system: Source system name
            
        Returns:
            Normalized UDMTransaction
        """
        return UDMTransaction(
            id=data.get('id', ''),
            source_system=source_system,
            external_id=data.get('external_id'),
            date=pd.to_datetime(data.get('date', datetime.now())),
            amount=float(data.get('amount', 0)),
            description=str(data.get('description', '')),
            type=str(data.get('type', 'transaction')),
            category=data.get('category'),
            customer_name=data.get('customer_name'),
            customer_code=data.get('customer_code'),
            customer_id=data.get('customer_id'),
            status=str(data.get('status', 'active')),
            is_reconciled=bool(data.get('is_reconciled', False)),
            is_exported=bool(data.get('is_exported', False)),
            reference=data.get('reference'),
            notes=data.get('notes'),
            tags=data.get('tags', []),
            created_at=pd.to_datetime(data.get('created_at', datetime.now())),
            updated_at=pd.to_datetime(data.get('updated_at', datetime.now())),
            source_created_at=pd.to_datetime(data.get('source_created_at')) if data.get('source_created_at') else None,
            metadata=data.get('metadata', {})
        )
    
    @staticmethod
    def normalize_customer(data: Dict[str, Any], source_system: str) -> UDMCustomer:
        """
        Normalizes customer data to UDM.
        
        Args:
            data: Customer data in source system format
            source_system: Source system name
            
        Returns:
            Normalized UDMCustomer
        """
        return UDMCustomer(
            id=data.get('id', ''),
            source_system=source_system,
            external_id=data.get('external_id'),
            name=str(data.get('name', '')),
            code=str(data.get('code', '')),
            email=data.get('email'),
            phone=data.get('phone'),
            address=data.get('address'),
            city=data.get('city'),
            postal_code=data.get('postal_code'),
            country=data.get('country'),
            tax_id=data.get('tax_id'),
            vat_number=data.get('vat_number'),
            status=str(data.get('status', 'active')),
            is_active=bool(data.get('is_active', True)),
            created_at=pd.to_datetime(data.get('created_at', datetime.now())),
            updated_at=pd.to_datetime(data.get('updated_at', datetime.now())),
            metadata=data.get('metadata', {})
        )
    
    @staticmethod
    def dataframe_to_udm_transactions(df: pd.DataFrame, source_system: str) -> List[UDMTransaction]:
        """
        Converts DataFrame to list of UDMTransaction.
        
        Args:
            df: DataFrame with transaction data
            source_system: Source system name
            
        Returns:
            List of UDMTransaction
        """
        transactions = []
        
        for _, row in df.iterrows():
            transaction_data = row.to_dict()
            transaction = UDMNormalizer.normalize_transaction(transaction_data, source_system)
            transactions.append(transaction)
        
        return transactions
    
    @staticmethod
    def udm_transactions_to_dataframe(transactions: List[UDMTransaction]) -> pd.DataFrame:
        """
        Converts list of UDMTransaction to DataFrame.
        
        Args:
            transactions: List of UDM transactions
            
        Returns:
            DataFrame with transactions
        """
        data = []
        
        for transaction in transactions:
            data.append(transaction.dict())
        
        return pd.DataFrame(data)
