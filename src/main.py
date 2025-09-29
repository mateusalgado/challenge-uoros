"""
SDTI Main - Main entry point for SDTI
Allows running SDTI as a standalone application
"""

import sys
import os
import argparse
from datetime import datetime, timedelta
from typing import Dict, Any

# Add src to path
sys.path.append(os.path.dirname(__file__))

from .core.orchestrator import SDTIOrchestrator
from .utils.config import load_config
from .utils.logger import setup_logging, get_logger


def run_api_server(host: str = "0.0.0.0", port: int = 8000, debug: bool = False):
    """Runs the API server."""
    import uvicorn
    from api.server import app
    
    logger = get_logger(__name__)
    logger.info(f"Starting API server at {host}:{port}")
    
    uvicorn.run(
        app,
        host=host,
        port=port,
        reload=debug,
        log_level="info" if not debug else "debug"
    )


def run_sync(config_file: str = "config.yaml", days: int = 7):
    """Runs data synchronization."""
    logger = get_logger(__name__)
    logger.info(f"Starting synchronization of the last {days} days")
    
    # Load configurations
    config = load_config(config_file)
    
    # Initialize orchestrator
    orchestrator = SDTIOrchestrator(config)
    
    try:
        # Connect all systems
        connection_results = orchestrator.connect_all()
        connected_count = sum(1 for success in connection_results.values() if success)
        
        logger.info(f"Connected connectors: {connected_count}/{len(connection_results)}")
        
        if connected_count == 0:
            logger.warning("No connector connected. Check the configurations.")
            return False
        
        # Execute synchronization
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        query_params = {
            "start_date": start_date,
            "end_date": end_date
        }
        
        logger.info("Starting synchronization...")
        system_data = orchestrator.sync_all_systems(query_params)
        
        # Show results
        total_records = 0
        for system, df in system_data.items():
            record_count = len(df)
            total_records += record_count
            logger.info(f"  {system}: {record_count} records")
        
        logger.info(f"Synchronization completed: {total_records} records total")
        
        # Calculate TRR
        logger.info("Calculating Tax Risk Ratio...")
        trr = orchestrator.calculate_tax_risk_ratio(start_date, end_date)
        alert = orchestrator.check_tax_risk_alert(start_date, end_date)
        
        logger.info(f"TRR: {trr:.4f}")
        logger.info(f"Alert: {alert['message']}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error in synchronization: {e}")
        return False
    
    finally:
        # Disconnect all systems
        orchestrator.disconnect_all()


def run_trr_calculation(config_file: str = "config.yaml", days: int = 30):
    """Calculates Tax Risk Ratio."""
    logger = get_logger(__name__)
    logger.info(f"Calculating TRR of the last {days} days")
    
    # Load configurations
    config = load_config(config_file)
    
    # Initialize orchestrator
    orchestrator = SDTIOrchestrator(config)
    
    try:
        # Connect all systems
        connection_results = orchestrator.connect_all()
        connected_count = sum(1 for success in connection_results.values() if success)
        
        logger.info(f"Connected connectors: {connected_count}/{len(connection_results)}")
        
        if connected_count == 0:
            logger.warning("No connector connected. Check the configurations.")
            return False
        
        # Calculate TRR
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        trr = orchestrator.calculate_tax_risk_ratio(start_date, end_date)
        alert = orchestrator.check_tax_risk_alert(start_date, end_date)
        
        print(f"\n📊 Tax Risk Ratio (TRR) - {days} days")
        print(f"   TRR: {trr:.4f}")
        print(f"   Threshold: {alert['threshold']}")
        print(f"   Alert: {'YES' if alert['is_alert'] else 'NO'}")
        print(f"   Risk level: {alert['risk_level']}")
        print(f"   Message: {alert['message']}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error calculating TRR: {e}")
        return False
    
    finally:
        # Disconnect all systems
        orchestrator.disconnect_all()


def run_connector_test(config_file: str = "config.yaml"):
    """Tests individual connectors."""
    logger = get_logger(__name__)
    logger.info("Testing connectors")
    
    # Load configurations
    config = load_config(config_file)
    
    # Initialize orchestrator
    orchestrator = SDTIOrchestrator(config)
    
    try:
        # Test connection of each connector
        connection_results = orchestrator.connect_all()
        
        print("\n🔌 Connector Status:")
        for name, success in connection_results.items():
            status = "✅" if success else "❌"
            print(f"   {status} {name}")
        
        # Show detailed information
        status = orchestrator.get_connector_status()
        
        print("\n📋 Detailed Information:")
        for name, info in status.items():
            print(f"\n   {name}:")
            print(f"     Connected: {'Yes' if info['connected'] else 'No'}")
            print(f"     Type: {info['info'].get('type', 'unknown')}")
            print(f"     Last sync: {info['last_sync'] or 'Never'}")
            
            if 'error' in info:
                print(f"     Error: {info['error']}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error testing connectors: {e}")
        return False


def run_data_export(config_file: str = "config.yaml", days: int = 7, output_file: str = None):
    """Export unified data."""
    logger = get_logger(__name__)
    logger.info(f"Exporting data from the last {days} days")
    
    # Load configurations
    config = load_config(config_file)
    
    # Initialize orchestrator
    orchestrator = SDTIOrchestrator(config)
    
    try:
        # Connect all systems
        connection_results = orchestrator.connect_all()
        connected_count = sum(1 for success in connection_results.values() if success)
        
        if connected_count == 0:
            logger.warning("No connector connected. Check the configurations.")
            return False
        
        # Get unified data
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        query_params = {
            "start_date": start_date,
            "end_date": end_date
        }
        
        logger.info("Collecting unified data...")
        unified_data = orchestrator.get_unified_data(query_params)
        
        if unified_data.empty:
            logger.warning("No data found to export")
            return False
        
        # Determine output file
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"sdti_export_{timestamp}.csv"
        
        # Export data
        unified_data.to_csv(output_file, index=False)
        
        logger.info(f"Data exported: {len(unified_data)} records in {output_file}")
        print(f"\n📁 Export completed:")
        print(f"   File: {output_file}")
        print(f"   Records: {len(unified_data)}")
        print(f"   Systems: {unified_data['source_system'].unique()}")
        
        return True
        
    except Exception as e:
        logger.error(f"Export error: {e}")
        return False
    
    finally:
        # Disconnect all systems
        orchestrator.disconnect_all()


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="SDTI - Software-Defined Tax Intelligence",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Usage examples:

  # Run API server
  python -m src.main api --host 0.0.0.0 --port 8000

  # Synchronize data from the last 7 days
  python -m src.main sync --days 7

  # Calculate TRR for the last 30 days
  python -m src.main trr --days 30

  # Test connectors
  python -m src.main test-connectors

  # Export data
  python -m src.main export --days 7 --output data.csv
        """
    )
    
    parser.add_argument(
        "--config", 
        default="config.yaml",
        help="Configuration file (default: config.yaml)"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Log level (default: INFO)"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # API command
    api_parser = subparsers.add_parser("api", help="Run API server")
    api_parser.add_argument("--host", default="0.0.0.0", help="Server host")
    api_parser.add_argument("--port", type=int, default=8000, help="Server port")
    api_parser.add_argument("--debug", action="store_true", help="Debug mode")
    
    # Sync command
    sync_parser = subparsers.add_parser("sync", help="Synchronize data")
    sync_parser.add_argument("--days", type=int, default=7, help="Number of days to synchronize")
    
    # TRR command
    trr_parser = subparsers.add_parser("trr", help="Calculate Tax Risk Ratio")
    trr_parser.add_argument("--days", type=int, default=30, help="Number of days to calculate")
    
    # Test Connectors command
    subparsers.add_parser("test-connectors", help="Test connectors")
    
    # Export command
    export_parser = subparsers.add_parser("export", help="Export data")
    export_parser.add_argument("--days", type=int, default=7, help="Number of days to export")
    export_parser.add_argument("--output", help="Output file")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    # Configure logging
    setup_logging(level=args.log_level)
    logger = get_logger(__name__)
    
    logger.info(f"Executing command: {args.command}")
    logger.info(f"Configuration file: {args.config}")
    
    try:
        if args.command == "api":
            run_api_server(args.host, args.port, args.debug)
        elif args.command == "sync":
            success = run_sync(args.config, args.days)
            return 0 if success else 1
        elif args.command == "trr":
            success = run_trr_calculation(args.config, args.days)
            return 0 if success else 1
        elif args.command == "test-connectors":
            success = run_connector_test(args.config)
            return 0 if success else 1
        elif args.command == "export":
            success = run_data_export(args.config, args.days, args.output)
            return 0 if success else 1
        else:
            logger.error(f"Unrecognized command: {args.command}")
            return 1
            
    except KeyboardInterrupt:
        logger.info("Operation cancelled by user")
        return 0
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
