"""
Event Bus - Event system for asynchronous communication
Enables notifications and integration between SDTI components
"""

import logging
from typing import Dict, Any, Callable, List
from datetime import datetime
import asyncio
from concurrent.futures import ThreadPoolExecutor
import json


class EventBus:
    """
    Event system for asynchronous communication between components.
    
    Allows different parts of the system to communicate in a
    decoupled way through events.
    """
    
    def __init__(self):
        """Initializes the Event Bus."""
        self.subscribers: Dict[str, List[Callable]] = {}
        self.logger = logging.getLogger(__name__)
        self.executor = ThreadPoolExecutor(max_workers=4)
    
    def subscribe(self, event_type: str, callback: Callable):
        """
        Subscribes a callback for an event type.
        
        Args:
            event_type: Event type (e.g.: 'sync_completed', 'tax_risk_alert')
            callback: Function to be called when the event occurs
        """
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []
        
        self.subscribers[event_type].append(callback)
        self.logger.debug(f"Callback subscribed to event: {event_type}")
    
    def unsubscribe(self, event_type: str, callback: Callable):
        """
        Removes callback subscription.
        
        Args:
            event_type: Event type
            callback: Function to be removed
        """
        if event_type in self.subscribers:
            try:
                self.subscribers[event_type].remove(callback)
                self.logger.debug(f"Callback removed from event: {event_type}")
            except ValueError:
                self.logger.warning(f"Callback not found for event: {event_type}")
    
    def emit(self, event_type: str, data: Dict[str, Any]):
        """
        Emits an event to all subscribers.
        
        Args:
            event_type: Event type
            data: Event data
        """
        if event_type not in self.subscribers:
            self.logger.debug(f"No subscribers for event: {event_type}")
            return
        
        # Add event metadata
        event_data = {
            "event_type": event_type,
            "timestamp": datetime.now().isoformat(),
            "data": data
        }
        
        self.logger.info(f"Emitting event: {event_type}")
        
        # Notify all subscribers
        for callback in self.subscribers[event_type]:
            try:
                # Execute callback in separate thread to avoid blocking
                self.executor.submit(self._execute_callback, callback, event_data)
            except Exception as e:
                self.logger.error(f"Error executing callback for {event_type}: {e}")
    
    def _execute_callback(self, callback: Callable, event_data: Dict[str, Any]):
        """
        Executes a callback with error handling.
        
        Args:
            callback: Callback function
            event_data: Event data
        """
        try:
            callback(event_data)
        except Exception as e:
            self.logger.error(f"Error in callback: {e}")
    
    def emit_async(self, event_type: str, data: Dict[str, Any]):
        """
        Emits an event asynchronously.
        
        Args:
            event_type: Event type
            data: Event data
        """
        asyncio.create_task(self._emit_async(event_type, data))
    
    async def _emit_async(self, event_type: str, data: Dict[str, Any]):
        """
        Emits event asynchronously.
        
        Args:
            event_type: Event type
            data: Event data
        """
        if event_type not in self.subscribers:
            return
        
        event_data = {
            "event_type": event_type,
            "timestamp": datetime.now().isoformat(),
            "data": data
        }
        
        # Execute callbacks asynchronously
        tasks = []
        for callback in self.subscribers[event_type]:
            if asyncio.iscoroutinefunction(callback):
                tasks.append(callback(event_data))
            else:
                tasks.append(asyncio.get_event_loop().run_in_executor(
                    self.executor, callback, event_data
                ))
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
    
    def get_subscriber_count(self, event_type: str) -> int:
        """
        Returns number of subscribers for an event type.
        
        Args:
            event_type: Event type
            
        Returns:
            int: Number of subscribers
        """
        return len(self.subscribers.get(event_type, []))
    
    def get_all_event_types(self) -> List[str]:
        """
        Returns list of all registered event types.
        
        Returns:
            List[str]: List of event types
        """
        return list(self.subscribers.keys())
    
    def clear_subscribers(self, event_type: str = None):
        """
        Removes all subscribers from an event type or from all.
        
        Args:
            event_type: Event type (None to clear all)
        """
        if event_type:
            if event_type in self.subscribers:
                del self.subscribers[event_type]
                self.logger.info(f"Subscribers removed for event: {event_type}")
        else:
            self.subscribers.clear()
            self.logger.info("All subscribers removed")


class EventLogger:
    """
    Event logger for auditing and debugging.
    """
    
    def __init__(self, event_bus: EventBus, log_file: str = "events.log"):
        """
        Initializes the event logger.
        
        Args:
            event_bus: Event Bus instance
            log_file: File to save logs
        """
        self.event_bus = event_bus
        self.log_file = log_file
        self.logger = logging.getLogger(f"{__name__}.EventLogger")
        
        # Configure file logger
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
        
        # Subscribe to all events
        self.event_bus.subscribe("sync_completed", self._log_sync_completed)
        self.event_bus.subscribe("connector_migrated", self._log_connector_migrated)
        self.event_bus.subscribe("tax_risk_alert", self._log_tax_risk_alert)
        self.event_bus.subscribe("error_occurred", self._log_error)
    
    def _log_sync_completed(self, event_data: Dict[str, Any]):
        """Log of completed synchronization."""
        data = event_data["data"]
        self.logger.info(f"Sync completed: {data.get('results', {})}")
    
    def _log_connector_migrated(self, event_data: Dict[str, Any]):
        """Log of connector migration."""
        data = event_data["data"]
        self.logger.info(
            f"Connector migrated: {data.get('old_connector')} → {data.get('new_connector')}"
        )
    
    def _log_tax_risk_alert(self, event_data: Dict[str, Any]):
        """Log of tax risk alert."""
        data = event_data["data"]
        self.logger.warning(f"Tax risk alert: {data.get('message', '')}")
    
    def _log_error(self, event_data: Dict[str, Any]):
        """Error log."""
        data = event_data["data"]
        self.logger.error(f"Error occurred: {data.get('error', 'Unknown error')}")


class EventMetrics:
    """
    Event metrics collector for monitoring.
    """
    
    def __init__(self, event_bus: EventBus):
        """
        Initializes the metrics collector.
        
        Args:
            event_bus: Event Bus instance
        """
        self.event_bus = event_bus
        self.metrics = {
            "events_emitted": 0,
            "events_by_type": {},
            "errors": 0,
            "last_event_time": None
        }
        
        # Subscribe to all events to collect metrics
        self.event_bus.subscribe("sync_completed", self._update_metrics)
        self.event_bus.subscribe("connector_migrated", self._update_metrics)
        self.event_bus.subscribe("tax_risk_alert", self._update_metrics)
        self.event_bus.subscribe("error_occurred", self._update_error_metrics)
    
    def _update_metrics(self, event_data: Dict[str, Any]):
        """Updates event metrics."""
        event_type = event_data["event_type"]
        
        self.metrics["events_emitted"] += 1
        self.metrics["events_by_type"][event_type] = self.metrics["events_by_type"].get(event_type, 0) + 1
        self.metrics["last_event_time"] = event_data["timestamp"]
    
    def _update_error_metrics(self, event_data: Dict[str, Any]):
        """Updates error metrics."""
        self.metrics["errors"] += 1
        self._update_metrics(event_data)
    
    def get_metrics(self) -> Dict[str, Any]:
        """
        Returns collected metrics.
        
        Returns:
            Dict with event metrics
        """
        return self.metrics.copy()
    
    def reset_metrics(self):
        """Resets all metrics."""
        self.metrics = {
            "events_emitted": 0,
            "events_by_type": {},
            "errors": 0,
            "last_event_time": None
        }
