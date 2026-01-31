# Getting Started

## Prerequisites

- Python 3.11 or later
- An API key from a supported provider (Google Gemini or OpenAI)

## Installation

### From PyPI

```bash
pip install urimai
```

### From source

```bash
git clone https://github.com/shivakharbanda/urimAI.git
cd urimAI
pip install -e .
```

## Setup

Run the setup wizard to configure your API provider and key:

```bash
urim setup
```

The wizard will prompt you to:

1. Choose a provider (Google Gemini or OpenAI)
2. Enter your API key (stored securely in your system keyring)
3. Optionally set your name

### Environment variable alternative

Instead of running `urim setup`, you can export an API key directly:

```bash
export GOOGLE_API_KEY="your-key-here"
# or
export OPENAI_API_KEY="your-key-here"
```

## Register your first database

### SQLite

```bash
urim init path/to/database.db
```

### CSV

```bash
urim init data.csv
```

urimai converts CSV files into SQLite behind the scenes, using LLM-powered schema inference to pick appropriate column types.

You can customise the import:

```bash
urim init data.csv --name my_dataset --delimiter ";" --encoding latin-1
```

## Start chatting

```bash
urim chat my_dataset
```

Type questions in plain English and urimai will generate SQL, execute it, and explain the results.
