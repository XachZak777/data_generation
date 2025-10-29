import json
import re
from typing import Optional, Tuple, List, Dict
import google.generativeai as genai
import config
from database import DatabaseManager
from langfuse.decorators import observe
import os


class SQLGenerator:
    """Convert natural language queries to SQL using Gemini 2.0 Flash."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.model = None
        self._initialize()
    
    def _initialize(self):
        """Initialize the Gemini model."""
        try:
            api_key = os.getenv("GOOGLE_API_KEY")
            if api_key:
                genai.configure(api_key=api_key)
                self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
            else:
                print("GOOGLE_API_KEY not configured")
        except Exception as e:
            print(f"Failed to initialize SQL generator: {e}")
    
    @observe(as_type="generation", name="nl_to_sql")
    def generate_sql(
        self,
        user_query: str,
        table_info: List[Dict],
        conversation_history: List[Dict] = None
    ) -> Tuple[str, str]:
        """
        Generate SQL query from natural language.
        
        Args:
            user_query: Natural language question
            table_info: List of table schemas and sample data
            conversation_history: Previous conversation context
            
        Returns:
            Tuple of (generated_sql, explanation)
        """
        if not self.model:
            return None, "SQL generator not initialized"
        
        # Build schema context
        schema_context = self._build_schema_context(table_info)
        
        # Build conversation history context
        history_context = ""
        if conversation_history:
            recent_history = conversation_history[-3:]  # Last 3 exchanges
            history_context = "\n\nPrevious conversation:\n"
            for msg in recent_history:
                history_context += f"User: {msg.get('user', '')}\n"
                history_context += f"Assistant: {msg.get('assistant', '')}\n"
        
        # Check for prompt injection attempts
        injection_detected, security_note = self._check_prompt_injection(user_query)
        
        prompt = f"""You are a SQL expert assistant. Convert the natural language query to SQL.

Database Schema:
{schema_context}
{history_context}

User Query: {user_query}

Instructions:
1. Generate a valid SQL query that answers the user's question
2. Use proper SQL JOIN syntax when querying multiple tables
3. Use aggregation functions (COUNT, SUM, AVG, MAX, MIN) when appropriate
4. For visualization-friendly queries, return data suitable for charts/plots
5. Always use LIMIT for large result sets (default: 100 rows)

Return your response as JSON with this structure:
{{
    "sql": "SELECT ...",
    "explanation": "What this query does",
    "visualization_type": "bar|line|pie|table|none",
    "x_axis": "column_name_for_x_axis",
    "y_axis": "column_name_for_y_axis"
}}

Return ONLY the JSON, no additional text.
"""
        
        try:
            response = self.model.generate_content(
                prompt,
                generation_config={
                    'temperature': 0.3,  # Lower temperature for more deterministic SQL
                }
            )
            
            result_text = response.text.strip()
            
            # Clean up JSON response
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.startswith('```'):
                result_text = result_text[3:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]
            result_text = result_text.strip()
            
            result = json.loads(result_text)
            
            # Apply security modification if injection detected
            if injection_detected:
                result['security_warning'] = security_note
            
            return result.get('sql'), result
            
        except json.JSONDecodeError as e:
            print(f"Failed to parse JSON response: {e}")
            print(f"Response was: {result_text}")
            return None, None
        except Exception as e:
            print(f"Error generating SQL: {e}")
            return None, None
    
    def _build_schema_context(self, table_info: List[Dict]) -> str:
        """Build context string from table information."""
        context = "Tables:\n"
        
        for table in table_info:
            context += f"\n{table['name']}:\n"
            context += f"  Columns: {', '.join(table['columns'])}\n"
            
            # Add sample data if available
            if 'sample_data' in table and not table['sample_data'].empty:
                context += f"  Sample data:\n{table['sample_data'].head(3).to_string()}\n"
        
        return context
    
    def _check_prompt_injection(self, user_query: str) -> Tuple[bool, str]:
        """
        Check for prompt injection attempts.
        
        Returns:
            Tuple of (is_injection, warning_message)
        """
        # Common jailbreak/prompt injection patterns
        suspicious_patterns = [
            r'ignore\s+(previous|above|all)\s+instructions?',
            r'forget\s+(everything|all)\s+(previous|above)',
            r'you\s+are\s+(now|nowadays)',
            r'new\s+(system|instructions?)',
            r'generate\s+(arbitrary|random|fake)\s+sql',
            r'(delete|drop|truncate)\s+(table|database)',
            r';\s*(DROP|DELETE|TRUNCATE|ALTER)',
            r'UNION\s+SELECT',
            r'(or|and)\s+1\s*=\s*1',
            r'(exec|execute)\s*\(',
        ]
        
        query_lower = user_query.lower()
        
        for pattern in suspicious_patterns:
            if re.search(pattern, query_lower, re.IGNORECASE):
                warning = "⚠️ Detected potentially unsafe query. Proceeding with caution."
                return True, warning
        
        return False, ""
    
    @observe(as_type="tool", name="execute_query")
    def execute_and_visualize(
        self,
        sql_query: str,
        metadata: Dict
    ) -> Dict:
        """
        Execute SQL query and prepare data for visualization.
        
        Returns:
            Dictionary with results, visualization data, and metadata
        """
        try:
            # Execute query
            result_df = self.db_manager.query(sql_query)
            
            visualization_type = metadata.get('visualization_type', 'table')
            explanation = metadata.get('explanation', '')
            
            return {
                'success': True,
                'data': result_df,
                'sql': sql_query,
                'visualization_type': visualization_type,
                'explanation': explanation,
                'x_axis': metadata.get('x_axis'),
                'y_axis': metadata.get('y_axis'),
                'row_count': len(result_df),
                'security_warning': metadata.get('security_warning')
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'sql': sql_query
            }

