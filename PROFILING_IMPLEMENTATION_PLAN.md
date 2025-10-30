# Data Analyst Agent - Complete Implementation Plan

## 🎯 Project Goal

Transform the SQL Answer Engine into a comprehensive data analyst agent with:
1. **Data Profiling** - Automatic dataset summarization and statistics
2. **Quality Assessment** - Completeness, uniqueness, validity, consistency checks
3. **Insight Generation** - LLM-powered explanations and recommendations

---

## 📋 Quick Status

### Completed:
- ✅ Directory structure created (`core/profiling/`, `core/quality/`, `core/insights/`)
- ✅ __init__.py files created
- ✅ CTE query validation fixed (prerequisite)

### To Implement:
- [ ] Storage models and database tables (Phase 1)
- [ ] Column profiling logic (Phase 1)
- [ ] Quality check modules (Phase 2)
- [ ] Insights engine with LLM (Phase 3)
- [ ] CLI commands and display (Phase 4)
- [ ] Export functionality (Phase 4)

---

## 🏗️ Architecture Overview

```
sql_answer_engine/
├── core/
│   ├── profiling/
│   │   ├── __init__.py                 ✅ Created
│   │   ├── column_profiler.py          📝 Implement
│   │   ├── distribution_analyzer.py    📝 Implement
│   │   └── role_classifier.py          📝 Implement
│   ├── quality/
│   │   ├── __init__.py                 ✅ Created
│   │   ├── completeness_check.py       📝 Implement
│   │   ├── uniqueness_check.py         📝 Implement
│   │   ├── validity_check.py           📝 Implement
│   │   └── consistency_check.py        📝 Implement
│   └── insights/
│       ├── __init__.py                 ✅ Created
│       ├── rule_engine.py              📝 Implement
│       └── insight_generator.py        📝 Implement
├── agents/
│   └── insights_agent.py               📝 Implement
├── storage/
│   └── models.py                       📝 Update (add profiling models)
│   └── metadata_store.py               📝 Update (add profiling tables)
├── utils/
│   ├── display.py                      📝 Update (add profiling displays)
│   └── export.py                       📝 Create
└── main.py / core/interactive.py       📝 Update (add commands)
```

---

## 📦 Phase 1: Core Profiling (Foundation)

### 1.1 Update Storage Models

**File**: `storage/models.py`

**Add these models** (append to existing file):

```python
# ============================================================================
# Profiling Models
# ============================================================================

class ColumnProfile(BaseModel):
    """Profile for a single column."""

    # Basic info
    column_name: str
    data_type: str
    inferred_role: str  # 'id', 'category', 'numeric', 'binary', 'date', 'text', 'target'

    # Count statistics
    count: int
    null_count: int
    null_percentage: float
    unique_count: int
    cardinality_ratio: float  # unique_count / count

    # Numeric statistics (None if not numeric)
    mean: float | None = None
    median: float | None = None
    std: float | None = None
    min_value: float | None = None
    max_value: float | None = None
    q25: float | None = None
    q50: float | None = None
    q75: float | None = None

    # Distribution
    skewness: float | None = None
    kurtosis: float | None = None
    outlier_count: int = 0
    outliers_sample: list[Any] = Field(default_factory=list)

    # Categorical statistics (None if not categorical)
    top_values: list[dict[str, Any]] = Field(default_factory=list)  # [{"value": "x", "count": 10, "percentage": 5.0}]

    # Text statistics (if applicable)
    min_length: int | None = None
    max_length: int | None = None
    avg_length: float | None = None

    # Quality flags
    has_nulls: bool = False
    has_outliers: bool = False
    is_unique: bool = False
    is_constant: bool = False  # All values are the same


class TableProfile(BaseModel):
    """Complete profile for a table."""

    id: int | None = None
    database_id: int
    table_name: str

    # Row/column counts
    row_count: int
    column_count: int

    # Column profiles
    column_profiles: list[dict[str, Any]]  # Serialized ColumnProfile objects

    # Overall quality scores (0-100)
    completeness_score: float = 0.0
    uniqueness_score: float = 0.0
    validity_score: float = 0.0
    consistency_score: float = 0.0
    overall_quality_score: float = 0.0

    # Metadata
    profiled_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    profile_duration_seconds: float = 0.0


class QualityReport(BaseModel):
    """Quality assessment results for a table."""

    id: int | None = None
    database_id: int
    table_name: str

    # Detailed results (stored as JSON in DB)
    completeness_result: dict[str, Any]
    uniqueness_result: dict[str, Any]
    validity_result: dict[str, Any]
    consistency_result: dict[str, Any]

    # Generated insights
    insights: list[dict[str, Any]]  # Serialized DataInsight objects

    # Metadata
    assessed_at: str = Field(default_factory=lambda: datetime.now().isoformat())


# ============================================================================
# Quality Check Result Models
# ============================================================================

class CompletenessResult(BaseModel):
    """Results from completeness check."""

    score: float  # 0-100
    total_cells: int
    missing_cells: int
    missing_percentage: float
    columns_with_missing: list[dict[str, Any]]  # [{"column": "name", "missing": 10, "percentage": 5.0}]
    critical_missing: list[str]  # Columns with >50% missing

    def get_severity(self) -> str:
        if self.score >= 95:
            return "EXCELLENT"
        elif self.score >= 80:
            return "GOOD"
        elif self.score >= 60:
            return "FAIR"
        else:
            return "POOR"


class UniquenessResult(BaseModel):
    """Results from uniqueness check."""

    score: float  # 0-100
    total_rows: int
    duplicate_rows: int
    duplicate_percentage: float
    duplicate_groups: list[dict[str, Any]]  # Sample duplicate groups

    # Per-column uniqueness violations
    uniqueness_violations: list[dict[str, Any]]  # Columns that should be unique but aren't


class ValidityResult(BaseModel):
    """Results from validity check."""

    score: float  # 0-100
    total_values: int
    invalid_values: int
    invalid_percentage: float

    # Per-column validity issues
    validation_issues: list[dict[str, Any]]  # [{"column": "price", "rule": "non-negative", "violations": 5}]


class ConsistencyResult(BaseModel):
    """Results from consistency check."""

    score: float  # 0-100
    inconsistencies_found: int

    # Specific consistency issues
    referential_violations: list[dict[str, Any]]  # FK not in parent table
    logical_violations: list[dict[str, Any]]  # start_date > end_date
    cross_column_violations: list[dict[str, Any]]  # source == destination


# ============================================================================
# Insight Models
# ============================================================================

class DataInsight(BaseModel):
    """A single insight about the data."""

    category: str  # 'quality', 'profiling', 'pattern', 'recommendation'
    severity: str  # 'critical', 'warning', 'info', 'success'
    title: str
    description: str
    affected_columns: list[str] = Field(default_factory=list)
    recommendation: str | None = None
    confidence: float = 1.0  # 0.0-1.0
```

---

### 1.2 Update Metadata Store

**File**: `storage/metadata_store.py`

**Add at the end of file** (after existing CREATE_SETTINGS_TABLE):

```python
CREATE_TABLE_PROFILES_TABLE = """
CREATE TABLE IF NOT EXISTS table_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    database_id INTEGER NOT NULL,
    table_name TEXT NOT NULL,
    row_count INTEGER NOT NULL,
    column_count INTEGER NOT NULL,
    column_profiles TEXT NOT NULL,  -- JSON array
    completeness_score REAL DEFAULT 0.0,
    uniqueness_score REAL DEFAULT 0.0,
    validity_score REAL DEFAULT 0.0,
    consistency_score REAL DEFAULT 0.0,
    overall_quality_score REAL DEFAULT 0.0,
    profiled_at TEXT NOT NULL,
    profile_duration_seconds REAL DEFAULT 0.0,
    FOREIGN KEY(database_id) REFERENCES databases(id) ON DELETE CASCADE,
    UNIQUE(database_id, table_name)
);
"""

CREATE_QUALITY_REPORTS_TABLE = """
CREATE TABLE IF NOT EXISTS quality_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    database_id INTEGER NOT NULL,
    table_name TEXT NOT NULL,
    completeness_result TEXT NOT NULL,  -- JSON
    uniqueness_result TEXT NOT NULL,    -- JSON
    validity_result TEXT NOT NULL,      -- JSON
    consistency_result TEXT NOT NULL,   -- JSON
    insights TEXT NOT NULL,             -- JSON array
    assessed_at TEXT NOT NULL,
    FOREIGN KEY(database_id) REFERENCES databases(id) ON DELETE CASCADE
);
"""
```

**Update `initialize()` method**:

```python
async def initialize(self) -> None:
    """Create database tables if they don't exist."""
    async with aiosqlite.connect(self.db_path) as db:
        await db.execute(CREATE_DATABASES_TABLE)
        await db.execute(CREATE_SCHEMAS_TABLE)
        await db.execute(CREATE_SETTINGS_TABLE)
        await db.execute(CREATE_TABLE_PROFILES_TABLE)  # NEW
        await db.execute(CREATE_QUALITY_REPORTS_TABLE)  # NEW
        await db.commit()
```

**Add new methods** (at the end of MetadataStore class):

```python
# ========================================================================
# Table Profile Operations
# ========================================================================

async def save_table_profile(self, profile: "TableProfile") -> int:
    """Save or update table profile.

    Args:
        profile: TableProfile object

    Returns:
        ID of the saved profile
    """
    async with aiosqlite.connect(self.db_path) as db:
        cursor = await db.execute(
            """
            INSERT INTO table_profiles (
                database_id, table_name, row_count, column_count,
                column_profiles, completeness_score, uniqueness_score,
                validity_score, consistency_score, overall_quality_score,
                profiled_at, profile_duration_seconds
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(database_id, table_name) DO UPDATE SET
                row_count = excluded.row_count,
                column_count = excluded.column_count,
                column_profiles = excluded.column_profiles,
                completeness_score = excluded.completeness_score,
                uniqueness_score = excluded.uniqueness_score,
                validity_score = excluded.validity_score,
                consistency_score = excluded.consistency_score,
                overall_quality_score = excluded.overall_quality_score,
                profiled_at = excluded.profiled_at,
                profile_duration_seconds = excluded.profile_duration_seconds
            """,
            (
                profile.database_id,
                profile.table_name,
                profile.row_count,
                profile.column_count,
                json.dumps(profile.column_profiles),
                profile.completeness_score,
                profile.uniqueness_score,
                profile.validity_score,
                profile.consistency_score,
                profile.overall_quality_score,
                profile.profiled_at,
                profile.profile_duration_seconds,
            ),
        )
        await db.commit()
        return cursor.lastrowid


async def get_table_profile(
    self, database_id: int, table_name: str
) -> "TableProfile | None":
    """Get table profile.

    Args:
        database_id: Database ID
        table_name: Table name

    Returns:
        TableProfile if found, None otherwise
    """
    from storage.models import TableProfile

    async with aiosqlite.connect(self.db_path) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM table_profiles WHERE database_id = ? AND table_name = ?",
            (database_id, table_name),
        )
        row = await cursor.fetchone()

        if row:
            row_dict = dict(row)
            row_dict["column_profiles"] = json.loads(row_dict["column_profiles"])
            return TableProfile(**row_dict)
        return None


async def get_all_table_profiles(self, database_id: int) -> list["TableProfile"]:
    """Get all table profiles for a database.

    Args:
        database_id: Database ID

    Returns:
        List of TableProfile objects
    """
    from storage.models import TableProfile

    async with aiosqlite.connect(self.db_path) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM table_profiles WHERE database_id = ? ORDER BY table_name",
            (database_id,),
        )
        rows = await cursor.fetchall()

        profiles = []
        for row in rows:
            row_dict = dict(row)
            row_dict["column_profiles"] = json.loads(row_dict["column_profiles"])
            profiles.append(TableProfile(**row_dict))

        return profiles


# ========================================================================
# Quality Report Operations
# ========================================================================

async def save_quality_report(self, report: "QualityReport") -> int:
    """Save quality report.

    Args:
        report: QualityReport object

    Returns:
        ID of the saved report
    """
    async with aiosqlite.connect(self.db_path) as db:
        cursor = await db.execute(
            """
            INSERT INTO quality_reports (
                database_id, table_name, completeness_result,
                uniqueness_result, validity_result, consistency_result,
                insights, assessed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report.database_id,
                report.table_name,
                json.dumps(report.completeness_result),
                json.dumps(report.uniqueness_result),
                json.dumps(report.validity_result),
                json.dumps(report.consistency_result),
                json.dumps(report.insights),
                report.assessed_at,
            ),
        )
        await db.commit()
        return cursor.lastrowid


async def get_latest_quality_report(
    self, database_id: int, table_name: str
) -> "QualityReport | None":
    """Get most recent quality report for a table.

    Args:
        database_id: Database ID
        table_name: Table name

    Returns:
        QualityReport if found, None otherwise
    """
    from storage.models import QualityReport

    async with aiosqlite.connect(self.db_path) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT * FROM quality_reports
            WHERE database_id = ? AND table_name = ?
            ORDER BY assessed_at DESC
            LIMIT 1
            """,
            (database_id, table_name),
        )
        row = await cursor.fetchone()

        if row:
            row_dict = dict(row)
            row_dict["completeness_result"] = json.loads(row_dict["completeness_result"])
            row_dict["uniqueness_result"] = json.loads(row_dict["uniqueness_result"])
            row_dict["validity_result"] = json.loads(row_dict["validity_result"])
            row_dict["consistency_result"] = json.loads(row_dict["consistency_result"])
            row_dict["insights"] = json.loads(row_dict["insights"])
            return QualityReport(**row_dict)
        return None
```

---

### 1.3 Implement Column Profiler

**File**: `core/profiling/column_profiler.py`

```python
"""Column-level profiling and statistics computation."""

from typing import Any
from core.db_manager import DatabaseManager
from storage.models import ColumnProfile


class ColumnProfiler:
    """Computes statistics and profiles for individual columns."""

    def __init__(self, db_manager: DatabaseManager):
        """Initialize column profiler.

        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager

    def profile_column(
        self,
        table_name: str,
        column_name: str,
        column_type: str,
        sample_size: int = 10000
    ) -> ColumnProfile:
        """Profile a single column.

        Args:
            table_name: Name of the table
            column_name: Name of the column
            column_type: SQL data type of the column
            sample_size: Number of rows to sample for statistics

        Returns:
            ColumnProfile with computed statistics
        """
        # Get basic counts
        count_query = f"""
            SELECT
                COUNT(*) as total_count,
                COUNT("{column_name}") as non_null_count,
                COUNT(*) - COUNT("{column_name}") as null_count,
                COUNT(DISTINCT "{column_name}") as unique_count
            FROM "{table_name}"
        """
        count_result = self.db_manager.execute_query(count_query)[0]

        total_count = count_result['total_count']
        non_null_count = count_result['non_null_count']
        null_count = count_result['null_count']
        unique_count = count_result['unique_count']

        # Calculate percentages
        null_percentage = (null_count / total_count * 100) if total_count > 0 else 0
        cardinality_ratio = (unique_count / total_count) if total_count > 0 else 0

        # Initialize profile
        profile = ColumnProfile(
            column_name=column_name,
            data_type=column_type,
            inferred_role='unknown',  # Will be set later
            count=total_count,
            null_count=null_count,
            null_percentage=null_percentage,
            unique_count=unique_count,
            cardinality_ratio=cardinality_ratio,
            has_nulls=(null_count > 0),
            is_unique=(unique_count == total_count and total_count > 0),
            is_constant=(unique_count == 1 and non_null_count > 0),
        )

        # Determine if numeric or categorical based on type
        is_numeric = self._is_numeric_type(column_type)
        is_categorical = self._is_categorical_candidate(column_type, cardinality_ratio, total_count)

        if is_numeric:
            self._add_numeric_stats(profile, table_name, column_name)

        if is_categorical or unique_count <= 100:  # Get top values for low-cardinality columns
            self._add_categorical_stats(profile, table_name, column_name)

        if self._is_text_type(column_type):
            self._add_text_stats(profile, table_name, column_name)

        return profile

    def _is_numeric_type(self, column_type: str) -> bool:
        """Check if column type is numeric."""
        numeric_types = ['INTEGER', 'REAL', 'NUMERIC', 'FLOAT', 'DOUBLE', 'INT', 'BIGINT', 'SMALLINT']
        return any(t in column_type.upper() for t in numeric_types)

    def _is_categorical_candidate(self, column_type: str, cardinality_ratio: float, total_count: int) -> bool:
        """Check if column is likely categorical."""
        # Text type with low cardinality
        if self._is_text_type(column_type):
            return cardinality_ratio < 0.1 and total_count > 10
        return False

    def _is_text_type(self, column_type: str) -> bool:
        """Check if column type is text."""
        text_types = ['TEXT', 'VARCHAR', 'CHAR', 'STRING', 'CLOB']
        return any(t in column_type.upper() for t in text_types)

    def _add_numeric_stats(self, profile: ColumnProfile, table_name: str, column_name: str):
        """Add numeric statistics to profile."""
        stats_query = f"""
            SELECT
                AVG("{column_name}") as mean,
                MIN("{column_name}") as min_val,
                MAX("{column_name}") as max_val
            FROM "{table_name}"
            WHERE "{column_name}" IS NOT NULL
        """

        try:
            stats_result = self.db_manager.execute_query(stats_query)[0]

            profile.mean = float(stats_result['mean']) if stats_result['mean'] is not None else None
            profile.min_value = float(stats_result['min_val']) if stats_result['min_val'] is not None else None
            profile.max_value = float(stats_result['max_val']) if stats_result['max_val'] is not None else None

            # Get sample data for percentiles and std deviation
            sample_query = f"""
                SELECT "{column_name}" as value
                FROM "{table_name}"
                WHERE "{column_name}" IS NOT NULL
                ORDER BY RANDOM()
                LIMIT 10000
            """
            sample_data = self.db_manager.execute_query(sample_query)

            if sample_data:
                values = [float(row['value']) for row in sample_data]

                # Calculate standard deviation
                if len(values) > 1 and profile.mean is not None:
                    variance = sum((x - profile.mean) ** 2 for x in values) / (len(values) - 1)
                    profile.std = variance ** 0.5

                # Calculate percentiles
                sorted_values = sorted(values)
                n = len(sorted_values)
                profile.q25 = sorted_values[int(n * 0.25)] if n > 0 else None
                profile.q50 = sorted_values[int(n * 0.50)] if n > 0 else None
                profile.q75 = sorted_values[int(n * 0.75)] if n > 0 else None

                # Calculate skewness (simple method)
                if profile.std and profile.std > 0 and profile.mean is not None:
                    skewness_sum = sum(((x - profile.mean) / profile.std) ** 3 for x in values)
                    profile.skewness = skewness_sum / len(values)

        except Exception as e:
            # If numeric stats fail, this might not be a proper numeric column
            pass

    def _add_categorical_stats(self, profile: ColumnProfile, table_name: str, column_name: str):
        """Add categorical statistics to profile."""
        top_values_query = f"""
            SELECT
                "{column_name}" as value,
                COUNT(*) as count
            FROM "{table_name}"
            WHERE "{column_name}" IS NOT NULL
            GROUP BY "{column_name}"
            ORDER BY count DESC
            LIMIT 10
        """

        try:
            top_values = self.db_manager.execute_query(top_values_query)

            profile.top_values = [
                {
                    "value": str(row['value']),
                    "count": row['count'],
                    "percentage": (row['count'] / profile.count * 100) if profile.count > 0 else 0
                }
                for row in top_values
            ]
        except Exception:
            pass

    def _add_text_stats(self, profile: ColumnProfile, table_name: str, column_name: str):
        """Add text-specific statistics to profile."""
        length_query = f"""
            SELECT
                MIN(LENGTH("{column_name}")) as min_len,
                MAX(LENGTH("{column_name}")) as max_len,
                AVG(LENGTH("{column_name}")) as avg_len
            FROM "{table_name}"
            WHERE "{column_name}" IS NOT NULL
        """

        try:
            length_result = self.db_manager.execute_query(length_query)[0]

            profile.min_length = length_result['min_len']
            profile.max_length = length_result['max_len']
            profile.avg_length = length_result['avg_len']
        except Exception:
            pass

    def profile_table(self, table_name: str, columns: list[dict]) -> list[ColumnProfile]:
        """Profile all columns in a table.

        Args:
            table_name: Name of the table
            columns: List of column metadata dicts with 'column_name' and 'data_type'

        Returns:
            List of ColumnProfile objects
        """
        profiles = []

        for column in columns:
            try:
                profile = self.profile_column(
                    table_name,
                    column['column_name'],
                    column['data_type']
                )
                profiles.append(profile)
            except Exception as e:
                print(f"Warning: Failed to profile column {column['column_name']}: {e}")
                # Create minimal profile
                profiles.append(ColumnProfile(
                    column_name=column['column_name'],
                    data_type=column['data_type'],
                    inferred_role='unknown',
                    count=0,
                    null_count=0,
                    null_percentage=0,
                    unique_count=0,
                    cardinality_ratio=0,
                ))

        return profiles
```

---

### 1.4 Implement Role Classifier

**File**: `core/profiling/role_classifier.py`

```python
"""Column role classification based on characteristics."""

from storage.models import ColumnProfile


class RoleClassifier:
    """Infers the semantic role of columns."""

    @staticmethod
    def classify_role(profile: ColumnProfile) -> str:
        """Classify column role based on profile.

        Args:
            profile: ColumnProfile object

        Returns:
            Role string: 'id', 'category', 'numeric', 'binary', 'date', 'text', 'target'
        """
        # Check for ID column
        if RoleClassifier._is_id_column(profile):
            return 'id'

        # Check for binary column
        if RoleClassifier._is_binary_column(profile):
            return 'binary'

        # Check for date column
        if RoleClassifier._is_date_column(profile):
            return 'date'

        # Check for categorical column
        if RoleClassifier._is_categorical_column(profile):
            return 'category'

        # Check for numeric column
        if RoleClassifier._is_numeric_column(profile):
            return 'numeric'

        # Default to text
        return 'text'

    @staticmethod
    def _is_id_column(profile: ColumnProfile) -> bool:
        """Check if column is likely an ID."""
        # High cardinality (>95% unique) or perfectly unique
        if profile.is_unique:
            return True

        if profile.cardinality_ratio > 0.95:
            return True

        # Column name suggests ID
        name_lower = profile.column_name.lower()
        if name_lower in ('id', 'pk', 'key') or name_lower.endswith('_id'):
            return True

        return False

    @staticmethod
    def _is_binary_column(profile: ColumnProfile) -> bool:
        """Check if column is binary (2 distinct values)."""
        return profile.unique_count == 2

    @staticmethod
    def _is_date_column(profile: ColumnProfile) -> bool:
        """Check if column is a date."""
        # Check data type
        date_types = ['DATE', 'DATETIME', 'TIMESTAMP', 'TIME']
        if any(t in profile.data_type.upper() for t in date_types):
            return True

        # Check column name
        name_lower = profile.column_name.lower()
        date_indicators = ['date', 'time', 'timestamp', 'created', 'updated', 'modified']
        if any(ind in name_lower for ind in date_indicators):
            return True

        return False

    @staticmethod
    def _is_categorical_column(profile: ColumnProfile) -> bool:
        """Check if column is categorical."""
        # Low cardinality (<10% unique)
        if profile.cardinality_ratio < 0.1 and profile.unique_count > 1:
            return True

        # Less than 50 unique values and text type
        if profile.unique_count <= 50 and 'TEXT' in profile.data_type.upper():
            return True

        return False

    @staticmethod
    def _is_numeric_column(profile: ColumnProfile) -> bool:
        """Check if column is numeric."""
        # Has numeric statistics
        if profile.mean is not None:
            return True

        # Numeric data type
        numeric_types = ['INTEGER', 'REAL', 'NUMERIC', 'FLOAT', 'INT']
        return any(t in profile.data_type.upper() for t in numeric_types)

    @classmethod
    def classify_all(cls, profiles: list[ColumnProfile]) -> list[ColumnProfile]:
        """Classify roles for all column profiles.

        Args:
            profiles: List of ColumnProfile objects

        Returns:
            Same list with inferred_role populated
        """
        for profile in profiles:
            profile.inferred_role = cls.classify_role(profile)

        return profiles
```

---

## 📦 Phase 2: Quality Checks (To Implement Next)

### File Structure:
- `core/quality/completeness_check.py` - Check for missing values
- `core/quality/uniqueness_check.py` - Check for duplicates
- `core/quality/validity_check.py` - Check for invalid values
- `core/quality/consistency_check.py` - Check for logical consistency

### Key Patterns:
Each checker follows this pattern:

```python
class CompletenessChecker:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager

    def check(self, table_name: str, column_profiles: list[ColumnProfile]) -> CompletenessResult:
        # Run checks
        # Compute score
        # Return result
        pass
```

---

## 📦 Phase 3: Insights Generation (To Implement)

### File Structure:
- `core/insights/rule_engine.py` - Rule-based pattern detection
- `agents/insights_agent.py` - LLM-powered explanation agent

### Rule Engine Pattern:

```python
class QualityRule:
    name: str
    condition: Callable[[ColumnProfile], bool]
    severity: str
    message_template: str

class RuleEngine:
    RULES = [
        QualityRule(
            name="high_null_rate",
            condition=lambda p: p.null_percentage > 30,
            severity="warning",
            message_template="Column '{column}' has {null_pct:.1f}% missing values"
        ),
        # ... more rules
    ]

    def detect_patterns(self, profiles: list[ColumnProfile]) -> list[dict]:
        # Apply rules
        # Return detected patterns
        pass
```

### Insights Agent Pattern:

```python
from pydantic_ai import Agent
from storage.models import DataInsight

class InsightsGenerator:
    def __init__(self):
        self.model = get_gemini_model()
        self.agent = Agent(
            self.model,
            output_type=list[DataInsight],
            instructions=INSIGHTS_PROMPT
        )

    async def generate_insights(
        self,
        profiles: list[ColumnProfile],
        quality_results: dict,
        detected_patterns: list
    ) -> list[DataInsight]:
        # Build context
        # Run agent
        # Return insights
        pass
```

---

## 📦 Phase 4: CLI Integration (To Implement)

### Add to `core/interactive.py`:

```python
# In command handler section:

elif command.startswith("/profile"):
    parts = user_input.split()
    table_name = parts[1] if len(parts) > 1 else None
    await handle_profile_command(chat_session, db_info, schemas, table_name)

elif command.startswith("/quality"):
    parts = user_input.split()
    table_name = parts[1] if len(parts) > 1 else None
    await handle_quality_command(chat_session, db_info, schemas, table_name)

elif command.startswith("/insights"):
    await handle_insights_command(chat_session, db_info, schemas)
```

### Handler Functions:

```python
async def handle_profile_command(
    chat_session,
    db_info,
    schemas,
    table_name: str | None
):
    """Handle /profile command."""
    from core.profiling.column_profiler import ColumnProfiler
    from core.profiling.role_classifier import RoleClassifier
    from storage.models import TableProfile
    from utils.display import print_profile_summary
    import time

    store = MetadataStore()
    db_manager = DatabaseManager(db_info.path)
    profiler = ColumnProfiler(db_manager)

    # Determine which tables to profile
    tables_to_profile = []
    if table_name:
        # Profile specific table
        schema = next((s for s in schemas if s.table_name == table_name), None)
        if not schema:
            print_error(f"Table '{table_name}' not found")
            return
        tables_to_profile = [schema]
    else:
        # Profile all tables
        tables_to_profile = schemas

    # Profile each table
    for schema in tables_to_profile:
        print_step("📊", f"Profiling table: {schema.table_name}")

        start_time = time.time()

        # Get columns from schema
        columns = schema.original_metadata.get('columns', [])

        # Profile columns
        with create_progress() as progress:
            task = progress.add_task(
                f"Analyzing {len(columns)} columns...",
                total=None
            )

            column_profiles = profiler.profile_table(schema.table_name, columns)

            # Classify roles
            column_profiles = RoleClassifier.classify_all(column_profiles)

        duration = time.time() - start_time

        # Get row count
        row_count_query = f'SELECT COUNT(*) as count FROM "{schema.table_name}"'
        row_count = db_manager.execute_query(row_count_query)[0]['count']

        # Create table profile
        table_profile = TableProfile(
            database_id=db_info.id,
            table_name=schema.table_name,
            row_count=row_count,
            column_count=len(columns),
            column_profiles=[p.model_dump() for p in column_profiles],
            profile_duration_seconds=duration
        )

        # Save profile
        await store.save_table_profile(table_profile)

        # Display profile
        print_profile_summary(table_profile, column_profiles)

        print_success(f"Profile saved for {schema.table_name}")
```

---

## 🎨 Display Updates

### Add to `utils/display.py`:

```python
def print_profile_summary(
    table_profile: TableProfile,
    column_profiles: list[ColumnProfile]
) -> None:
    """Display table profile summary."""

    # Header panel
    header_text = f"""Rows: {table_profile.row_count:,}
Columns: {table_profile.column_count}
Profiled at: {table_profile.profiled_at.split('T')[0]}
Duration: {table_profile.profile_duration_seconds:.2f}s"""

    print_panel(header_text, f"Table Profile: {table_profile.table_name}", style="cyan")

    # Column profiles table
    table = Table(title="Column Profiles", show_header=True, header_style="bold magenta")
    table.add_column("Column", style="cyan")
    table.add_column("Type", style="green")
    table.add_column("Role", style="yellow")
    table.add_column("Nulls", style="red")
    table.add_column("Unique", style="blue")
    table.add_column("Stats", style="white")

    for profile in column_profiles:
        # Format stats based on role
        if profile.inferred_role == 'numeric' and profile.mean is not None:
            stats = f"{profile.mean:.2f} ± {profile.std:.2f}" if profile.std else f"{profile.mean:.2f}"
        elif profile.inferred_role == 'category' and profile.top_values:
            top_val = profile.top_values[0]
            stats = f"Top: {top_val['value'][:15]}({top_val['count']})"
        elif profile.inferred_role == 'text' and profile.avg_length:
            stats = f"Avg len: {profile.avg_length:.0f}"
        else:
            stats = "N/A"

        table.add_row(
            profile.column_name,
            profile.data_type[:10],
            profile.inferred_role,
            f"{profile.null_percentage:.1f}%",
            f"{profile.unique_count:,}",
            stats
        )

    console.print(table)


def print_quality_scores(
    completeness: float,
    uniqueness: float,
    validity: float,
    consistency: float
) -> None:
    """Display quality scores with progress bars."""

    def score_bar(score: float, width: int = 25) -> str:
        filled = int(score / 100 * width)
        return "█" * filled + "░" * (width - filled)

    scores_text = f"""Completeness:  {completeness:5.1f}/100  {score_bar(completeness)}
Uniqueness:    {uniqueness:5.1f}/100  {score_bar(uniqueness)}
Validity:      {validity:5.1f}/100  {score_bar(validity)}
Consistency:   {consistency:5.1f}/100  {score_bar(consistency)}"""

    print_panel(scores_text, "Quality Scores", style="blue")


def print_insights(insights: list[DataInsight]) -> None:
    """Display insights grouped by severity."""

    # Group by severity
    critical = [i for i in insights if i.severity == 'critical']
    warnings = [i for i in insights if i.severity == 'warning']
    info = [i for i in insights if i.severity == 'info']
    success = [i for i in insights if i.severity == 'success']

    insights_text = ""

    for insight in critical:
        insights_text += f"\n🔴 CRITICAL: {insight.title}\n"
        insights_text += f"   {insight.description}\n"
        if insight.recommendation:
            insights_text += f"   → {insight.recommendation}\n"

    for insight in warnings:
        insights_text += f"\n⚠️  WARNING: {insight.title}\n"
        insights_text += f"   {insight.description}\n"
        if insight.recommendation:
            insights_text += f"   → {insight.recommendation}\n"

    for insight in info:
        insights_text += f"\nℹ️  INFO: {insight.title}\n"
        insights_text += f"   {insight.description}\n"

    for insight in success:
        insights_text += f"\n✓ GOOD: {insight.title}\n"
        insights_text += f"   {insight.description}\n"

    print_panel(insights_text.strip(), "Insights", style="yellow")
```

---

## 🚀 Quick Start After Session Refresh

### Step 1: Update Dependencies

```bash
# Add to pyproject.toml dependencies
"numpy>=1.24.0",
"scipy>=1.10.0",

# Then run
uv sync
```

### Step 2: Verify Structure

```bash
ls -la core/profiling/    # Should have __init__.py
ls -la core/quality/      # Should have __init__.py
ls -la core/insights/     # Should have __init__.py
```

### Step 3: Start with Storage Updates

1. Update `storage/models.py` with profiling models
2. Update `storage/metadata_store.py` with new tables and methods
3. Test: `uv run python main.py init test_db.db` (should create new tables)

### Step 4: Implement Profiler

1. Create `core/profiling/column_profiler.py`
2. Create `core/profiling/role_classifier.py`
3. Test profiling in isolation

### Step 5: Add CLI Command

1. Update `core/interactive.py` with `/profile` command
2. Update `utils/display.py` with display functions
3. Test: `uv run python main.py testdb` then `/profile users`

---

## 📝 Testing Checklist

- [ ] Storage models can be instantiated
- [ ] Metadata tables are created
- [ ] Column profiler computes basic stats
- [ ] Role classifier assigns correct roles
- [ ] /profile command works
- [ ] Profile results display correctly
- [ ] Profiles are saved to database
- [ ] Profiles can be retrieved

---

## 🎯 Success Criteria

### Phase 1 Complete When:
- User can run `/profile` in interactive session
- Column statistics are computed and displayed
- Results are stored in metadata DB
- Display shows role classification

### Full Project Complete When:
- All quality checks implemented
- LLM insights generation works
- Export to JSON/HTML/Markdown
- Documentation updated
- All tests passing

---

## 💡 Tips for Implementation

1. **Start Small**: Get basic profiling working first
2. **Test Incrementally**: Test each module in isolation
3. **Use Sample Data**: Create small test databases
4. **SQL-First**: Compute stats in SQL when possible (faster)
5. **Handle Errors**: Wrap in try-except, log warnings
6. **Cache Results**: Store profiles to avoid recomputation
7. **Async Everything**: Keep UI responsive with async/await

---

## 🔗 Related Files

- Current: `core/query_executor.py` (recently updated with CTE support)
- Current: `storage/metadata_store.py` (has schema storage pattern)
- Current: `utils/display.py` (has Rich formatting examples)
- Reference: `agents/enrichment_agent.py` (for LLM agent pattern)

---

**Ready to implement! Start with Phase 1, storage updates first.**
