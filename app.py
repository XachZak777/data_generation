import streamlit as st
import pandas as pd
from typing import Dict, Optional
import os
import sys

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ddl_parser import DDLParser
from data_generator import DataGenerator
from database import DatabaseManager
from utils import ensure_directories, save_uploaded_file, export_data_to_zip, get_data_preview
from chat_interface import ChatInterface
import config

# Configure Streamlit page
st.set_page_config(
    page_title="Conversational AI - Data Generation & Query",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'ddl_parser' not in st.session_state:
    st.session_state.ddl_parser = None
if 'generated_data' not in st.session_state:
    st.session_state.generated_data = None
if 'generation_session_id' not in st.session_state:
    st.session_state.generation_session_id = None
if 'db_manager' not in st.session_state:
    st.session_state.db_manager = None
if 'data_generator' not in st.session_state:
    st.session_state.data_generator = None

# Initialize directories
ensure_directories()

# Initialize database manager
if st.session_state.db_manager is None:
    try:
        st.session_state.db_manager = DatabaseManager()
    except Exception as e:
        st.error(f"Failed to connect to database: {e}")
        st.session_state.db_manager = None

# Initialize data generator
if st.session_state.data_generator is None:
    try:
        # Try to use PROJECT_ID if available, otherwise use empty string
        project_id = config.PROJECT_ID if hasattr(config, 'PROJECT_ID') and config.PROJECT_ID else ""
        credentials_path = config.GOOGLE_APPLICATION_CREDENTIALS if hasattr(config, 'GOOGLE_APPLICATION_CREDENTIALS') else None
        
        st.session_state.data_generator = DataGenerator(
            project_id=project_id,
            credentials_path=credentials_path
        )
    except Exception as e:
        st.error(f"Failed to initialize data generator: {e}")
        st.session_state.data_generator = None

# Sidebar navigation
st.sidebar.title("🤖 Conversational AI")
page = st.sidebar.selectbox(
    "Select Page",
    ["Data Generation", "Talk to your data"],
    key="page_selector"
)

# Main content area
if page == "Data Generation":
    st.title("📊 Data Generation")
    
    # Configuration section
    with st.form("data_generation_form"):
        st.subheader("Configuration")
        
        # File upload
        uploaded_file = st.file_uploader(
            "Upload DDL Schema File",
            type=['ddl', 'sql', 'txt'],
            help="Upload a SQL DDL file defining your database schema"
        )
        
        # Instructions
        instructions = st.text_area(
            "Data Generation Instructions",
            value="",
            height=100,
            help="Provide additional instructions for data generation (e.g., specific formats, patterns, etc.)"
        )
        
        # Generation parameters
        col1, col2 = st.columns(2)
        with col1:
            rows_per_table = st.number_input(
                "Rows per Table",
                min_value=10,
                max_value=10000,
                value=1000,
                step=100
            )
        
        with col2:
            temperature = st.slider(
                "Temperature",
                min_value=0.0,
                max_value=1.0,
                value=0.7,
                step=0.1,
                help="Controls randomness in generation"
            )
        
        submitted = st.form_submit_button("Generate Data", use_container_width=True)
    
    # Process form submission
    if submitted:
        if not uploaded_file:
            st.error("Please upload a DDL schema file")
        elif not config.PROJECT_ID and not os.getenv("GOOGLE_API_KEY"):
            st.error("API credentials not configured. Please set GOOGLE_API_KEY or configure PROJECT_ID in your environment variables.")
        elif st.session_state.data_generator is None:
            st.error("Data generator is not initialized. Check your Gemini API configuration.")
        else:
            with st.spinner("Parsing DDL schema..."):
                try:
                    # Save uploaded file
                    file_path = save_uploaded_file(uploaded_file, config.UPLOAD_DIR)
                    
                    # Read DDL content
                    with open(file_path, 'r') as f:
                        ddl_content = f.read()
                    
                    # Parse DDL
                    st.session_state.ddl_parser = DDLParser(ddl_content)
                    
                    st.success(f"Parsed {len(st.session_state.ddl_parser.get_table_names())} tables")
                    
                except Exception as e:
                    st.error(f"Error parsing DDL: {e}")
                    st.stop()
            
            with st.spinner(f"Generating data for {len(st.session_state.ddl_parser.get_table_names())} tables..."):
                try:
                    # Generate data
                    st.session_state.generated_data = st.session_state.data_generator.generate_data(
                        parser=st.session_state.ddl_parser,
                        instructions=instructions,
                        rows_per_table=rows_per_table,
                        temperature=temperature
                    )
                    
                    st.success(f"Successfully generated data for {len(st.session_state.generated_data)} tables")
                    
                except Exception as e:
                    st.error(f"Error generating data: {e}")
                    st.exception(e)
    
    # Display generated data
    if st.session_state.generated_data:
        st.subheader("Generated Data Preview")
        
        # Export options
        col1, col2 = st.columns(2)
        with col1:
            if st.button("💾 Export to ZIP", use_container_width=True):
                try:
                    zip_path = export_data_to_zip(st.session_state.generated_data)
                    with open(zip_path, 'rb') as f:
                        st.download_button(
                            label="📥 Download ZIP",
                            data=f.read(),
                            file_name=os.path.basename(zip_path),
                            mime='application/zip',
                            use_container_width=True
                        )
                except Exception as e:
                    st.error(f"Error exporting data: {e}")
        
        with col2:
            if st.button("💾 Save to Database", use_container_width=True):
                if st.session_state.db_manager and st.session_state.ddl_parser:
                    try:
                        with st.spinner("Saving to database..."):
                            # Show converted DDL for debugging
                            converted_ddl = st.session_state.db_manager._convert_mysql_to_postgresql(st.session_state.ddl_parser.ddl_content)
                            with st.expander("🔍 View Converted PostgreSQL DDL", expanded=False):
                                st.code(converted_ddl, language="sql")
                            
                            # Drop existing tables first to avoid conflicts
                            st.session_state.db_manager.drop_all_tables()
                            
                            # Create tables
                            if st.session_state.db_manager.create_tables_from_ddl(st.session_state.ddl_parser):
                                st.info("Tables created successfully")
                                
                                # Insert data
                                success_count = 0
                                failed_tables = []
                                
                                for table_name, df in st.session_state.generated_data.items():
                                    try:
                                        if st.session_state.db_manager.insert_data(table_name, df):
                                            success_count += 1
                                            st.info(f"✓ Inserted {len(df)} rows into {table_name}")
                                        else:
                                            failed_tables.append(table_name)
                                    except Exception as table_error:
                                        st.warning(f"Failed to insert {table_name}: {table_error}")
                                        failed_tables.append(table_name)
                                
                                if success_count > 0:
                                    st.success(f"Successfully saved {success_count} tables to database")
                                
                                if failed_tables:
                                    st.warning(f"Failed to save: {', '.join(failed_tables)}")
                            else:
                                st.error("Failed to create tables in database")
                                
                    except Exception as e:
                        st.error(f"Error saving to database: {e}")
                        st.exception(e)
                else:
                    st.error("Database manager or DDL parser not available")
        
        # Table selection and preview
        table_names = list(st.session_state.generated_data.keys())
        selected_table = st.selectbox("Select Table to Preview", table_names)
        
        if selected_table:
            df = st.session_state.generated_data[selected_table]
            
            st.write(f"**Table: {selected_table}** ({len(df)} rows)")
            st.dataframe(df, use_container_width=True, height=400)
            
            # Data modification section
            st.subheader("Modify Data")
            col1, col2 = st.columns([3, 1])
            
            with col1:
                modification_prompt = st.text_area(
                    "Modification Instructions",
                    value="",
                    height=100,
                    help="Describe how you want to modify the data (e.g., 'Change all email domains to gmail.com')",
                    key=f"mod_prompt_{selected_table}"
                )
            
            with col2:
                if st.button("Submit", use_container_width=True, key=f"mod_submit_{selected_table}"):
                    if modification_prompt:
                        with st.spinner("Modifying data..."):
                            try:
                                table_schema = st.session_state.ddl_parser.get_table(selected_table)
                                modified_df = st.session_state.data_generator.modify_table_data(
                                    table_name=selected_table,
                                    current_data=df,
                                    table_schema=table_schema,
                                    modification_prompt=modification_prompt,
                                    temperature=temperature
                                )
                                
                                # Update the data
                                st.session_state.generated_data[selected_table] = modified_df
                                
                                st.success("Data modified successfully!")
                                st.rerun()
                                
                            except Exception as e:
                                st.error(f"Error modifying data: {e}")
                                st.exception(e)
                    else:
                        st.warning("Please provide modification instructions")

elif page == "Talk to your data":
    st.title("💬 Talk to your data")
    
    # Initialize chat interface if not already done
    if 'chat_interface' not in st.session_state:
        if st.session_state.db_manager:
            st.session_state.chat_interface = ChatInterface(st.session_state.db_manager)
        else:
            st.error("❌ Database manager not initialized")
            st.stop()
    
    chat_interface = st.session_state.chat_interface
    
    # Database status sidebar
    with st.sidebar:
        st.subheader("📊 Database Info")
        if st.session_state.db_manager and st.session_state.db_manager.engine:
            st.success("✅ Connected")
            try:
                tables = st.session_state.db_manager.get_table_names()
                if tables:
                    st.write(f"**{len(tables)} tables available**")
                    for table in tables:
                        st.write(f"- {table}")
                else:
                    st.warning("No tables in database")
            except:
                pass
        else:
            st.error("❌ Not connected")
    
    # Chat interface
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Display chat history
        chat_interface.display_chat()
    
    with col2:
        st.subheader("💡 Example Queries")
        example_queries = [
            "Show me all books",
            "How many members do we have?",
            "List the top 5 restaurants by rating",
            "What are the most popular menu items?",
            "Show customers who placed orders this month",
            "Display the loan status distribution"
        ]
        
        for example in example_queries:
            if st.button(f"💬 {example}", key=f"example_{example[:20]}"):
                st.session_state.pending_query = example
    
    # Handle pending query
    if 'pending_query' in st.session_state and st.session_state.pending_query:
        user_input = st.session_state.pending_query
        del st.session_state.pending_query
        
        # Add user message to history
        chat_interface.add_to_history('user', user_input)
        
        # Get response
        response = chat_interface.handle_query(user_input)
        
        # Add assistant response to history
        chat_interface.add_to_history('assistant', 
                                     response.get('explanation', ''), 
                                     **response)
        st.rerun()
    
    # Chat input
    user_input = st.chat_input("Ask a question about your data...")
    
    if user_input:
        # Add user message to history
        chat_interface.add_to_history('user', user_input)
        
        # Show loading spinner
        with st.spinner("Processing your query..."):
            # Get response
            response = chat_interface.handle_query(user_input)
            
            # Add assistant response to history
            chat_interface.add_to_history('assistant', 
                                         response.get('explanation', ''), 
                                         **response)
        
        st.rerun()

# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("### Configuration")
if config.GOOGLE_API_KEY or config.PROJECT_ID:
    st.sidebar.success("✓ Gemini configured")
else:
    st.sidebar.warning("⚠ Gemini not configured")

if config.LANGFUSE_PUBLIC_KEY:
    st.sidebar.success("✓ Langfuse configured")
else:
    st.sidebar.warning("⚠ Langfuse not configured")

if st.session_state.db_manager:
    st.sidebar.success("✓ Database connected")
else:
    st.sidebar.error("✗ Database not connected")

