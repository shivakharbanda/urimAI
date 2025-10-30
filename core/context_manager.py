"""Context Manager - Unified source of truth for database context.

This module provides a centralized way to access database context including:
- Schemas with enriched metadata
- Database domain understanding
- Column profiles
- Sample data

All agents (query generation, analysis, quality checks) should get context
from this manager to ensure consistency.
"""

from typing import Optional
from storage.metadata_store import MetadataStore
from storage.models import SchemaInfo, TableProfile
from agents.schema_context_agent import SchemaContextAgent, DatabaseContext


class ContextManager:
    """Manages and caches database context for consistent access across agents."""

    def __init__(self, db_name: str):
        """Initialize context manager for a database.

        Args:
            db_name: Name of the registered database
        """
        self.db_name = db_name
        self.store: Optional[MetadataStore] = None
        self.db_id: Optional[int] = None

        # Cached context
        self._schemas: Optional[list[SchemaInfo]] = None
        self._db_context: Optional[DatabaseContext] = None
        self._profiles_cache: dict[str, TableProfile] = {}

    async def initialize(self) -> None:
        """Initialize the context manager by loading database info."""
        self.store = MetadataStore()
        await self.store.initialize()

        # Get database info
        db_info = await self.store.get_database(self.db_name)
        if not db_info:
            raise ValueError(f"Database '{self.db_name}' not found")

        self.db_id = db_info.id

        # Load schemas
        await self._load_schemas()

    async def _load_schemas(self) -> None:
        """Load all schemas from metadata store."""
        if not self.store or not self.db_id:
            raise RuntimeError("ContextManager not initialized")

        self._schemas = await self.store.get_schemas(self.db_id)

    async def get_schemas(self) -> list[SchemaInfo]:
        """Get all schemas with enriched metadata.

        Returns:
            List of SchemaInfo objects
        """
        if self._schemas is None:
            await self._load_schemas()

        return self._schemas or []

    async def get_database_context(self, force_refresh: bool = False) -> DatabaseContext:
        """Get or generate holistic database context.

        This provides domain understanding, business priorities, etc.
        Result is cached for performance.

        Args:
            force_refresh: If True, regenerate context even if cached

        Returns:
            DatabaseContext with domain understanding
        """
        # Return cached if available
        if self._db_context and not force_refresh:
            return self._db_context

        # Generate new context
        schemas = await self.get_schemas()

        # Prepare enriched metadata and sample data
        enriched_metadata = {}
        sample_data = {}

        for schema in schemas:
            if schema.enriched_metadata:
                enriched_metadata[schema.table_name] = schema.enriched_metadata

            if schema.sample_data:
                sample_data[schema.table_name] = schema.sample_data

        # Use SchemaContextAgent to analyze
        context_agent = SchemaContextAgent()
        self._db_context = await context_agent.analyze_database(
            schemas=schemas,
            enriched_metadata=enriched_metadata,
            sample_data=sample_data,
        )

        return self._db_context

    async def get_table_profile(self, table_name: str) -> Optional[TableProfile]:
        """Get statistical profile for a table.

        Profiles are cached for performance.

        Args:
            table_name: Name of the table

        Returns:
            TableProfile if exists, None otherwise
        """
        # Check cache first
        if table_name in self._profiles_cache:
            return self._profiles_cache[table_name]

        # Load from store
        if not self.store or not self.db_id:
            raise RuntimeError("ContextManager not initialized")

        profile = await self.store.get_table_profile(self.db_id, table_name)

        # Cache if found
        if profile:
            self._profiles_cache[table_name] = profile

        return profile

    async def get_enriched_schema_for_table(self, table_name: str) -> Optional[dict]:
        """Get enriched metadata for a specific table.

        Args:
            table_name: Name of the table

        Returns:
            Enriched metadata dict or None if not available
        """
        schemas = await self.get_schemas()

        for schema in schemas:
            if schema.table_name == table_name:
                return schema.enriched_metadata

        return None

    async def format_context_for_query_agent(self) -> dict:
        """Format database context for query generation agent.

        Provides rich context including:
        - Domain understanding
        - Schema with enriched descriptions
        - Column semantics
        - Top values for categorical columns

        Returns:
            Dictionary with formatted context
        """
        schemas = await self.get_schemas()
        db_context = await self.get_database_context()

        # Build rich schema descriptions
        tables_context = {}

        for schema in schemas:
            table_name = schema.table_name

            # Get enriched metadata
            enriched = schema.enriched_metadata or {}
            table_purpose = enriched.get("table_purpose", "Table in the database")

            # Get column descriptions
            column_descriptions = enriched.get("column_descriptions", {})

            # Get column profiles (if available) for value constraints
            profile = await self.get_table_profile(table_name)
            column_constraints = {}

            if profile:
                for col_profile in profile.columns:
                    constraints = {}

                    # Add value constraints for categorical columns
                    if col_profile.top_values and col_profile.distinct_count <= 20:
                        values = [str(val) for val, _ in col_profile.top_values]
                        constraints["valid_values"] = values

                    # Add range constraints for numeric columns
                    if col_profile.min_value is not None:
                        constraints["range"] = f"{col_profile.min_value} to {col_profile.max_value}"

                    if constraints:
                        column_constraints[col_profile.column_name] = constraints

            # Build table context
            tables_context[table_name] = {
                "purpose": table_purpose,
                "columns": column_descriptions if column_descriptions else self._basic_column_descriptions(schema),
                "column_constraints": column_constraints,
                "relationships": enriched.get("relationships", []),
            }

        return {
            "domain": db_context.domain,
            "domain_confidence": db_context.domain_confidence,
            "database_purpose": db_context.purpose,
            "key_entities": db_context.key_entities,
            "data_characteristics": db_context.data_characteristics,
            "business_priorities": db_context.business_priorities,
            "tables": tables_context,
        }

    def _basic_column_descriptions(self, schema: SchemaInfo) -> dict:
        """Generate basic column descriptions from original metadata.

        Fallback when enriched descriptions not available.

        Args:
            schema: SchemaInfo object

        Returns:
            Dict of column_name -> description
        """
        columns = schema.original_metadata.get("columns", [])
        descriptions = {}

        for col in columns:
            col_name = col.get("column_name", col.get("name", ""))
            col_type = col.get("data_type", col.get("type", ""))
            nullable = col.get("is_nullable", True)

            desc = f"{col_type} column"
            if not nullable:
                desc += " (required)"

            descriptions[col_name] = desc

        return descriptions

    async def refresh(self) -> None:
        """Refresh all cached context.

        Useful after schema changes or re-sync.
        """
        self._schemas = None
        self._db_context = None
        self._profiles_cache.clear()

        await self._load_schemas()
