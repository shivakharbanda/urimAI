# Testing SQL Answer Engine - Interactive Mode

## Prerequisites

1. **Install dependencies:**
   ```bash
   uv sync
   ```

2. **Set up .env file:**
   ```bash
   cp .env.example .env
   ```

   Edit `.env` and add your Google API key:
   ```
   GOOGLE_API_KEY=your_actual_api_key_here
   MODEL_NAME=gemini-2.5-flash
   ```

## Create Test Database

If you don't have a SQLite database, create one:

```bash
uv run python -c "
import sqlite3
conn = sqlite3.connect('test_db.db')
c = conn.cursor()

# Create tables
c.execute('''CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    city TEXT,
    created_at TEXT
)''')

c.execute('''CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    product TEXT,
    amount REAL,
    order_date TEXT,
    FOREIGN KEY(user_id) REFERENCES users(id)
)''')

# Insert sample data
users_data = [
    (1, 'John Doe', 'john@example.com', 'New York', '2024-01-15'),
    (2, 'Jane Smith', 'jane@example.com', 'San Francisco', '2024-02-20'),
    (3, 'Bob Johnson', 'bob@example.com', 'New York', '2024-03-10'),
    (4, 'Alice Brown', 'alice@example.com', 'Chicago', '2024-04-05'),
]

orders_data = [
    (1, 1, 'Widget', 29.99, '2024-05-01'),
    (2, 1, 'Gadget', 49.99, '2024-05-03'),
    (3, 2, 'Gizmo', 19.99, '2024-05-05'),
    (4, 1, 'Doohickey', 39.99, '2024-05-07'),
    (5, 3, 'Thingamajig', 59.99, '2024-05-10'),
    (6, 2, 'Widget', 29.99, '2024-05-12'),
    (7, 4, 'Gadget', 49.99, '2024-05-15'),
]

c.executemany('INSERT INTO users VALUES (?,?,?,?,?)', users_data)
c.executemany('INSERT INTO orders VALUES (?,?,?,?,?)', orders_data)

conn.commit()
conn.close()
print('Test database created: test_db.db')
"
```

## Testing Steps

### 1. Register the Database

```bash
uv run python main.py init test_db.db --name testdb
```

Expected output:
- ✓ Connection successful
- ✓ Metadata extraction progress
- ✓ Database registered with table count

### 2. List Registered Databases

```bash
uv run python main.py list
```

Should show your registered database(s).

### 3. Start Interactive Session

```bash
uv run python main.py testdb
```

You should see:
- Welcome banner with database info
- List of available commands
- "Ready to answer your questions!"

### 4. Test Questions

Try these questions in the interactive session:

#### Basic Queries:
```
You: How many users are in the database?
```

```
You: How many orders have been placed?
```

```
You: What is the total revenue from all orders?
```

#### Aggregations:
```
You: Show me the top 3 products by revenue
```

```
You: Which city has the most users?
```

#### Joins:
```
You: Show me all orders for John Doe
```

```
You: List all users who have placed orders, with their order counts
```

#### Context-Aware Follow-ups:
```
You: How many users are in the database?
[Wait for answer]

You: Show me their names and cities
[Should understand "their" refers to users from previous query]
```

```
You: Who ordered widgets?
[Wait for answer]

You: How much did they spend in total?
[Should understand "they" refers to widget buyers]
```

### 5. Test Special Commands

#### Show Schema:
```
You: /schema
```
Should display all tables with column details.

#### Show Tables:
```
You: /tables
```
Quick list of table names.

#### View History:
```
You: /history
```
Shows all questions asked in this session.

#### Clear History:
```
You: /clear
```
Clears conversation context.

#### Help:
```
You: /help
```
Shows command help.

#### Exit:
```
You: /exit
```
Exits the session gracefully.

### 6. Test Configuration

```bash
# View current settings
uv run python main.py config --show

# Change sample rows
uv run python main.py config --sample-rows 10
```

### 7. Test Sync

Modify the database, then sync:

```bash
uv run python main.py sync testdb
```

## Expected Behavior

### Successful Query Flow:
1. 🔨 Generating SQL query... (shows SQL with syntax highlighting)
2. ⚙️ Executing query...
3. ✓ Query returned X rows
4. 🔍 Analyzing results...
5. Panel with natural language answer + confidence
6. Table with actual data (if applicable)

### Context Awareness:
- Follow-up questions should understand references to previous queries
- Agent should maintain conversation flow
- History should accumulate throughout session

### Error Handling:
- Invalid queries auto-retry (up to 3 attempts)
- Clear error messages
- Graceful degradation

## Troubleshooting

### "GOOGLE_API_KEY not set"
- Make sure .env file exists and contains your API key

### "Database not found"
- Run `sql-engine list` to see registered databases
- Re-run init command if needed

### "No schema metadata found"
- Run sync command to refresh metadata
- Or re-init the database

### Prompt not appearing
- Check if prompt-toolkit is installed: `uv sync`
- Try upgrading: `uv add prompt-toolkit --upgrade`

## Advanced Testing

### Test Retry Logic:
Ask intentionally ambiguous questions:
```
You: Show me the data
```
Should ask for clarification or retry with better query.

### Test Conversation Context:
```
You: How many users are from New York?
You: Show me their orders
You: What's the average order value for them?
```
Each question should build on the previous one.

### Test Edge Cases:
```
You: Show me orders from 2025
```
Should handle no results gracefully.

```
You: What's the average age of users?
```
Should explain column doesn't exist.

## Success Criteria

✓ Interactive session starts without errors
✓ Questions are answered accurately
✓ SQL queries are displayed with syntax highlighting
✓ Results shown in formatted tables
✓ Follow-up questions use context
✓ Special commands work (/schema, /history, etc.)
✓ Retry logic works for failed queries
✓ Exit command closes session gracefully
✓ No crashes or unhandled exceptions

Enjoy your interactive SQL chat! 🎉
