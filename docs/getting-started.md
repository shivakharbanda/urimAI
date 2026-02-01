# Getting Started

## System requirements

| Requirement | Details |
|-------------|---------|
| **Python** | 3.11 or later — [download](https://www.python.org/downloads/) |
| **pip** | Included with Python — [install guide](https://pip.pypa.io/en/stable/installation/) |
| **OS** | Windows, macOS, or Linux |

Verify your Python version:

```bash
python3 --version   # should print 3.11.x or higher
```

### Installing Python

If you don't have Python 3.11+, the easiest options are:

- **All platforms** — download the installer from [python.org](https://www.python.org/downloads/)
- **macOS / Linux** — use [pyenv](https://github.com/pyenv/pyenv) to manage multiple versions
- **Windows** — install from the [Microsoft Store](https://apps.microsoft.com/search?query=python)

## Installation

### From PyPI (recommended)

Use a virtual environment to keep dependencies isolated:

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install urimai
```

### From source (for development)

```bash
git clone https://github.com/shivakharbanda/urimAI.git
cd urimAI
uv sync            # or: pip install -e .
```

See the [Contributing](contributing.md) guide for full development setup details.

## API key setup

urimai needs an API key from at least one supported LLM provider.

### Google Gemini

1. Go to [Google AI Studio](https://aistudio.google.com/apikey) and sign in.
2. Click **Create API Key** and copy the key.
3. Run `urim setup` and paste the key when prompted, **or** export it:

   ```bash
   export GOOGLE_API_KEY="your-key-here"
   ```

### OpenAI

1. Go to the [OpenAI API keys page](https://platform.openai.com/api-keys) and sign in.
2. Click **Create new secret key** and copy it.
3. Run `urim setup` and paste the key when prompted, **or** export it:

   ```bash
   export OPENAI_API_KEY="your-key-here"
   ```

API keys entered through `urim setup` are stored securely in your system keyring.
See [Configuration](configuration.md) for the full lookup order.

## First run walkthrough

### 1. Run the setup wizard

```bash
urim setup
```

The wizard will ask you to:

1. Choose a provider (Google Gemini or OpenAI).
2. Enter your API key.
3. Optionally set your display name.

### 2. Register a database

Point urimai at a SQLite database or CSV file:

```bash
urim init path/to/database.db
```

urimai extracts the schema, enriches column descriptions with the LLM, profiles
each column, and runs data-quality checks. When it finishes you'll see a summary
of the registered tables.

For CSV files:

```bash
urim init data.csv
```

urimai converts the CSV into SQLite behind the scenes, using LLM-powered schema
inference to pick appropriate column types. You can customise the import:

```bash
urim init data.csv --name my_dataset --delimiter ";" --encoding latin-1
```

### 3. Start chatting

```bash
urim chat my_dataset
```

Type questions in plain English. urimai generates SQL, executes it against your
database, and explains the results.

## Troubleshooting

**Wrong Python version**
: Run `python3 --version`. If it prints a version below 3.11, install a newer
  version (see [Installing Python](#installing-python) above).

**"No API key found" error**
: Make sure you have run `urim setup` or exported the correct environment variable
  (`GOOGLE_API_KEY` or `OPENAI_API_KEY`). Run `urim config --path` to check that
  the config directory is accessible.

**Keyring errors on Linux**
: Some Linux environments lack a system keyring backend. Install one
  (`sudo apt install gnome-keyring`) or use environment variables instead.

**"Database not found" when chatting**
: Run `urim list` to see registered databases. The name you pass to `urim chat`
  must match one of the listed names exactly.
