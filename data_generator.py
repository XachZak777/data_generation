import json
import re
import pandas as pd
import google.generativeai as genai
from typing import Dict, List, Optional, Any
from ddl_parser import DDLParser, Table, Column, ForeignKey, DataType
import config
import os

# Conditional Langfuse decorator
try:
    from langfuse.decorators import observe
    if config.LANGFUSE_PUBLIC_KEY:
        LANGFUSE_ENABLED = True
    else:
        LANGFUSE_ENABLED = False
        # Create a no-op decorator
        def observe(func=None, **kwargs):
            def decorator(f):
                return f
            if func is None:
                return decorator
            return decorator(func)
except ImportError:
    LANGFUSE_ENABLED = False
    def observe(func=None, **kwargs):
        def decorator(f):
            return f
        if func is None:
            return decorator
        return decorator(func)


class DataGenerator:
    """Generate synthetic data using Gemini 2.0 Flash based on DDL schema."""
    
    def __init__(self, project_id: str, credentials_path: Optional[str] = None):
        self.project_id = project_id
        self.generation_history = []
        
        # Initialize Gemini
        if credentials_path and os.path.exists(credentials_path):
            os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = credentials_path
        
        # Configure the client with Vertex AI or standard API
        try:
            # Try to use GOOGLE_API_KEY first (simpler)
            api_key = os.getenv("GOOGLE_API_KEY")
            if api_key:
                genai.configure(api_key=api_key)
                self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
            elif project_id:
                # Use Vertex AI if project_id is provided
                genai.configure(project=project_id)
                self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
            else:
                raise Exception("Either GOOGLE_API_KEY or PROJECT_ID must be configured")
        except Exception as e:
            print(f"Error initializing Gemini: {e}")
            # Try standard API as fallback
            try:
                genai.configure(api_key=os.getenv("GOOGLE_API_KEY", ""))
                self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
            except Exception as e2:
                raise Exception(f"Failed to initialize Gemini: {e2}")
    
    @observe()
    def generate_data(
        self,
        parser: DDLParser,
        instructions: str = "",
        rows_per_table: int = 1000,
        temperature: float = 0.7
    ) -> Dict[str, pd.DataFrame]:
        """
        Generate synthetic data for all tables in the DDL schema.
        
        Args:
            parser: DDLParser instance with parsed schema
            instructions: Additional instructions for data generation
            rows_per_table: Number of rows to generate per table
            temperature: Generation temperature
            
        Returns:
            Dictionary mapping table names to DataFrames
        """
        generated_data = {}
        
        # Get table dependency order
        table_order = self._get_table_order(parser)
        
        # Generate data in dependency order
        for table_name in table_order:
            table = parser.get_table(table_name)
            if not table:
                continue
            
            # Collect foreign key constraints
            fk_constraints = []
            for fk in table.foreign_keys:
                # If the referenced table data is already generated, use it
                if fk.referenced_table in generated_data:
                    ref_data = generated_data[fk.referenced_table]
                    if fk.referenced_column in ref_data.columns:
                        valid_values = ref_data[fk.referenced_column].unique().tolist()
                        fk_constraints.append({
                            'column': fk.column,
                            'valid_values': valid_values,
                            'values_count': len(valid_values)
                        })
            
            df = self._generate_table_data(
                table=table,
                rows=rows_per_table,
                fk_constraints=fk_constraints,
                instructions=instructions,
                temperature=temperature
            )
            
            generated_data[table_name] = df
        
        return generated_data
    
    @observe()
    def modify_table_data(
        self,
        table_name: str,
        current_data: pd.DataFrame,
        table_schema: Table,
        modification_prompt: str,
        temperature: float = 0.7
    ) -> pd.DataFrame:
        """
        Modify existing table data based on a natural language prompt.
        
        Args:
            table_name: Name of the table
            current_data: Current table data
            table_schema: Table schema
            modification_prompt: Natural language instruction for modification
            temperature: Generation temperature
            
        Returns:
            Modified DataFrame
        """
        # Create schema description
        schema_desc = self._create_schema_description(table_schema)
        
        prompt = f"""You are modifying data in the table '{table_name}'.

Current Table Schema:
{schema_desc}

Current Data (first 5 rows):
{current_data.head().to_string()}

User Modification Request:
{modification_prompt}

Please provide the MODIFIED data in JSON format as an array of objects, where each object represents a row.
The JSON should be valid and all data types should match the schema.
Return ONLY the JSON array, no additional text.
"""
        
        try:
            # Generate modification
            response = self.model.generate_content(
                prompt,
                generation_config={
                    'temperature': temperature,
                }
            )
            
            # Parse JSON response
            result_text = response.text.strip()
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.startswith('```'):
                result_text = result_text[3:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]
            result_text = result_text.strip()
            
            modified_data = json.loads(result_text)
            
            # Convert to DataFrame
            df = pd.DataFrame(modified_data)
            
            return df
            
        except Exception as e:
            print(f"Error modifying data: {e}")
            return current_data
    
    @staticmethod
    def _get_table_order(parser: DDLParser) -> List[str]:
        """Determine the order to generate tables based on foreign key dependencies."""
        tables = parser.get_all_tables()
        
        # Build dependency graph
        dependencies = {}
        for table_name, table in tables.items():
            deps = []
            for fk in table.foreign_keys:
                if fk.referenced_table in tables:  # Only include existing tables
                    deps.append(fk.referenced_table)
            dependencies[table_name] = deps
        
        # Topological sort with cycle detection
        visited = set()
        visiting = set()
        result = []
        
        def visit(node):
            if node in visiting:
                # Circular dependency detected - break the cycle
                if node not in result:
                    result.append(node)
                return
            if node in visited:
                return
            
            visiting.add(node)
            
            # Visit dependencies first
            for dep in dependencies.get(node, []):
                visit(dep)
            
            visiting.remove(node)
            visited.add(node)
            
            if node not in result:
                result.append(node)
        
        for table_name in tables.keys():
            visit(table_name)
        
        return result
    
    def _generate_table_data(
        self,
        table: Table,
        rows: int,
        fk_constraints: List[Dict],
        instructions: str,
        temperature: float
    ) -> pd.DataFrame:
        """Generate data for a single table."""
        
        schema_desc = self._create_schema_description(table)
        
        # Add foreign key constraints to the prompt
        fk_info = ""
        if fk_constraints:
            fk_info = "\nForeign Key Constraints:\n"
            for fk in fk_constraints:
                fk_info += f"- {fk['column']}: Must be one of the first {fk['values_count']} values from: {fk['valid_values'][:10]}...\n"
        
        prompt = f"""Generate realistic synthetic data for a SQL table.

Table Name: {table.name}

Table Schema:
{schema_desc}
{fk_info}

Additional Instructions:
{instructions if instructions else 'Generate realistic data appropriate for each column.'}

Number of rows to generate: {rows}

Please generate data that:
1. Respects the data types and constraints defined in the schema
2. Follows the foreign key constraints exactly (use exact values from referenced tables)
3. Is realistic and coherent (e.g., names look like names, dates are valid, etc.)
4. Handles nullable fields appropriately

Return the data as a JSON array, where each element is an object representing a row.
Each key should be the column name, and each value should match the data type.
Return ONLY the JSON array, no additional text or explanation.
"""
        
        try:
            response = self.model.generate_content(
                prompt,
                generation_config={
                    'temperature': temperature,
                }
            )
            
            # Parse JSON response
            result_text = response.text.strip()
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.startswith('```'):
                result_text = result_text[3:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]
            result_text = result_text.strip()
            
            data = json.loads(result_text)
            
            # Convert to DataFrame
            df = pd.DataFrame(data)
            
            # Ensure we have exactly the requested number of rows
            if len(df) < rows:
                # If we got fewer rows, we could regenerate or repeat
                pass
            elif len(df) > rows:
                df = df.head(rows)
            
            return df
            
        except Exception as e:
            print(f"Error generating data for table {table.name}: {e}")
            # Return empty DataFrame with correct columns
            columns = [col.name for col in table.columns]
            return pd.DataFrame(columns=columns)
    
    def _create_schema_description(self, table: Table) -> str:
        """Create a human-readable description of the table schema."""
        description = f"Columns:\n"
        for col in table.columns:
            type_str = col.data_type.value
            if col.size:
                type_str += f"({col.size})"
            
            constraints = []
            if not col.nullable:
                constraints.append("NOT NULL")
            if col.unique:
                constraints.append("UNIQUE")
            if col.primary_key:
                constraints.append("PRIMARY KEY")
            
            constraint_str = f" [{', '.join(constraints)}]" if constraints else ""
            description += f"  - {col.name}: {type_str}{constraint_str}\n"
        
        return description

