"""Memory bank for storing and retrieving historical disaster data."""

from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
from pymongo import MongoClient
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
import structlog

load_dotenv()
logger = structlog.get_logger()


class MemoryBank:
    """MongoDB-based memory bank for disaster data storage."""

    def __init__(self, connection_uri: Optional[str] = None, database_name: Optional[str] = None):
        """
        Initialize memory bank with MongoDB Atlas connection.

        Args:
            connection_uri: MongoDB Atlas connection URI (mongodb+srv://...)
            database_name: Database name
        """
        self.connection_uri = connection_uri or os.getenv("MONGODB_URI")
        self.database_name = database_name or os.getenv("MONGODB_DATABASE", "drmas")
        self.client: Optional[AsyncIOMotorClient] = None
        self.db = None
        self.logger = logger.bind(component="memory_bank")
        
        if not self.connection_uri:
            raise ValueError(
                "MONGODB_URI not configured. Please set it in your .env file.\n"
                "Get a free MongoDB Atlas cluster at: https://www.mongodb.com/cloud/atlas\n"
                "Format: mongodb+srv://username:password@cluster.mongodb.net/"
            )

    async def connect(self):
        """
        Connect to MongoDB Atlas.
        
        Raises:
            ValueError: If MongoDB URI is invalid or connection fails
            ConnectionError: If cannot connect to MongoDB Atlas
        """
        if not self.connection_uri:
            raise ValueError(
                "MONGODB_URI not configured. Please set it in your .env file.\n"
                "Get a free MongoDB Atlas cluster at: https://www.mongodb.com/cloud/atlas\n"
                "Format: mongodb+srv://username:password@cluster.mongodb.net/"
            )
        
        # Validate Atlas connection string format
        if not self.connection_uri.startswith("mongodb+srv://") and not self.connection_uri.startswith("mongodb://"):
            raise ValueError(
                "Invalid MongoDB URI format. Expected:\n"
                "  MongoDB Atlas: mongodb+srv://username:password@cluster.mongodb.net/\n"
                "  Local MongoDB: mongodb://localhost:27017/\n"
                f"Got: {self.connection_uri[:50]}..."
            )
        
        try:
            # Connect to MongoDB Atlas
            self.client = AsyncIOMotorClient(
                self.connection_uri,
                serverSelectionTimeoutMS=5000,  # 5 second timeout
            )
            self.db = self.client[self.database_name]
            
            # Test connection
            await self.client.admin.command("ping")
            
            # Log connection info (hide credentials)
            uri_display = self.connection_uri.split("@")[-1] if "@" in self.connection_uri else "atlas"
            is_atlas = "mongodb+srv://" in self.connection_uri
            self.logger.info(
                "mongodb_connected",
                database=self.database_name,
                provider="MongoDB Atlas" if is_atlas else "MongoDB",
                cluster=uri_display.split("/")[0] if "/" in uri_display else uri_display,
            )
        except Exception as e:
            self.logger.error("mongodb_connection_failed", error=str(e))
            error_msg = str(e)
            
            if "authentication failed" in error_msg.lower():
                raise ValueError(
                    f"MongoDB Atlas authentication failed.\n"
                    f"Please check your username and password in MONGODB_URI.\n"
                    f"Get help: https://www.mongodb.com/docs/atlas/troubleshoot-connection/"
                ) from e
            elif "timeout" in error_msg.lower() or "network" in error_msg.lower():
                raise ValueError(
                    f"Cannot reach MongoDB Atlas cluster.\n"
                    f"Please check:\n"
                    f"  1. Your internet connection\n"
                    f"  2. IP whitelist in MongoDB Atlas (add 0.0.0.0/0 for testing)\n"
                    f"  3. Cluster is running\n"
                    f"Get help: https://www.mongodb.com/docs/atlas/troubleshoot-connection/"
                ) from e
            else:
                raise ValueError(
                    f"Failed to connect to MongoDB Atlas: {error_msg}\n"
                    f"Please verify your MONGODB_URI is correct.\n"
                    f"Format: mongodb+srv://username:password@cluster.mongodb.net/\n"
                    f"Get help: https://www.mongodb.com/docs/atlas/troubleshoot-connection/"
                ) from e

    async def disconnect(self):
        """Disconnect from MongoDB."""
        if self.client:
            self.client.close()
            self.logger.info("mongodb_disconnected")

    async def store_disaster_event(
        self,
        event_type: str,
        location: Dict[str, float],
        severity: str,
        data: Dict[str, Any],
        timestamp: Optional[datetime] = None,
    ) -> str:
        """
        Store a disaster event in memory.

        Args:
            event_type: Type of disaster (fire, flood, air_quality, etc.)
            location: Location coordinates {latitude, longitude}
            severity: Severity level (low, medium, high, critical)
            data: Additional event data
            timestamp: Event timestamp (defaults to now)

        Returns:
            Document ID
        """
        if self.db is None:
            await self.connect()

        document = {
            "event_type": event_type,
            "location": location,
            "severity": severity,
            "data": data,
            "timestamp": timestamp or datetime.utcnow(),
            "created_at": datetime.utcnow(),
        }

        result = await self.db.disaster_events.insert_one(document)
        self.logger.info("disaster_event_stored", event_id=str(result.inserted_id), event_type=event_type)
        return str(result.inserted_id)

    async def retrieve_historical_events(
        self,
        event_type: Optional[str] = None,
        location: Optional[Dict[str, float]] = None,
        days_back: int = 30,
        severity: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve historical disaster events.

        Args:
            event_type: Filter by event type
            location: Filter by location (within radius)
            days_back: Number of days to look back
            severity: Filter by severity level

        Returns:
            List of historical events
        """
        if self.db is None:
            await self.connect()

        query = {
            "timestamp": {
                "$gte": datetime.utcnow() - timedelta(days=days_back)
            }
        }

        if event_type:
            query["event_type"] = event_type

        if severity:
            query["severity"] = severity

        if location:
            # Simple proximity search (can be enhanced with geospatial queries)
            query["location.latitude"] = {
                "$gte": location["latitude"] - 0.1,
                "$lte": location["latitude"] + 0.1,
            }
            query["location.longitude"] = {
                "$gte": location["longitude"] - 0.1,
                "$lte": location["longitude"] + 0.1,
            }

        cursor = self.db.disaster_events.find(query).sort("timestamp", -1)
        events = await cursor.to_list(length=100)

        # Convert ObjectId to string
        for event in events:
            event["_id"] = str(event["_id"])

        self.logger.info("historical_events_retrieved", count=len(events))
        return events

    async def store_agent_memory(
        self,
        agent_name: str,
        key: str,
        value: Any,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """
        Store agent-specific memory.

        Args:
            agent_name: Name of the agent
            key: Memory key
            value: Memory value
            metadata: Additional metadata
        """
        if self.db is None:
            await self.connect()

        document = {
            "agent_name": agent_name,
            "key": key,
            "value": value,
            "metadata": metadata or {},
            "updated_at": datetime.utcnow(),
        }

        await self.db.agent_memory.update_one(
            {"agent_name": agent_name, "key": key},
            {"$set": document},
            upsert=True,
        )

        self.logger.info("agent_memory_stored", agent=agent_name, key=key)

    async def retrieve_agent_memory(
        self,
        agent_name: str,
        key: str,
    ) -> Optional[Any]:
        """
        Retrieve agent-specific memory.

        Args:
            agent_name: Name of the agent
            key: Memory key

        Returns:
            Memory value or None
        """
        if self.db is None:
            await self.connect()

        document = await self.db.agent_memory.find_one(
            {"agent_name": agent_name, "key": key}
        )

        if document:
            self.logger.info("agent_memory_retrieved", agent=agent_name, key=key)
            return document.get("value")

        return None

    async def get_statistics(self) -> Dict[str, Any]:
        """Get memory bank statistics."""
        if self.db is None:
            await self.connect()

        total_events = await self.db.disaster_events.count_documents({})
        total_memories = await self.db.agent_memory.count_documents({})

        # Count by event type
        pipeline = [
            {"$group": {"_id": "$event_type", "count": {"$sum": 1}}}
        ]
        events_by_type = await self.db.disaster_events.aggregate(pipeline).to_list(length=100)

        return {
            "total_events": total_events,
            "total_memories": total_memories,
            "events_by_type": {item["_id"]: item["count"] for item in events_by_type},
        }

