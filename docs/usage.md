# CLI Usage

The `urim` command is the main entry point for urimai.

## Command overview

| Command | Description |
|---------|-------------|
| `urim setup` | Run the setup wizard |
| `urim init <path>` | Register a SQLite database or CSV file |
| `urim list` | List registered databases |
| `urim chat <name>` | Start interactive chat with a database |
| `urim sync <name>` | Re-sync schema metadata |
| `urim config` | View or modify settings |
| `urim export <name>` | Export data dictionary |

## Global option

`--model <provider>`
: Override the default LLM provider for a single invocation (e.g. `urim chat mydb --model openai`).

---

## `urim setup`

Run the interactive setup wizard.

```bash
urim setup
```

Configures your API provider, API key, and user name. Settings are stored in `~/.urimai/config.toml` and keys in the system keyring.

---

## `urim init`

Register a new database.

```bash
urim init <path> [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `--name TEXT` | Custom name (default: filename stem) |
| `--table-name TEXT` | Table name for CSV import (default: LLM-suggested) |
| `--delimiter TEXT` | CSV delimiter (default: `,`) |
| `--encoding TEXT` | CSV file encoding (default: `utf-8`) |

### Examples

```bash
urim init sales.db
urim init sales.db --name quarterly_sales
urim init report.csv --delimiter ";" --encoding latin-1
```

---

## `urim list`

List all registered databases.

```bash
urim list
```

Displays each database's name, file path, and last sync time.

---

## `urim chat`

Start an interactive chat session with a registered database.

```bash
urim chat <db_name>
```

Inside the session you can ask questions in plain English. urimai generates SQL, executes it, and explains the results.

---

## `urim sync`

Re-sync schema metadata for a database whose structure has changed.

```bash
urim sync <db_name>
```

This re-extracts all table schemas and re-runs LLM enrichment.

---

## `urim config`

View or modify configuration.

```bash
urim config [KEY] [VALUE] [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `--reset` | Reset configuration to defaults |
| `--path` | Show config and data directory paths |

### Examples

```bash
urim config                              # show all settings
urim config provider.default openai      # change default provider
urim config settings.query_timeout 120   # set query timeout
urim config --reset                      # reset to defaults
urim config --path                       # show directory paths
```

---

## `urim export`

Export a data dictionary for a registered database.

```bash
urim export <db_name> [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `--format`, `-f` | Output format: `xlsx` or `markdown` (default: `xlsx`) |
| `--output`, `-o` | Output file path |
| `--include-sample-data` | Include sample data rows |
| `--include-profile / --no-include-profile` | Include column profile stats (default: on) |
| `--include-quality / --no-include-quality` | Include quality report (default: on) |

### Examples

```bash
urim export mydb
urim export mydb -f markdown -o docs/mydb.md
urim export mydb --include-sample-data --no-include-quality
```
