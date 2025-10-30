"""Query generation agent using Pydantic AI."""

from typing import Any
from pydantic_ai import Agent
from storage.models import QueryPlan, ConversationalResponse
from utils.llm import get_gemini_model
import json


# System prompt for query agent
QUERY_GENERATION_PROMPT = """You are an expert SQL query generator. Your job is to convert natural language questions into accurate SQL queries for SQLite databases.

You will be provided with:
1. A user's question (which may include conversation history)
2. Database schema information (tables, columns, descriptions, relationships)

Your responsibilities:
- Generate syntactically correct SQLite queries
- Use appropriate JOINs when multiple tables are needed
- Apply filters, aggregations, and sorting as needed
- Return results in a user-friendly format
- Pay attention to conversation context - the user may reference previous queries
- If the question cannot be answered with the available data, return a conversational response explaining why

Guidelines:
- Use LIMIT clauses for queries that might return many rows
- Use descriptive column aliases for clarity
- Prefer INNER JOIN unless outer joins are specifically needed
- Always validate that tables and columns exist in the schema
- If conversation history is provided, use it to understand context and references
- Return ConversationalResponse if the question is unclear or cannot be answered with SQL

Context Awareness:
- If the user says "show me more details" or "what about X", look at previous conversation
- Understand references like "the first one", "those users", "same table", etc.
- Build upon previous queries when appropriate"""


class QueryGenerationAgent:
    """Agent for generating SQL queries from natural language questions."""

    def __init__(self):
        """Initialize query generation agent."""
        self.model = get_gemini_model()
        self.agent = Agent(
            self.model,
            output_type=QueryPlan | ConversationalResponse,
            instructions=QUERY_GENERATION_PROMPT,
        )

    async def generate_query(
        self,
        question: str,
        schema_info: dict[str, Any],
        feedback: str | None = None,
    ) -> QueryPlan | ConversationalResponse:
        """Generate SQL query from natural language question.

        Args:
            question: User's question in natural language
            schema_info: Formatted schema information from SchemaExtractor
            feedback: Optional feedback from previous query attempt (for retry)

        Returns:
            QueryPlan with SQL query or ConversationalResponse if cannot generate query
        """
        prompt = self._build_query_prompt(question, schema_info, feedback)

        # Run agent
        result = await self.agent.run(prompt)

        return result.output

    def _build_query_prompt(
        self,
        question: str,
        schema_info: dict[str, Any],
        feedback: str | None = None,
    ) -> str:
        """Build query generation prompt.

        Args:
            question: User's question
            schema_info: Schema information
            feedback: Optional feedback for retry

        Returns:
            Formatted prompt string
        """
        prompt = f"**User Question**: {question}\n\n"

        # Add schema information
        prompt += "**Available Tables and Columns**:\n\n"
        for table_name, table_info in schema_info.items():
            prompt += f"### Table: {table_name}\n"

            purpose = table_info.get("purpose", "")
            if purpose:
                prompt += f"*Purpose*: {purpose}\n\n"

            prompt += "**Columns**:\n"
            columns = table_info.get("columns", {})
            for col_name, col_desc in columns.items():
                prompt += f"- `{col_name}`: {col_desc}\n"

            relationships = table_info.get("relationships", [])
            if relationships:
                prompt += "\n**Relationships**:\n"
                for rel in relationships:
                    prompt += f"- {rel}\n"

            business_context = table_info.get("business_context", "")
            if business_context:
                prompt += f"\n*Context*: {business_context}\n"

            prompt += "\n"

        # Add feedback if this is a retry
        if feedback:
            prompt += f"\n**Previous Attempt Feedback**: {feedback}\n"
            prompt += "Please generate an improved query based on this feedback.\n"

        prompt += "\nGenerate an appropriate SQL query to answer the user's question."

        return prompt
