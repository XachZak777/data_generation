import os
import re
import pandas as pd
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.exc import OperationalError
from typing import Dict, List, Optional
import config
from ddl_parser import DDLParser


class DatabaseManager:
    """Manage PostgreSQL database operations."""
    
    def __init__(self):
        self.engine = None
        self.connect()
    
    def connect(self):
        """Connect to the PostgreSQL database."""
        try:
            self.engine = create_engine(config.DATABASE_URL)
            # Test connection
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("Successfully connected to PostgreSQL database")
        except OperationalError as e:
            print(f"Error connecting to database: {e}")
            self.engine = None
    
    def create_tables_from_ddl(self, parser: DDLParser) -> bool:
        """
        Create tables in the database from the DDL parser.
        
        Args:
            parser: DDLParser instance
            
        Returns:
            True if successful, False otherwise
        """
        if not self.engine:
            return False
        
        try:
            with self.engine.connect() as conn:
                # Convert MySQL DDL to PostgreSQL DDL
                postgres_ddl = self._convert_mysql_to_postgresql(parser.ddl_content)
                
                # Split into individual statements and execute each one
                statements = postgres_ddl.split(';')
                for stmt in statements:
                    stmt = stmt.strip()
                    if stmt and stmt.upper().startswith('CREATE TABLE'):
                        try:
                            conn.execute(text(stmt))
                        except Exception as stmt_error:
                            print(f"Error executing statement: {stmt_error}")
                            print(f"Statement was: {stmt}")
                            # Continue with other statements
                
                conn.commit()
            return True
        except Exception as e:
            print(f"Error creating tables: {e}")
            return False
    
    def _convert_mysql_to_postgresql(self, mysql_ddl: str) -> str:
        """Convert MySQL DDL to PostgreSQL-compatible DDL."""
        postgres_ddl = mysql_ddl
        
        # Replace MySQL-specific syntax with PostgreSQL equivalents
        replacements = [
            # AUTO_INCREMENT -> SERIAL (handle various patterns)
            (r'INT\s+PRIMARY\s+KEY\s+AUTO_INCREMENT', 'SERIAL PRIMARY KEY'),
            (r'INTEGER\s+PRIMARY\s+KEY\s+AUTO_INCREMENT', 'SERIAL PRIMARY KEY'),
            (r'(\w+_id)\s+INT\s+AUTO_INCREMENT', r'\1 SERIAL'),
            (r'(\w+_id)\s+INTEGER\s+AUTO_INCREMENT', r'\1 SERIAL'),
            
            # ENUM -> VARCHAR
            (r"ENUM\s*\([^)]+\)", 'VARCHAR(50)'),
            
            # DATETIME -> TIMESTAMP
            (r'DATETIME', 'TIMESTAMP'),
            
            # Remove MySQL-specific clauses
            (r'ENGINE\s*=\s*\w+', ''),
            (r'DEFAULT\s+CHARSET\s*=\s*\w+', ''),
            (r'COLLATE\s*=\s*\w+', ''),
            (r'\bAUTO_INCREMENT\b', ''),  # Remove standalone AUTO_INCREMENT
        ]
        
        for pattern, replacement in replacements:
            postgres_ddl = re.sub(pattern, replacement, postgres_ddl, flags=re.IGNORECASE | re.MULTILINE)
        
        # Remove trailing commas before closing parentheses
        postgres_ddl = re.sub(r',\s*\)', ')', postgres_ddl)
        
        # Process line by line to handle comments properly
        lines = postgres_ddl.split('\n')
        clean_lines = []
        
        for line in lines:
            stripped = line.strip()
            if stripped:
                # Remove comments but keep content before them
                if '--' in stripped:
                    comment_pos = stripped.find('--')
                    before_comment = stripped[:comment_pos].strip()
                    if before_comment:
                        clean_lines.append(before_comment)
                else:
                    clean_lines.append(stripped)
        
        # Join and clean up spaces
        postgres_ddl = ' '.join(clean_lines)
        postgres_ddl = re.sub(r'\s+', ' ', postgres_ddl)
        
        # Split by semicolons and extract CREATE TABLE statements
        statements = postgres_ddl.split(';')
        create_statements = []
        
        for stmt in statements:
            stmt = stmt.strip()
            if stmt and stmt.upper().startswith('CREATE TABLE'):
                create_statements.append(stmt + ';')
        
        return '\n'.join(create_statements)
    
    def insert_data(self, table_name: str, df: pd.DataFrame) -> bool:
        """
        Insert data into a table.
        
        Args:
            table_name: Name of the table
            df: DataFrame with data to insert
            
        Returns:
            True if successful, False otherwise
        """
        if not self.engine:
            return False
        
        try:
            # Use pandas to_sql to insert data
            df.to_sql(
                name=table_name,
                con=self.engine,
                if_exists='append',
                index=False,
                method='multi'
            )
            return True
        except Exception as e:
            print(f"Error inserting data into {table_name}: {e}")
            return False
    
    def query(self, sql: str) -> pd.DataFrame:
        """
        Execute a SQL query and return results as DataFrame.
        
        Args:
            sql: SQL query string
            
        Returns:
            DataFrame with query results
        """
        if not self.engine:
            return pd.DataFrame()
        
        try:
            with self.engine.connect() as conn:
                df = pd.read_sql(text(sql), conn)
            return df
        except Exception as e:
            print(f"Error executing query: {e}")
            return pd.DataFrame()
    
    def get_table_names(self) -> List[str]:
        """Get list of all table names in the database."""
        if not self.engine:
            return []
        
        try:
            inspector = inspect(self.engine)
            return inspector.get_table_names()
        except Exception as e:
            print(f"Error getting table names: {e}")
            return []
    
    def get_table_columns(self, table_name: str) -> List[str]:
        """Get list of column names for a table."""
        if not self.engine:
            return []
        
        try:
            inspector = inspect(self.engine)
            columns = inspector.get_columns(table_name)
            return [col['name'] for col in columns]
        except Exception as e:
            print(f"Error getting columns for {table_name}: {e}")
            return []
    
    def drop_table(self, table_name: str) -> bool:
        """Drop a table from the database."""
        if not self.engine:
            return False
        
        try:
            with self.engine.connect() as conn:
                conn.execute(text(f"DROP TABLE IF EXISTS {table_name}"))
                conn.commit()
            return True
        except Exception as e:
            print(f"Error dropping table {table_name}: {e}")
            return False
    
    def drop_all_tables(self) -> bool:
        """Drop all tables from the database."""
        if not self.engine:
            return False
        
        try:
            with self.engine.connect() as conn:
                tables = self.get_table_names()
                for table in tables:
                    conn.execute(text(f"DROP TABLE IF EXISTS {table} CASCADE"))
                conn.commit()
            return True
        except Exception as e:
            print(f"Error dropping all tables: {e}")
            return False
    
    def clear_table(self, table_name: str) -> bool:
        """Clear all data from a table."""
        if not self.engine:
            return False
        
        try:
            with self.engine.connect() as conn:
                conn.execute(text(f"TRUNCATE TABLE {table_name} CASCADE"))
                conn.commit()
            return True
        except Exception as e:
            print(f"Error clearing table {table_name}: {e}")
            return False

