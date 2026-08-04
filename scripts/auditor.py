import pandas as pd
from pathlib import Path
from store_results import create_audit_table, insert_audit_result

class CSVAuditor:
    def __init__(self, filepath):
        """
        Initialize the auditor with a CSV file.
        
        Args:
            filepath (str): Path to the CSV file to audit
        """
        self.filepath = filepath
        self.df = None
        self.report = {}
        
    def load_csv(self):
        """Load the CSV file into a pandas DataFrame."""
        try:
            self.df = pd.read_csv(self.filepath)
            print(f"CSV loaded: {len(self.df)} rows, {len(self.df.columns)} columns") 
            return True
        
        except FileNotFoundError:
            print("Error: The file could not be found.")
            return False

        except pd.errors.EmptyDataError:
            print("Error: The file is completely empty.")
            return False
        
        except Exception:
            print("Error: Not a valid CSV file or file not found.")
            return False 
    
    def check_missing_values(self):
        """
        Identify missing values in each column.
        Store results in self.report['missing_values']
        """
        if self.df is None:
            raise ValueError("Load a CSV before checking for missing values.")

        missing_counts = {}
        for col_name in self.df.columns:
            missing_counts[col_name] = int(self.df[col_name].isna().sum())

        self.report['missing_values'] = missing_counts 
        
    def check_duplicate_rows(self):
        """
        Detect completely duplicate rows.
        Store results in self.report['duplicates']
        """
        if self.df is None:
            raise ValueError("Load a CSV before checking for missing values.")

        duplicated_rows = self.df.duplicated()
        duplicates = {}
        duplicates['count'] = int(duplicated_rows.sum())
        duplicates['row_indices'] = self.df[duplicated_rows].index.tolist() 

        self.report['duplicates'] = duplicates 
  
    def report_column_types(self):
        """
        Report the inferred data type of each column.
        Store results in self.report['column_types']
        """
        if self.df is None:
            raise ValueError("Load a CSV before checking for missing values.")
        
        self.report['column_types'] = self.df.dtypes.to_dict() 

    def check_type_conversion(self):
        """
        Try to convert columns to numeric and flag values that fail.
        Store results in self.report['type_issues']
        """
        if self.df is None:
            raise ValueError("Load a CSV before checking for missing values.")       

        self.report['type_issues'] = {} 

        for col in self.df.columns:
            original = self.df[col].astype(str)
            converted = pd.to_numeric(self.df[col], errors='coerce')

            # Find the rows where conversion failed (original wasn't NaN but converted to NaN)
            failed = original[(original != 'nan') & (converted.isna())]

            self.report['type_issues'][col] = failed.tolist() 
    
    def summarize_numeric_columns(self):
        """
        For numeric columns, compute mean, min, max, std.
        Store results in self.report['numeric_summary']
        """
        if self.df is None:
            raise ValueError("Load a CSV before checking for missing values.")
        numeric_cols = self.df.select_dtypes(include='number')
        summary = {}
        for col in numeric_cols.columns:
            summary[col] = {
                'mean': numeric_cols[col].mean(),
                'min': numeric_cols[col].min(),
                'max': numeric_cols[col].max(),
                'std': numeric_cols[col].std() 
            }

        self.report['numeric_summary'] = summary 

    def check_inconsistent_categories(self):
        """
        Find category columns with inconsistent spelling/casing.
        Store results in self.report['category_issues']
        """
        # Excluding numeric columns.
        if self.df is None:
            raise ValueError("Load a CSV before checking for missing values.")
        alpha_cols = self.df.select_dtypes(include='object')        
        issues = {} 
        for col in alpha_cols.columns:
            unique_original = self.df[col].unique() 
            unique_normalized = self.df[col].str.lower().str.strip().unique() 

            if len(unique_normalized) < len(unique_original):
                # Inconsistency found
                issues[col] = "Has inconsistent casing"
            else:
                issues[col] = "All consistent" 

        self.report['category_issues'] = issues 
    
    def check_invalid_dates(self):
        """
        Identify rows with malformed or impossible dates.
        Store results in self.report['date_issues']
        """
        if self.df is None:
            raise ValueError("Load a CSV before checking for missing values.")

        self.report['date_issues'] = {}
        
        for col in self.df.columns: 
            original = self.df[col]
            converted = pd.to_datetime(self.df[col], errors='coerce') 

            invalid = original[(original.notna()) & (converted.isna())]

            self.report['date_issues'][col] = invalid.tolist() 
        
    
    def run_full_audit(self):
        """
        Run all checks and compile the full report.
        """
        self.check_missing_values()
        self.check_duplicate_rows()
        self.report_column_types()
        self.check_type_conversion()
        self.summarize_numeric_columns()
        self.check_inconsistent_categories()
        self.check_invalid_dates()
    
    def generate_plain_language_report(self):
        """
        Convert self.report into readable plain-language text.
        Return as a string.
        """
        report_text = "CSV Data Quality Audit Report\n"
        report_text += "=" * 30 + "\n\n"

        report_text += "Missing Values:\n"
        for col, count in self.report['missing_values'].items():
            report_text += f"- {col}: {count} missing\n"

        report_text += "\nDuplicate Rows:\n"
        report_text += f"- Count: {self.report['duplicates']['count']}\n"
        report_text += f"- Indices: {self.report['duplicates']['row_indices']}\n"

        report_text += "\nColumn Types:\n"
        for col, column_type in self.report['column_types'].items():
            report_text += f"- {col}: {column_type}\n"

        report_text += "\nType Conversion Issues:\n"
        for col, issues in self.report['type_issues'].items():
            report_text += f"- {col}: {issues if issues else 'none'}\n"

        report_text += "\nNumeric Summary:\n"
        for col, summary in self.report['numeric_summary'].items():
            report_text += (
                f"- {col}: mean={summary['mean']}, min={summary['min']}, "
                f"max={summary['max']}, std={summary['std']}\n"
            )

        report_text += "\nCategory Issues:\n"
        for col, issue in self.report['category_issues'].items():
            report_text += f"- {col}: {issue}\n"

        report_text += "\nInvalid Dates:\n"
        for col, dates in self.report['date_issues'].items():
            report_text += f"- {col}: {dates if dates else 'none'}\n"

        return report_text