"""Interactive REPL session for conversational database queries."""

import asyncio
from prompt_toolkit import PromptSession
from prompt_toolkit.history import InMemoryHistory

from storage.metadata_store import MetadataStore
from storage.models import QueryPlan, ConversationalResponse, SuccessAnswer, RetryWithFeedback
from core.db_manager import DatabaseManager
from core.schema_extractor import SchemaExtractor
from core.query_executor import QueryExecutor
from core.chat_session import ChatSession
from agents.query_agent import QueryGenerationAgent
from agents.analysis_agent import ResultAnalysisAgent
from utils.display import (
    print_success,
    print_error,
    print_warning,
    print_step,
    print_sql,
    print_panel,
    print_table,
    print_welcome_banner,
    print_conversation_history,
    print_schema_info,
    print_table_list,
    print_help,
    print_goodbye,
    console,
)
from config import Config


async def run_interactive_session(db_name: str) -> None:
    """Run interactive chat session for a database.

    Args:
        db_name: Name of the registered database
    """
    try:
        # Validate API key
        try:
            Config.validate()
        except RuntimeError as e:
            print_error(str(e))
            return

        # Initialize metadata store
        store = MetadataStore()
        await store.initialize()

        # Get database
        db_info = await store.get_database(db_name)
        if not db_info:
            print_error(f"Database '{db_name}' not found. Use 'sql-engine init <db_path>' first.")
            return

        # Load schemas
        schemas = await store.get_schemas(db_info.id)
        if not schemas:
            print_error(f"No schema metadata found for '{db_name}'. Try re-running init.")
            return

        # Initialize components
        db_manager = DatabaseManager(db_info.path)
        query_executor = QueryExecutor(db_manager)
        extractor = SchemaExtractor(db_manager)
        schema_info = extractor.format_schema_for_query_agent(schemas)

        # Initialize agents
        query_agent = QueryGenerationAgent()
        analysis_agent = ResultAnalysisAgent()

        # Create chat session
        chat_session = ChatSession(db_name)

        # Display welcome banner
        table_count = len(schemas)
        print_welcome_banner(db_name, table_count)

        # Create prompt session with history
        session = PromptSession(history=InMemoryHistory())

        # Main REPL loop
        while True:
            try:
                # Get user input
                user_input = await session.prompt_async("You: ", multiline=False)
                user_input = user_input.strip()

                # Skip empty input
                if not user_input:
                    continue

                # Handle commands
                if user_input.startswith("/"):
                    command = user_input.lower()

                    if command in ["/exit", "/quit"]:
                        print_goodbye()
                        break

                    elif command == "/help":
                        print_help()
                        continue

                    elif command == "/schema":
                        print_schema_info(schemas)
                        continue

                    elif command == "/tables":
                        table_names = [s.table_name for s in schemas]
                        print_table_list(table_names)
                        continue

                    elif command == "/history":
                        query_results = chat_session.get_recent_queries(limit=20)
                        print_conversation_history(query_results)
                        continue

                    elif command == "/clear":
                        chat_session.clear_history()
                        print_success("Conversation history cleared")
                        continue

                    else:
                        print_warning(f"Unknown command: {command}. Type /help for available commands.")
                        continue

                # Handle question (not a command)
                console.print()  # Blank line for spacing
                await handle_question(
                    question=user_input,
                    chat_session=chat_session,
                    schema_info=schema_info,
                    query_agent=query_agent,
                    analysis_agent=analysis_agent,
                    query_executor=query_executor,
                )
                console.print()  # Blank line after response

            except KeyboardInterrupt:
                # Handle Ctrl+C gracefully
                console.print()
                confirm = await session.prompt_async("Exit? (y/n): ")
                if confirm.lower() in ["y", "yes"]:
                    print_goodbye()
                    break

            except EOFError:
                # Handle Ctrl+D
                print_goodbye()
                break

    except Exception as e:
        print_error(f"Session error: {str(e)}")
        import traceback
        traceback.print_exc()


async def handle_question(
    question: str,
    chat_session: ChatSession,
    schema_info: dict,
    query_agent: QueryGenerationAgent,
    analysis_agent: ResultAnalysisAgent,
    query_executor: QueryExecutor,
) -> None:
    """Handle a user question in the interactive session.

    Args:
        question: User's question
        chat_session: Current chat session
        schema_info: Formatted schema information
        query_agent: Query generation agent
        analysis_agent: Result analysis agent
        query_executor: Query executor
    """
    # Add question to session history
    chat_session.add_user_message(question)

    # Get conversation context
    conversation_context = chat_session.get_conversation_context()

    # Multi-step query loop with retry logic
    max_attempts = Config.MAX_RETRY_ATTEMPTS
    feedback = None

    for attempt in range(1, max_attempts + 1):
        if attempt > 1:
            print_step("🔄", f"Retry attempt {attempt}/{max_attempts}...")

        # Step 1: Generate query
        print_step("🔨", "Generating SQL query...")

        # Build question with context
        question_with_context = question
        if conversation_context and attempt == 1:
            question_with_context = f"{conversation_context}\nCurrent question: {question}"

        query_result = await query_agent.generate_query(
            question_with_context, schema_info, feedback
        )

        # Check if agent returned conversational response
        if isinstance(query_result, ConversationalResponse):
            chat_session.add_assistant_response(query_result.message)
            print_panel(query_result.message, "Response", style="yellow")
            return

        # Extract query plan
        query_plan: QueryPlan = query_result
        print_sql(query_plan.sql_query)
        console.print(f"[dim]{query_plan.explanation}[/dim]")

        # Validate query
        is_valid, validation_error = query_executor.validate_query(query_plan.sql_query)
        if not is_valid:
            print_error(f"Query validation failed: {validation_error}")
            if attempt < max_attempts:
                feedback = validation_error
                continue
            else:
                chat_session.add_assistant_response(
                    f"Failed to generate valid query: {validation_error}"
                )
                return

        # Step 2: Execute query
        print_step("⚙️ ", "Executing query...")
        exec_result = query_executor.execute(query_plan.sql_query)

        if not exec_result.success:
            print_error(f"Query execution failed: {exec_result.error}")
            if attempt < max_attempts:
                feedback = exec_result.error
                continue
            else:
                chat_session.add_assistant_response(
                    f"Query failed: {exec_result.error}"
                )
                return

        print_success(f"Query returned {exec_result.row_count} rows")

        # Step 3: Analyze results
        print_step("🔍", "Analyzing results...")
        analysis_result = await analysis_agent.analyze_results(
            question=question,
            sql_query=query_plan.sql_query,
            execution_success=exec_result.success,
            results=exec_result.data,
            error=exec_result.error,
        )

        # Check if retry needed
        if isinstance(analysis_result, RetryWithFeedback):
            print_warning(f"Results need improvement: {analysis_result.retry_reason}")
            if attempt < max_attempts:
                feedback = f"{analysis_result.retry_reason}\nSuggestion: {analysis_result.suggested_fix}"
                continue
            else:
                chat_session.add_assistant_response(
                    analysis_result.retry_reason,
                    query_plan.sql_query,
                    exec_result.row_count,
                )
                print_error("Maximum retry attempts reached")
                return

        # Success! Display answer
        success_answer: SuccessAnswer = analysis_result
        console.print()
        print_panel(
            success_answer.answer,
            f"Answer (confidence: {success_answer.confidence:.0%})",
            style="green",
        )

        # Add to session history
        chat_session.add_assistant_response(
            success_answer.answer,
            query_plan.sql_query,
            exec_result.row_count,
        )

        # Display data table if results exist
        if exec_result.data:
            console.print()
            print_table(exec_result.data, max_rows=20)

        return

    # If we exhausted all attempts
    print_error("Failed to generate satisfactory results after maximum attempts")
    chat_session.add_assistant_response(
        "I apologize, but I couldn't generate a satisfactory answer after multiple attempts."
    )
