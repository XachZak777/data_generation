"""
Chat interface components for Phase 2: Talk to your data
"""

import streamlit as st
import pandas as pd
from typing import List, Dict
from sql_generator import SQLGenerator
from visualizations import DataVisualizer
from database import DatabaseManager


class ChatInterface:
    """Manages the conversational interface for querying data."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.sql_generator = None
        self.visualizer = DataVisualizer()
        
        # Initialize SQL generator
        if 'sql_generator' not in st.session_state:
            st.session_state.sql_generator = SQLGenerator(db_manager)
        self.sql_generator = st.session_state.sql_generator
    
    def display_chat(self):
        """Display the chat interface."""
        
        # Chat history
        if 'chat_history' not in st.session_state:
            st.session_state.chat_history = []
        
        # Display chat history
        for i, msg in enumerate(st.session_state.chat_history):
            with st.chat_message(msg['role']):
                if msg['role'] == 'user':
                    st.write(msg['content'])
                
                elif msg['role'] == 'assistant':
                    # Display query info
                    if 'sql' in msg:
                        with st.expander("📝 View SQL Query"):
                            st.code(msg['sql'], language='sql')
                    
                    # Display explanation
                    if 'explanation' in msg:
                        st.info(msg['explanation'])
                    
                    # Display security warning if present
                    if 'security_warning' in msg and msg['security_warning']:
                        st.warning(msg['security_warning'])
                    
                    # Display visualization or table
                    if 'visualization' in msg and msg['visualization']:
                        st.image(msg['visualization'])
                    
                    if 'data' in msg and not msg['data'].empty:
                        st.write(f"**Results ({len(msg['data'])} rows):**")
                        st.dataframe(msg['data'], use_container_width=True)
                    
                    # Display error if any
                    if 'error' in msg:
                        st.error(f"Error: {msg['error']}")
    
    def handle_query(self, user_input: str) -> Dict:
        """
        Process a user query and return response data.
        
        Args:
            user_input: The user's natural language question
            
        Returns:
            Dictionary with response data
        """
        if not self.db_manager or not self.db_manager.engine:
            return {
                'error': 'Database not connected. Please ensure data has been saved to the database.'
            }
        
        try:
            # Get table information
            table_names = self.db_manager.get_table_names()
            if not table_names:
                return {
                    'error': 'No tables found in database. Please generate and save data first.'
                }
            
            # Build table information
            table_info = []
            for table_name in table_names:
                columns = self.db_manager.get_table_columns(table_name)
                
                # Get sample data
                sample_data = self.db_manager.query(f"SELECT * FROM {table_name} LIMIT 5")
                
                table_info.append({
                    'name': table_name,
                    'columns': columns,
                    'sample_data': sample_data
                })
            
            # Generate SQL query
            sql_query, metadata = self.sql_generator.generate_sql(
                user_input,
                table_info,
                st.session_state.chat_history
            )
            
            if not sql_query:
                return {
                    'error': 'Failed to generate SQL query.',
                    'explanation': metadata.get('explanation', 'Unknown error')
                }
            
            # Execute query and get results
            result = self.sql_generator.execute_and_visualize(sql_query, metadata)
            
            if not result['success']:
                return {
                    'error': result.get('error', 'Failed to execute query'),
                    'sql': sql_query
                }
            
            # Create visualization if appropriate
            visualization_buffer = None
            if result['visualization_type'] and result['visualization_type'] != 'table' and result['visualization_type'] != 'none':
                visualization_buffer = self.visualizer.create_visualization(
                    result['data'],
                    result['visualization_type'],
                    result.get('x_axis'),
                    result.get('y_axis'),
                    f"Query Results"
                )
            
            # Build response
            response = {
                'sql': sql_query,
                'data': result['data'],
                'explanation': metadata.get('explanation', ''),
                'row_count': len(result['data'])
            }
            
            if visualization_buffer:
                response['visualization'] = visualization_buffer
            
            if 'security_warning' in result and result['security_warning']:
                response['security_warning'] = result['security_warning']
            
            return response
            
        except Exception as e:
            return {
                'error': f'Error processing query: {str(e)}'
            }
    
    def add_to_history(self, role: str, content: str, **kwargs):
        """Add a message to chat history."""
        message = {
            'role': role,
            'content': content,
            **kwargs
        }
        st.session_state.chat_history.append(message)

