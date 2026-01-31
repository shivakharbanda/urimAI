# urimai

**AI-powered SQL answer engine** — ask questions about your databases in plain English.

- Register SQLite databases or CSV files
- Chat with your data using natural language
- LLM-powered schema enrichment and query generation
- Data profiling, quality checks, and export

## Quick start

```bash
pip install urimai
urim setup            # configure API key
urim init mydata.db   # register a database
urim chat mydata      # start asking questions
```

## Documentation

```{toctree}
:maxdepth: 2
:caption: User Guide

getting-started
usage
configuration
```

```{toctree}
:maxdepth: 2
:caption: API Reference

api/index
api/agents
api/core
api/storage
api/utils
```
