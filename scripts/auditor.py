"""Run data-quality checks against CSV files.

The CSVAuditor class keeps the loaded data and the results of each
check together.  Individual checks can be run independently, or callers can
use run_full_audit() to populate the complete report.
"""

import pandas as pd
from pathlib import Path
from .store_results import create_audit_table, insert_audit_result

class CSVAuditor:
    """Audit a CSV file for common data-quality problems.

    Attributes:
        filepath: Path to the CSV file being audited.
        df: The loaded CSV as a pandas DataFrame, or None until loading
            succeeds.
        report: A dictionary containing the results of completed checks. Each
            check writes to a named key such as "missing_values" or
            "duplicates".

    A file must be loaded successfully before any audit check is run. The
    methods intentionally leave the original DataFrame unchanged; all
    findings are stored in report.
    """

    def __init__(self, filepath):
        """Initialize an auditor for a CSV file.

        Args:
            filepath: Path to the CSV file to audit.
        """
        self.filepath = filepath
        self.df = None
        self.report = {}
        
    def load_csv(self):
        """Load the CSV file into df.

        Returns:
            True when pandas loads the file successfully; otherwise
            False after printing a user-facing error message.

        The method handles missing files and empty files explicitly. Other
        parsing errors are also reported as an unsuccessful load so callers
        can use the same boolean check for every failure mode.
        """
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
        """Count missing values in every column.

        Results are stored in report["missing_values"] as a mapping from
        column name to integer count.

        Raises:
            ValueError: If load_csv() has not successfully run.
        """
        if self.df is None:
            raise ValueError("Load a CSV before running an audit check.")

        missing_counts = {}
        for col_name in self.df.columns:
            missing_counts[col_name] = int(self.df[col_name].isna().sum())

        self.report['missing_values'] = missing_counts 
        
    def check_duplicate_rows(self):
        """Find rows that duplicate an earlier row exactly.

        Results are stored in report["duplicates"] with the number of
        duplicate rows and their DataFrame indices. Pandas marks the first
        occurrence as original, so only subsequent copies are reported.

        Raises:
            ValueError: If load_csv() has not successfully run.
        """
        if self.df is None:
            raise ValueError("Load a CSV before running an audit check.")

        duplicated_rows = self.df.duplicated()
        duplicates = {}
        duplicates['count'] = int(duplicated_rows.sum())
        duplicates['row_indices'] = self.df[duplicated_rows].index.tolist() 

        self.report['duplicates'] = duplicates 
  
    def report_column_types(self):
        """Record pandas' inferred type for each column.

        Results are stored in report["column_types"] as a mapping from
        column name to pandas dtype.

        Raises:
            ValueError: If load_csv() has not successfully run.
        """
        if self.df is None:
            raise ValueError("Load a CSV before running an audit check.")
        
        self.report['column_types'] = self.df.dtypes.to_dict() 

    def check_type_conversion(self):
        """Find non-missing values that cannot be converted to numbers.

        Results are stored in report["type_issues"] as a mapping from
        column name to the original values that failed conversion. This is a
        diagnostic conversion only; the DataFrame is not modified.

        Raises:
            ValueError: If load_csv() has not successfully run.
        """
        if self.df is None:
            raise ValueError("Load a CSV before running an audit check.")

        self.report['type_issues'] = {} 

        for col in self.df.columns:
            original = self.df[col]
            converted = pd.to_numeric(original, errors='coerce')

            # Coercion turns invalid values into NaN. Exclude genuine missing
            # values before casting to str so missing cells are not flagged.
            failed = original[original.notna() & converted.isna()].astype(str)

            self.report['type_issues'][col] = failed.tolist()
        
    
    def summarize_numeric_columns(self):
        """Calculate basic statistics for columns pandas inferred as numeric.

        Results are stored in report["numeric_summary"]. Each numeric
        column has mean, min, max, and std entries. Columns
        with no numeric dtype are omitted.

        Raises:
            ValueError: If load_csv() has not successfully run.
        """
        if self.df is None:
            raise ValueError("Load a CSV before running an audit check.")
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
        """Look for casing or surrounding-space differences in text columns.

        Results are stored in report["category_issues"] with one status
        message per object (text) column. Normalization is used only for
        comparison, so the original category values remain unchanged.

        Raises:
            ValueError: If load_csv() has not successfully run.
        """
        # Numeric columns cannot contain spelling or casing variations.
        if self.df is None:
            raise ValueError("Load a CSV before running an audit check.")
        alpha_cols = self.df.select_dtypes(include=['object', 'string'])        
        issues = {} 
        for col in alpha_cols.columns:
            unique_original = self.df[col].unique() 
            unique_normalized = self.df[col].str.lower().str.strip().unique() 

            if len(unique_normalized) < len(unique_original):
                # Different raw values collapse to the same normalized value.
                issues[col] = "Has inconsistent casing"
            else:
                issues[col] = "All consistent" 

        self.report['category_issues'] = issues 
    
    def check_invalid_dates(self):
        """Find non-missing values that pandas cannot parse as dates.

        Results are stored in report["date_issues"] as a mapping from
        column name to the original unparseable values. Parsing is performed
        for every column because CSV files do not provide a reliable schema;
        callers can decide which reported columns are intended to be dates.

        Raises:
            ValueError: If load_csv() has not successfully run.
        """
        if self.df is None:
            raise ValueError("Load a CSV before running an audit check.")

        self.report['date_issues'] = {}
        
        for col in self.df.columns: 
            original = self.df[col]
            converted = pd.to_datetime(self.df[col], errors='coerce') 

            invalid = original[(original.notna()) & (converted.isna())]

            self.report['date_issues'][col] = invalid.tolist() 
        
    
    def run_full_audit(self):
        """Run every available check and populate report.

        Checks run in a fixed order so the generated report has a stable
        structure. The method returns None; callers should inspect
        report or call generate_plain_language_report() afterward.

        Raises:
            ValueError: If the CSV has not been loaded successfully.
        """
        self.check_missing_values()
        self.check_duplicate_rows()
        self.report_column_types()
        self.check_type_conversion()
        self.summarize_numeric_columns()
        self.check_inconsistent_categories()
        self.check_invalid_dates()
    
    def generate_plain_language_report(self):
        """Render completed audit results as a human-readable string.

        Returns:
            A plain-text report containing each expected audit section.

        This method expects run_full_audit() (or all individual checks)
        to have populated the report keys it reads.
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
