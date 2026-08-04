import sqlite3

def create_audit_table():
    """Create the audit log table if it doesn't exist."""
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
    """Insert an audit result into the database."""
    from datetime import datetime

    # Extract numbers from the report
    missing_count = sum(1 for count in auditor_report['missing_values'].values() if count > 0)
    duplicate_count = auditor_report['duplicates']['count']
    type_count = sum(1 for issues in auditor_report['type_issues'].values() if issues)
    date_count = sum(1 for issues in auditor_report['date_issues'].values() if issues)
    category_count = sum(1 for issue in auditor_report['category_issues'].values() if 'inconsistent' in issue)
    # Insert into the table 
    conn = sqlite3.connect('reports/audit_log.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO audits (datetime, filename, missing_values, duplicate_rows, type_issues, invalid_dates, category_issues, rows_checked)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?) 
    ''', (datetime.now(), filename, missing_count, duplicate_count, type_count, date_count, category_count, rows_checked))

    conn.commit() 
    conn.close() 

    print(f"Audit logged: {filename} at {datetime.now()}") 