"""SQL Answer Engine CLI - Main entry point."""

import asyncio
import sys
from pathlib import Path
from typing import Optional
import typer
from typing_extensions import Annotated

from storage.metadata_store import MetadataStore
from storage.models import DatabaseInfo, QueryPlan, ConversationalResponse, SuccessAnswer, RetryWithFeedback
from core.db_manager import DatabaseManager
from core.schema_extractor import SchemaExtractor
from core.query_executor import QueryExecutor
from core.interactive import run_interactive_session
from agents.query_agent import QueryGenerationAgent
from agents.analysis_agent import ResultAnalysisAgent
from utils.display import (
    print_success,
    print_error,
    print_info,
    print_warning,
    print_databases,
    print_settings,
    print_step,
    create_progress,
    print_table,
    print_sql,
    print_panel,
)
from config import Config

# Create Typer app
app = typer.Typer(
    name="sql-engine",
    help="SQL Answer Engine - Ask questions about your SQLite databases using AI",
    add_completion=False,
)


# ============================================================================
# Default Command (Interactive Chat)
# ============================================================================


@app.callback(invoke_without_command=True)
def default_callback(
    ctx: typer.Context,
    db_name: Annotated[
        Optional[str],
        typer.Argument(help="Database name for interactive session"),
    ] = None,
):
    """Start interactive chat session with a database."""
    # If a subcommand was invoked (init, list, etc.), do nothing
    if ctx.invoked_subcommand is not None:
        return

    # If no db_name provided and no subcommand, show help
    if db_name is None:
        print_info("SQL Answer Engine - Interactive Database Chat\n")
        print_info("Usage:")
        print_info("  sql-engine <database_name>    Start interactive chat session")
        print_info("  sql-engine init <db_path>      Register a new database")
        print_info("  sql-engine list                List registered databases")
        print_info("  sql-engine sync <name>         Re-sync database schema")
        print_info("  sql-engine config              View/modify settings")
        print_info("\nFor more help: sql-engine --help")
        return

    # Start interactive session
    asyncio.run(run_interactive_session(db_name))


# ============================================================================
# Init Command
# ============================================================================


@app.command()
def init(
    db_path: Annotated[Path, typer.Argument(help="Path to SQLite database file")],
    name: Annotated[
        Optional[str],
        typer.Option(help="Custom name for the database (default: filename)"),
    ] = None,
):
    """Initialize and register a new database."""
    async def _init():
        try:
            # Resolve path
            db_path_resolved = db_path.resolve()

            # Check if database file exists
            if not db_path_resolved.exists():
                print_error(f"Database file not found: {db_path_resolved}")
                raise typer.Exit(1)

            # Determine database name
            db_name = name if name else db_path_resolved.stem

            print_step("🔍", f"Initializing database: {db_name}")

            # Initialize metadata store
            store = MetadataStore()
            await store.initialize()

            # Check if database already registered
            existing_db = await store.get_database(db_name)
            if existing_db:
                print_error(f"Database '{db_name}' is already registered. Use 'sync' to update it.")
                raise typer.Exit(1)

            # Test connection
            print_step("🔌", "Testing connection...")
            db_manager = DatabaseManager(db_path_resolved)
            if not db_manager.test_connection():
                print_error("Failed to connect to database")
                raise typer.Exit(1)
            print_success("Connection successful")

            # Get sample_rows from settings
            sample_rows_str = await store.get_setting("sample_rows")
            sample_rows = (
                int(sample_rows_str) if sample_rows_str else Config.DEFAULT_SAMPLE_ROWS
            )

            # Extract metadata
            with create_progress() as progress:
                # Get table count
                table_names = db_manager.get_table_names()
                num_tables = len(table_names)

                task = progress.add_task(
                    f"Extracting metadata ({num_tables} tables found)...",
                    total=None,
                )

                # Register database
                db_info = DatabaseInfo(
                    name=db_name,
                    path=str(db_path_resolved),
                )
                db_id = await store.add_database(db_info)

                progress.update(task, description="Extracting schema and sample data...")

                # Extract schemas
                extractor = SchemaExtractor(db_manager)
                schemas = extractor.extract_all_schemas(db_id, sample_rows=sample_rows)

                progress.update(
                    task,
                    description=f"Storing metadata for {len(schemas)} tables...",
                )

                # Store schemas
                for schema in schemas:
                    await store.add_schema(schema)

                # Enrich schemas with LLM-generated descriptions
                progress.update(task, description="Enriching schema with AI descriptions...")
                from agents.enrichment_agent import SchemaEnrichmentAgent
                enrichment_agent = SchemaEnrichmentAgent()

                for schema in schemas:
                    try:
                        # Prepare schema data for enrichment
                        schema_data = {
                            "table_name": schema.table_name,
                            "columns": schema.original_metadata.get("columns", []),
                            "sample_data": schema.sample_data[:5],  # First 5 rows
                        }

                        # Enrich schema
                        enriched = await enrichment_agent.enrich_schema(schema_data)

                        # Update metadata store
                        await store.update_enriched_metadata(
                            database_id=db_id,
                            table_name=schema.table_name,
                            enriched_metadata=enriched.model_dump()
                        )
                    except Exception as e:
                        print_warning(f"Failed to enrich table '{schema.table_name}': {str(e)}")
                        # Continue with other tables

            print_success(
                f"Database '{db_name}' registered successfully with {len(schemas)} tables"
            )
            print_info(
                f"Schema extracted with {sample_rows} sample rows per table"
            )
            print_info(
                "Next steps:\n"
                f"  1. Use 'sql-engine ask {db_name} \"<your question>\"' to query\n"
                f"  2. Use 'sql-engine sync {db_name}' to refresh schema if database changes"
            )

        except typer.Exit:
            raise
        except Exception as e:
            print_error(f"Failed to initialize database: {str(e)}")
            import traceback
            traceback.print_exc()
            raise typer.Exit(1)

    asyncio.run(_init())


# ============================================================================
# List Command
# ============================================================================


@app.command()
def list():
    """List all registered databases."""
    async def _list():
        try:
            # Initialize metadata store
            store = MetadataStore()
            await store.initialize()

            # Get all databases
            databases = await store.list_databases()

            if not databases:
                print_info("No databases registered yet. Use 'sql-engine init' to register a database.")
                return

            # Convert to dicts for display
            db_dicts = [
                {
                    "name": db.name,
                    "path": db.path,
                    "last_synced_at": db.last_synced_at,
                }
                for db in databases
            ]

            print_databases(db_dicts)

        except Exception as e:
            print_error(f"Failed to list databases: {str(e)}")
            raise typer.Exit(1)

    asyncio.run(_list())


# ============================================================================
# Config Command
# ============================================================================


@app.command()
def config(
    sample_rows: Annotated[
        Optional[int],
        typer.Option(help="Set number of sample rows to extract per table"),
    ] = None,
    show: Annotated[
        bool,
        typer.Option("--show", help="Show current settings"),
    ] = False,
):
    """View or modify configuration settings."""
    async def _config():
        try:
            store = MetadataStore()
            await store.initialize()

            # Set sample_rows if provided
            if sample_rows is not None:
                if sample_rows < 1:
                    print_error("Sample rows must be at least 1")
                    raise typer.Exit(1)

                await store.set_setting("sample_rows", str(sample_rows))
                print_success(f"Sample rows set to {sample_rows}")

            # Show settings if requested or if no action taken
            if show or sample_rows is None:
                settings = await store.list_settings()

                # Add defaults if not set
                settings_dict = {s.key: s.value for s in settings}

                # Always show sample_rows (from DB or default)
                display_settings = [
                    {
                        "key": "sample_rows",
                        "value": settings_dict.get(
                            "sample_rows", str(Config.DEFAULT_SAMPLE_ROWS)
                        ),
                    }
                ]

                print_settings(display_settings)

        except Exception as e:
            print_error(f"Failed to manage config: {str(e)}")
            raise typer.Exit(1)

    asyncio.run(_config())


# ============================================================================
# Sync Command
# ============================================================================


@app.command()
def sync(
    db_name: Annotated[str, typer.Argument(help="Name of the registered database")],
):
    """Re-sync database schema metadata."""
    async def _sync():
        try:
            # Initialize metadata store
            store = MetadataStore()
            await store.initialize()

            # Get database
            db_info = await store.get_database(db_name)
            if not db_info:
                print_error(f"Database '{db_name}' not found. Use 'sql-engine list' to see registered databases.")
                raise typer.Exit(1)

            print_step("🔄", f"Syncing database '{db_name}'...")

            # Check if database file still exists
            db_path = Path(db_info.path)
            if not db_path.exists():
                print_error(f"Database file not found: {db_path}")
                raise typer.Exit(1)

            # Test connection
            db_manager = DatabaseManager(db_path)
            if not db_manager.test_connection():
                print_error("Failed to connect to database")
                raise typer.Exit(1)

            # Get sample_rows from settings
            sample_rows_str = await store.get_setting("sample_rows")
            sample_rows = (
                int(sample_rows_str) if sample_rows_str else Config.DEFAULT_SAMPLE_ROWS
            )

            # Delete existing schemas
            await store.delete_schemas(db_info.id)

            # Extract metadata
            with create_progress() as progress:
                table_names = db_manager.get_table_names()
                num_tables = len(table_names)

                task = progress.add_task(
                    f"Re-extracting metadata ({num_tables} tables)...",
                    total=None,
                )

                extractor = SchemaExtractor(db_manager)
                schemas = extractor.extract_all_schemas(db_info.id, sample_rows=sample_rows)

                progress.update(
                    task,
                    description=f"Storing updated metadata for {len(schemas)} tables...",
                )

                # Store new schemas
                for schema in schemas:
                    await store.add_schema(schema)

                # Enrich schemas with LLM-generated descriptions
                progress.update(task, description="Enriching schema with AI descriptions...")
                from agents.enrichment_agent import SchemaEnrichmentAgent
                enrichment_agent = SchemaEnrichmentAgent()

                for schema in schemas:
                    try:
                        # Prepare schema data for enrichment
                        schema_data = {
                            "table_name": schema.table_name,
                            "columns": schema.original_metadata.get("columns", []),
                            "sample_data": schema.sample_data[:5],  # First 5 rows
                        }

                        # Enrich schema
                        enriched = await enrichment_agent.enrich_schema(schema_data)

                        # Update metadata store
                        await store.update_enriched_metadata(
                            database_id=db_info.id,
                            table_name=schema.table_name,
                            enriched_metadata=enriched.model_dump()
                        )
                    except Exception as e:
                        print_warning(f"Failed to enrich table '{schema.table_name}': {str(e)}")
                        # Continue with other tables

                # Update last_synced_at
                await store.update_last_synced(db_info.id)

            print_success(f"Database '{db_name}' synced successfully with {len(schemas)} tables")
            print_info(f"Schema extracted with {sample_rows} sample rows per table")

        except typer.Exit:
            raise
        except Exception as e:
            print_error(f"Failed to sync database: {str(e)}")
            import traceback
            traceback.print_exc()
            raise typer.Exit(1)

    asyncio.run(_sync())


# ============================================================================
# Main Entry Point
# ============================================================================


def main():
    """Main entry point for CLI."""
    try:
        app()
    except KeyboardInterrupt:
        print_info("\nOperation cancelled by user")
        raise typer.Exit(0)


if __name__ == "__main__":
    main()
