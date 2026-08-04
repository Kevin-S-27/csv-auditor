"""Persist compact audit summaries in a local SQLite database."""

import sqlite3

def create_audit_table():
    """Create the audits table if it does not already exist.

    The database is stored at reports/audit_log.db relative to the
    process's working directory. SQLite creates the database file itself,
    but the parent reports directory must already exist.
    """
    conn = sqlite3.connect('reports/audit_log.db')
    cursor = conn.cursor() 

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS audits (
        id INTEGER PRIMARY KEY,
        datetime TEXT,
        filename TEXT,
        missing_values INTEGER,
        duplicate_rows INTEGER,
        type_issues INTEGER,
        invalid_dates INTEGER,
        category_issues INTEGER,
        rows_checked INTEGER
    )
''')

    conn.commit() 
    conn.close() 

def insert_audit_result(filename, auditor_report, rows_checked):
    """Insert a compact summary of one completed audit.

    Args:
        filename: Name or path of the audited CSV file.
        auditor_report: The populated CSVAuditor.report dictionary.
        rows_checked: Number of rows in the audited DataFrame.

    The database stores counts of affected columns or rows rather than the
    full lists of problematic values. create_audit_table() should be called
    before this function when the database is being initialized.
    """
    from datetime import datetime

    # Convert detailed report sections into the aggregate counts used by the
    # audit log schema. The detailed findings remain available on the report.
    missing_count = sum(1 for count in auditor_report['missing_values'].values() if count > 0)
    duplicate_count = auditor_report['duplicates']['count']
    type_count = sum(1 for issues in auditor_report['type_issues'].values() if issues)
    date_count = sum(1 for issues in auditor_report['date_issues'].values() if issues)
    category_count = sum(1 for issue in auditor_report['category_issues'].values() if 'inconsistent' in issue)
    # Use parameterized SQL so filenames and other values are handled safely.
    conn = sqlite3.connect('reports/audit_log.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO audits (datetime, filename, missing_values, duplicate_rows, type_issues, invalid_dates, category_issues, rows_checked)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?) 
    ''', (datetime.now(), filename, missing_count, duplicate_count, type_count, date_count, category_count, rows_checked))

    conn.commit() 
    conn.close() 

    print(f"Audit logged: {filename} at {datetime.now()}")
