import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Optional, Dict
import streamlit as st
import io
import base64
from PIL import Image


class DataVisualizer:
    """Generate data visualizations using Seaborn and Matplotlib."""
    
    def __init__(self):
        # Set style
        plt.style.use('seaborn-v0_8-darkgrid')
        sns.set_palette("husl")
    
    def create_visualization(
        self,
        df: pd.DataFrame,
        viz_type: str,
        x_axis: Optional[str] = None,
        y_axis: Optional[str] = None,
        title: Optional[str] = None
    ):
        """
        Create a visualization based on the type and data.
        
        Returns:
            BytesIO object containing the image
        """
        if df.empty:
            return None
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Set title
        if title:
            fig.suptitle(title, fontsize=16, fontweight='bold')
        elif viz_type != 'table':
            fig.suptitle(f"Data Visualization", fontsize=16, fontweight='bold')
        
        try:
            if viz_type == 'bar':
                self._create_bar_chart(df, x_axis, y_axis, ax)
            elif viz_type == 'line':
                self._create_line_chart(df, x_axis, y_axis, ax)
            elif viz_type == 'pie':
                self._create_pie_chart(df, x_axis, y_axis, ax)
            elif viz_type == 'hist':
                self._create_histogram(df, x_axis, ax)
            elif viz_type == 'scatter':
                self._create_scatter_plot(df, x_axis, y_axis, ax)
            else:
                # Default: bar chart
                self._create_bar_chart(df, x_axis, y_axis, ax)
            
            # Save to BytesIO
            buffer = io.BytesIO()
            fig.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
            buffer.seek(0)
            plt.close(fig)
            
            return buffer
            
        except Exception as e:
            st.error(f"Error creating visualization: {e}")
            plt.close(fig)
            return None
    
    def _create_bar_chart(self, df: pd.DataFrame, x_col: str, y_col: str, ax):
        """Create a bar chart."""
        if not x_col or not y_col:
            # Use first two columns
            cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
            num_cols = df.select_dtypes(include=['number']).columns.tolist()
            
            if cols and num_cols:
                x_col = cols[0]
                y_col = num_cols[0]
            else:
                # Use first two columns
                x_col, y_col = df.columns[0], df.columns[1]
        
        if x_col in df.columns and y_col in df.columns:
            sns.barplot(data=df, x=x_col, y=y_col, ax=ax)
            ax.tick_params(axis='x', rotation=45)
            ax.set_xlabel(x_col)
            ax.set_ylabel(y_col)
    
    def _create_line_chart(self, df: pd.DataFrame, x_col: str, y_col: str, ax):
        """Create a line chart."""
        if not x_col or not y_col:
            # Use first two columns
            x_col, y_col = df.columns[0], df.columns[1]
        
        if x_col in df.columns and y_col in df.columns:
            # Convert x to numeric if possible for better line charts
            if df[x_col].dtype in ['object', 'category']:
                df = df.sort_values(x_col)
            
            sns.lineplot(data=df, x=x_col, y=y_col, ax=ax, marker='o')
            ax.tick_params(axis='x', rotation=45)
            ax.set_xlabel(x_col)
            ax.set_ylabel(y_col)
    
    def _create_pie_chart(self, df: pd.DataFrame, x_col: str, y_col: str, ax):
        """Create a pie chart."""
        if not x_col:
            x_col = df.columns[0]
        
        if x_col in df.columns:
            if y_col and y_col in df.columns:
                # Use y_col as values
                ax.pie(df[y_col], labels=df[x_col], autopct='%1.1f%%', startangle=90)
            else:
                # Use counts
                value_counts = df[x_col].value_counts()
                ax.pie(value_counts.values, labels=value_counts.index, autopct='%1.1f%%', startangle=90)
    
    def _create_histogram(self, df: pd.DataFrame, x_col: str, ax):
        """Create a histogram."""
        if not x_col:
            # Find first numeric column
            numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
            if numeric_cols:
                x_col = numeric_cols[0]
            else:
                x_col = df.columns[0]
        
        if x_col in df.columns:
            sns.histplot(data=df, x=x_col, ax=ax, kde=True)
            ax.set_xlabel(x_col)
            ax.set_ylabel('Frequency')
    
    def _create_scatter_plot(self, df: pd.DataFrame, x_col: str, y_col: str, ax):
        """Create a scatter plot."""
        if not x_col or not y_col:
            # Use first two numeric columns
            numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
            if len(numeric_cols) >= 2:
                x_col, y_col = numeric_cols[0], numeric_cols[1]
            else:
                x_col, y_col = df.columns[0], df.columns[1]
        
        if x_col in df.columns and y_col in df.columns:
            sns.scatterplot(data=df, x=x_col, y=y_col, ax=ax)
            ax.set_xlabel(x_col)
            ax.set_ylabel(y_col)

