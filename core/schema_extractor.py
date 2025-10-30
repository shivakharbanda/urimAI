"""Schema extraction and preparation for LLM enrichment."""

from typing import Any
from core.db_manager import DatabaseManager
from storage.models import SchemaInfo


class SchemaExtractor:
    """Extracts and prepares schema metadata from databases."""

    def __init__(self, db_manager: DatabaseManager):
        """Initialize schema extractor.

        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager

    def extract_all_schemas(
        self, database_id: int, sample_rows: int = 5
    ) -> list[SchemaInfo]:
        """Extract schema information for all tables.

        Args:
            database_id: ID of the database in metadata store
            sample_rows: Number of sample rows to extract per table

        Returns:
            List of SchemaInfo objects
        """
        schemas = []

        # Get complete metadata from dq_db_manager
        complete_metadata = self.db_manager.get_complete_metadata()

        # Process each table
        for table_info in complete_metadata.get("tables", []):
            table_name = table_info["table_name"]

            # Get sample data
            sample_data = self.db_manager.get_sample_data(table_name, limit=sample_rows)

            # Create schema info
            schema = SchemaInfo(
                database_id=database_id,
                table_name=table_name,
                original_metadata=table_info,  # Full table metadata
                enriched_metadata=None,  # Will be populated by enrichment agent
                sample_data=sample_data,
            )
            schemas.append(schema)

        return schemas

    def prepare_for_enrichment(self, schema_info: SchemaInfo) -> dict[str, Any]:
        """Prepare schema information for LLM enrichment.

        Args:
            schema_info: Schema information to prepare

        Returns:
            Dictionary formatted for LLM consumption
        """
        table_metadata = schema_info.original_metadata

        # Extract column information
        columns = []
        for col in table_metadata.get("columns", []):
            column_desc = {
                "name": col["column_name"],
                "type": col["data_type"],
                "nullable": col["is_nullable"],
            }
            if col.get("column_default"):
                column_desc["default"] = col["column_default"]
            columns.append(column_desc)

        # Extract constraints
        constraints = []
        for constraint in table_metadata.get("constraints", []):
            constraints.append(
                {
                    "name": constraint["constraint_name"],
                    "type": constraint["constraint_type"],
                }
            )

        # Extract indexes
        indexes = []
        for index in table_metadata.get("indexes", []):
            indexes.append(
                {
                    "name": index["index_name"],
                    "definition": index.get("index_definition", ""),
                }
            )

        # Prepare sample data (convert to simplified format)
        sample_data_preview = []
        for row in schema_info.sample_data[:3]:  # Only include first 3 rows for LLM
            sample_data_preview.append(row)

        return {
            "table_name": schema_info.table_name,
            "columns": columns,
            "constraints": constraints,
            "indexes": indexes,
            "sample_data": sample_data_preview,
            "row_count_in_sample": len(schema_info.sample_data),
        }

    def format_schema_for_query_agent(
        self, schemas: list[SchemaInfo]
    ) -> dict[str, Any]:
        """Format schemas for query generation agent.

        Args:
            schemas: List of schema information

        Returns:
            Dictionary formatted for query agent consumption
        """
        formatted_schemas = {}

        for schema in schemas:
            table_name = schema.table_name

            # Use enriched metadata if available, otherwise fall back to original
            if schema.enriched_metadata:
                enriched = schema.enriched_metadata
                formatted_schemas[table_name] = {
                    "purpose": enriched.get("table_purpose", ""),
                    "columns": enriched.get("column_descriptions", {}),
                    "relationships": enriched.get("relationships", []),
                    "business_context": enriched.get("business_context", ""),
                }
            else:
                # Fallback to basic column info
                columns = {}
                for col in schema.original_metadata.get("columns", []):
                    col_name = col["column_name"]
                    columns[col_name] = f"{col['data_type']} column"

                formatted_schemas[table_name] = {
                    "purpose": "Table in the database",
                    "columns": columns,
                    "relationships": [],
                    "business_context": "",
                }

        return formatted_schemas
