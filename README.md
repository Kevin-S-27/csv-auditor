# CSV Auditor

CSV Auditor is a small Python project for checking the quality of CSV files with pandas. It identifies missing values, duplicate rows, data types, type conversion issues, numeric summaries, inconsistent categories, and invalid dates.

The implementation is intentionally non-destructive: audit checks inspect the
loaded DataFrame and store findings in `auditor.report`; they do not rewrite
the source CSV or coerce its values in place.

## Requirements

- Python 3
- pandas 3.0.5

Install the dependencies with:

```bash
pip install -r requirements.txt
```

## Usage

Create an auditor with the path to a CSV file, load the file, and run the audit:

```python
from scripts.auditor import CSVAuditor

auditor = CSVAuditor("data/example.csv")

if auditor.load_csv():
    auditor.run_full_audit()
    print(auditor.generate_plain_language_report())
```

If the file cannot be loaded, `load_csv()` prints an error message and returns `False`.

All checks require a successful call to `load_csv()`. Calling an audit method
before loading a file raises `ValueError`.

## Audit checks

`run_full_audit()` runs these checks:

- `check_missing_values()` counts missing values in each column.
- `check_duplicate_rows()` finds completely duplicated rows and their indices.
- `report_column_types()` reports pandas’ inferred type for each column.
- `check_type_conversion()` identifies values that cannot be converted to numbers.
- `summarize_numeric_columns()` calculates the mean, minimum, maximum, and standard deviation for numeric columns.
- `check_inconsistent_categories()` checks text columns for inconsistent casing or spacing.
- `check_invalid_dates()` identifies values that cannot be parsed as dates.

Each check stores its results in `auditor.report`. The report can be inspected directly:

```python
print(auditor.report["missing_values"])
```

Or converted into a readable summary:

```python
print(auditor.generate_plain_language_report())
```

The report uses these keys: `missing_values`, `duplicates`, `column_types`,
`type_issues`, `numeric_summary`, `category_issues`, and `date_issues`.
Individual method docstrings in `scripts/auditor.py` describe the shape of
each section and the assumptions used by the checks.

## Storing audit results

`scripts/store_results.py` provides helper functions for saving summary results to a SQLite database at `reports/audit_log.db`:

```python
from scripts.store_results import create_audit_table, insert_audit_result

create_audit_table()
insert_audit_result("data/example.csv", auditor.report, len(auditor.df))
```

Make sure the `reports` directory exists before using these functions.
The database stores aggregate counts for each audit, not the full lists of
problematic values. The detailed findings remain in `auditor.report`.
