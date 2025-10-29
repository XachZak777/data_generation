import os
import pandas as pd
import zipfile
import streamlit as st
from typing import Dict
import config


def ensure_directories():
    """Ensure required directories exist."""
    os.makedirs(config.UPLOAD_DIR, exist_ok=True)
    os.makedirs(config.GENERATED_DATA_DIR, exist_ok=True)


def save_uploaded_file(uploaded_file, directory: str) -> str:
    """Save uploaded file to directory and return the file path."""
    ensure_directories()
    
    file_path = os.path.join(directory, uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    
    return file_path


def export_data_to_zip(data: Dict[str, pd.DataFrame], filename: str = "generated_data.zip") -> str:
    """Export multiple DataFrames to a zip file with CSV files."""
    zip_path = os.path.join(config.GENERATED_DATA_DIR, filename)
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for table_name, df in data.items():
            csv_filename = f"{table_name}.csv"
            csv_data = df.to_csv(index=False)
            zipf.writestr(csv_filename, csv_data)
    
    return zip_path


def get_data_preview(data: Dict[str, pd.DataFrame], max_rows: int = 5) -> Dict[str, pd.DataFrame]:
    """Get preview of data with specified number of rows."""
    return {table: df.head(max_rows) for table, df in data.items()}


def format_file_size(size_bytes: int) -> str:
    """Format file size in human-readable format."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"

