"""
FastAPI + GraphQL Server - Unified SDTI API
Exposes endpoints for integration with external systems
"""

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import strawberry
from strawberry.fastapi import GraphQLRouter
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import logging
import pandas as pd
import asyncio

from ..core.orchestrator import SDTIOrchestrator
from ..core.events import EventBus, EventLogger, EventMetrics
from ..utils.config import load_config
from ..utils.logger import setup_logging


# Configure logging
setup_logging()
logger = logging.getLogger(__name__)

# Load configurations
config = load_config("config/config.yaml")

# Initialize components
orchestrator = SDTIOrchestrator(config)
event_bus = EventBus()
event_logger = EventLogger(event_bus)
event_metrics = EventMetrics(event_bus)

# Create FastAPI app
app = FastAPI(
    title="SDTI API",
    description="Software-Defined Tax Intelligence - Unified API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== GRAPHQL SCHEMA ====================

@strawberry.type
class ConnectorStatus:
    """Status of a connector."""
    name: str
    connected: Optional[bool]
    last_sync: Optional[str]
    error: Optional[str] = None


@strawberry.type
class TaxRiskAlert:
    """Tax risk alert."""
    trr: float
    threshold: float
    is_alert: bool
    risk_level: str
    message: str
    timestamp: str


@strawberry.type
class SyncResult:
    """Synchronization result."""
    system: str
    record_count: int
    success: bool
    error: Optional[str] = None


@strawberry.type
class Query:
    """GraphQL Queries."""
    
    @strawberry.field
    def connector_status(self) -> List[ConnectorStatus]:
        """Returns status of all connectors."""
        status = orchestrator.get_connector_status()
        return [
            ConnectorStatus(
                name=name,
                connected=info["connected"],
                last_sync=info["last_sync"].isoformat() if info["last_sync"] else None,
                error=info.get("error")
            )
            for name, info in status.items()
        ]
    
    @strawberry.field
    def tax_risk_ratio(
        self, 
        start_date: str, 
        end_date: str
    ) -> TaxRiskAlert:
        """Calculates Tax Risk Ratio for a period."""
        try:
            start_dt = datetime.fromisoformat(start_date)
            end_dt = datetime.fromisoformat(end_date)
            
            alert = orchestrator.check_tax_risk_alert(start_dt, end_dt)
            
            return TaxRiskAlert(
                trr=alert["trr"],
                threshold=alert["threshold"],
                is_alert=alert["is_alert"],
                risk_level=alert["risk_level"],
                message=alert["message"],
                timestamp=alert["timestamp"].isoformat()
            )
        except Exception as e:
            logger.error(f"Error calculating TRR: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @strawberry.field
    def unified_data(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        system: Optional[str] = None
    ) -> str:
        """Returns unified data from all systems."""
        try:
            query_params = {}
            
            if start_date:
                query_params["start_date"] = datetime.fromisoformat(start_date)
            if end_date:
                query_params["end_date"] = datetime.fromisoformat(end_date)
            if system:
                query_params["system"] = system
            
            data = orchestrator.get_unified_data(query_params)
            
            # Convert DataFrame to JSON
            return data.to_json(orient="records", date_format="iso")
            
        except Exception as e:
            logger.error(f"Error fetching unified data: {e}")
            raise HTTPException(status_code=500, detail=str(e))


@strawberry.type
class Mutation:
    """GraphQL Mutations."""
    
    @strawberry.field
    def sync_all_systems(self) -> List[SyncResult]:
        """Synchronizes all systems."""
        try:
            results = orchestrator.sync_all_systems()
            
            return [
                SyncResult(
                    system=name,
                    record_count=len(df),
                    success=True
                )
                for name, df in results.items()
            ]
            
        except Exception as e:
            logger.error(f"Synchronization error: {e}")
            return [SyncResult(system="all", record_count=0, success=False, error=str(e))]
    
    @strawberry.field
    def migrate_connector(
        self,
        old_connector: str,
        new_connector: str,
        new_config: str
    ) -> bool:
        """Migrates from one connector to another."""
        try:
            import json
            config_dict = json.loads(new_config)
            
            orchestrator.migrate_connector(old_connector, new_connector, config_dict)
            return True
            
        except Exception as e:
            logger.error(f"Migration error: {e}")
            raise HTTPException(status_code=500, detail=str(e))


# Create GraphQL schema
schema = strawberry.Schema(query=Query, mutation=Mutation)
graphql_app = GraphQLRouter(schema)

# Add GraphQL route
app.include_router(graphql_app, prefix="/graphql")


# ==================== REST ENDPOINTS ====================

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "SDTI API - Software-Defined Tax Intelligence",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """API health check."""
    try:
        # Check connector status
        connector_status = orchestrator.get_connector_status()
        connected_count = sum(1 for status in connector_status.values() if status["connected"])
        total_count = len(connector_status)
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "connectors": {
                "connected": connected_count,
                "total": total_count,
                "details": connector_status
            },
            "events": event_metrics.get_metrics()
        }
        
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
        )


@app.post("/sync")
async def sync_systems(background_tasks: BackgroundTasks):
    """Synchronizes all systems in background."""
    try:
        # Execute synchronization in background
        background_tasks.add_task(orchestrator.sync_all_systems)
        
        return {
            "message": "Synchronization started in background",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error starting synchronization: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/data/unified")
async def get_unified_data(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    system: Optional[str] = None,
    limit: int = 1000
):
    """Returns unified data via REST."""
    try:
        query_params = {"limit": limit}
        
        if start_date:
            query_params["start_date"] = datetime.fromisoformat(start_date)
        if end_date:
            query_params["end_date"] = datetime.fromisoformat(end_date)
        if system:
            query_params["system"] = system
        
        data = orchestrator.get_unified_data(query_params)
        
        # Limit results
        if len(data) > limit:
            data = data.head(limit)
        
        return {
            "data": data.to_dict(orient="records"),
            "count": len(data),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error fetching unified data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/metrics/trr")
async def get_tax_risk_ratio(
    start_date: str,
    end_date: str
):
    """Calculates Tax Risk Ratio via REST."""
    try:
        start_dt = datetime.fromisoformat(start_date)
        end_dt = datetime.fromisoformat(end_date)
        
        trr = orchestrator.calculate_tax_risk_ratio(start_dt, end_dt)
        alert = orchestrator.check_tax_risk_alert(start_dt, end_dt)
        
        return {
            "trr": trr,
            "alert": alert,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error calculating TRR: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/connectors")
async def get_connectors():
    """Returns list of available connectors."""
    try:
        status = orchestrator.get_connector_status()
        
        return {
            "connectors": [
                {
                    "name": name,
                    "type": info["info"].get("type", "unknown"),
                    "connected": info["connected"],
                    "last_sync": info["last_sync"].isoformat() if info["last_sync"] else None
                }
                for name, info in status.items()
            ],
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error listing connectors: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/connectors/{connector_name}/connect")
async def connect_connector(connector_name: str):
    """Connects a specific connector."""
    try:
        if connector_name not in orchestrator.connectors:
            raise HTTPException(status_code=404, detail="Connector not found")
        
        connector = orchestrator.connectors[connector_name]
        success = connector.connect()
        
        if success:
            return {
                "message": f"Connector {connector_name} connected successfully",
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to connect connector")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error connecting connector {connector_name}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/connectors/{connector_name}/disconnect")
async def disconnect_connector(connector_name: str):
    """Disconnects a specific connector."""
    try:
        if connector_name not in orchestrator.connectors:
            raise HTTPException(status_code=404, detail="Connector not found")
        
        connector = orchestrator.connectors[connector_name]
        success = connector.disconnect()
        
        if success:
            return {
                "message": f"Connector {connector_name} disconnected successfully",
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to disconnect connector")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error disconnecting connector {connector_name}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== STARTUP/SHUTDOWN ====================

@app.on_event("startup")
async def startup_event():
    """Application startup event."""
    logger.info("Starting SDTI API...")
    
    try:
        # Connect all connectors
        connection_results = orchestrator.connect_all()
        connected_count = sum(1 for success in connection_results.values() if success)
        
        logger.info(f"Connected connectors: {connected_count}/{len(connection_results)}")
        
        # Emit startup event
        event_bus.emit("api_started", {
            "timestamp": datetime.now().isoformat(),
            "connectors_connected": connected_count
        })
        
    except Exception as e:
        logger.error(f"Startup error: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown event."""
    logger.info("Shutting down SDTI API...")
    
    try:
        # Disconnect all connectors
        orchestrator.disconnect_all()
        
        # Emit shutdown event
        event_bus.emit("api_stopped", {
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Shutdown error: {e}")


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "src.api.server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
