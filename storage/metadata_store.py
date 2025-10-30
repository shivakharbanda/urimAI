"""Metadata storage using SQLite."""

import json
import aiosqlite
from pathlib import Path
from typing import Any
from datetime import datetime

from storage.models import DatabaseInfo, SchemaInfo, SettingInfo
from config import Config


# SQL Schema
CREATE_DATABASES_TABLE = """
CREATE TABLE IF NOT EXISTS databases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    path TEXT NOT NULL,
    created_at TEXT NOT NULL,
    last_synced_at TEXT NOT NULL
);
"""

CREATE_SCHEMAS_TABLE = """
CREATE TABLE IF NOT EXISTS schemas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    database_id INTEGER NOT NULL,
    table_name TEXT NOT NULL,
    original_metadata TEXT NOT NULL,
    enriched_metadata TEXT,
    sample_data TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(database_id) REFERENCES databases(id) ON DELETE CASCADE,
    UNIQUE(database_id, table_name)
);
"""

CREATE_SETTINGS_TABLE = """
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


class MetadataStore:
    """Manages metadata storage in SQLite database."""

    def __init__(self, db_path: str | Path | None = None):
        """Initialize metadata store.

        Args:
            db_path: Path to metadata database. If None, uses Config.METADATA_DB_PATH
        """
        self.db_path = Path(db_path) if db_path else Config.get_metadata_db_path()

    async def initialize(self) -> None:
        """Create database tables if they don't exist."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(CREATE_DATABASES_TABLE)
            await db.execute(CREATE_SCHEMAS_TABLE)
            await db.execute(CREATE_SETTINGS_TABLE)
            await db.commit()

    # ========================================================================
    # Database Operations
    # ========================================================================

    async def add_database(self, db_info: DatabaseInfo) -> int:
        """Add a new database to the store.

        Args:
            db_info: Database information

        Returns:
            ID of the inserted database

        Raises:
            sqlite3.IntegrityError: If database name already exists
        """
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                INSERT INTO databases (name, path, created_at, last_synced_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    db_info.name,
                    db_info.path,
                    db_info.created_at,
                    db_info.last_synced_at,
                ),
            )
            await db.commit()
            return cursor.lastrowid

    async def get_database(self, name: str) -> DatabaseInfo | None:
        """Get database by name.

        Args:
            name: Database name

        Returns:
            DatabaseInfo if found, None otherwise
        """
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM databases WHERE name = ?", (name,)
            )
            row = await cursor.fetchone()

            if row:
                return DatabaseInfo(**dict(row))
            return None

    async def list_databases(self) -> list[DatabaseInfo]:
        """List all registered databases.

        Returns:
            List of DatabaseInfo objects
        """
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM databases ORDER BY created_at DESC"
            )
            rows = await cursor.fetchall()
            return [DatabaseInfo(**dict(row)) for row in rows]

    async def update_last_synced(self, database_id: int) -> None:
        """Update last_synced_at timestamp for a database.

        Args:
            database_id: Database ID
        """
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE databases SET last_synced_at = ? WHERE id = ?",
                (datetime.now().isoformat(), database_id),
            )
            await db.commit()

    async def delete_database(self, name: str) -> bool:
        """Delete a database and all its schemas.

        Args:
            name: Database name

        Returns:
            True if deleted, False if not found
        """
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("DELETE FROM databases WHERE name = ?", (name,))
            await db.commit()
            return cursor.rowcount > 0

    # ========================================================================
    # Schema Operations
    # ========================================================================

    async def add_schema(self, schema_info: SchemaInfo) -> int:
        """Add schema metadata for a table.

        Args:
            schema_info: Schema information

        Returns:
            ID of the inserted schema
        """
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                INSERT INTO schemas (database_id, table_name, original_metadata,
                                    enriched_metadata, sample_data, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(database_id, table_name) DO UPDATE SET
                    original_metadata = excluded.original_metadata,
                    enriched_metadata = excluded.enriched_metadata,
                    sample_data = excluded.sample_data,
                    created_at = excluded.created_at
                """,
                (
                    schema_info.database_id,
                    schema_info.table_name,
                    json.dumps(schema_info.original_metadata),
                    (
                        json.dumps(schema_info.enriched_metadata)
                        if schema_info.enriched_metadata
                        else None
                    ),
                    json.dumps(schema_info.sample_data),
                    schema_info.created_at,
                ),
            )
            await db.commit()
            return cursor.lastrowid

    async def get_schemas(self, database_id: int) -> list[SchemaInfo]:
        """Get all schemas for a database.

        Args:
            database_id: Database ID

        Returns:
            List of SchemaInfo objects
        """
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM schemas WHERE database_id = ? ORDER BY table_name",
                (database_id,),
            )
            rows = await cursor.fetchall()

            schemas = []
            for row in rows:
                row_dict = dict(row)
                row_dict["original_metadata"] = json.loads(row_dict["original_metadata"])
                row_dict["enriched_metadata"] = (
                    json.loads(row_dict["enriched_metadata"])
                    if row_dict["enriched_metadata"]
                    else None
                )
                row_dict["sample_data"] = json.loads(row_dict["sample_data"])
                schemas.append(SchemaInfo(**row_dict))

            return schemas

    async def update_enriched_metadata(
        self, database_id: int, table_name: str, enriched_metadata: dict[str, Any]
    ) -> None:
        """Update enriched metadata for a table.

        Args:
            database_id: Database ID
            table_name: Table name
            enriched_metadata: Enriched metadata dictionary
        """
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                UPDATE schemas
                SET enriched_metadata = ?
                WHERE database_id = ? AND table_name = ?
                """,
                (json.dumps(enriched_metadata), database_id, table_name),
            )
            await db.commit()

    async def delete_schemas(self, database_id: int) -> None:
        """Delete all schemas for a database.

        Args:
            database_id: Database ID
        """
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM schemas WHERE database_id = ?", (database_id,))
            await db.commit()

    # ========================================================================
    # Settings Operations
    # ========================================================================

    async def get_setting(self, key: str, default: str | None = None) -> str | None:
        """Get a setting value.

        Args:
            key: Setting key
            default: Default value if not found

        Returns:
            Setting value or default
        """
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT value FROM settings WHERE key = ?", (key,))
            row = await cursor.fetchone()
            return row[0] if row else default

    async def set_setting(self, key: str, value: str) -> None:
        """Set a setting value.

        Args:
            key: Setting key
            value: Setting value
        """
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO settings (key, value)
                VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, value),
            )
            await db.commit()

    async def list_settings(self) -> list[SettingInfo]:
        """List all settings.

        Returns:
            List of SettingInfo objects
        """
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM settings ORDER BY key")
            rows = await cursor.fetchall()
            return [SettingInfo(**dict(row)) for row in rows]
