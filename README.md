# Conversational AI - Data Generation & Query Application

A sophisticated conversational AI application for generating synthetic data from SQL DDL schemas and querying data using natural language.

## Features

### Phase 1: Synthetic Data Generation ✅
- **DDL Schema Parsing**: Automatic parsing of SQL DDL files to extract table structures, columns, data types, and constraints
- **Smart Data Generation**: Use Gemini 2.0 Flash to generate realistic synthetic data that respects:
  - Data types and constraints
  - Foreign key relationships
  - Nullability rules
  - Primary key constraints
- **Data Modification**: Modify generated data through natural language instructions
- **Data Export**: Export generated data as CSV files in a ZIP archive
- **Database Integration**: Save generated data directly to PostgreSQL

### Phase 2: Natural Language Querying ✅
- **Conversational Interface**: Chat with your data using natural language
- **SQL Generation**: Automatic conversion of natural language to SQL queries
- **Data Visualization**: Generate charts and plots using Seaborn
- **Security Guardrails**: Detect prompt injection and unsafe queries
- **Query History**: Maintain conversation context

## Technology Stack

- **LLM**: Gemini 2.0 Flash (Gemini 2.0 Flash Experimental)
- **SDK**: Google GenAI SDK
- **UI**: Streamlit
- **Database**: PostgreSQL 15
- **Containerization**: Docker & Docker Compose
- **Observability**: Langfuse (optional)
- **Data Processing**: Pandas
- **Visualization**: Seaborn & Matplotlib

## Prerequisites

- Docker and Docker Compose
- Google API Key (free tier available at [Google AI Studio](https://makersuite.google.com/app/apikey))
- Langfuse account (optional, for observability)

## Quick Start

### Option 1: Automated Setup (Recommended)

```bash
# Run the setup script
./setup.sh

# Edit .env and add your Google API key
nano .env  # or use any text editor

# Build and run
docker-compose up --build
```

### Option 2: Manual Setup

1. **Get your Google API Key** (free tier available)
   - Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
   - Sign in and click "Create API Key"
   - Copy your API key

2. **Create `.env` file**
   ```bash
   # Copy the template
   echo "GOOGLE_API_KEY=your-api-key-here" > .env
   ```

3. **Run the application**
   ```bash
   docker-compose up --build
   ```

4. **Access the application**
   - Open your browser: `http://localhost:8501`

For more detailed instructions, see [QUICKSTART.md](QUICKSTART.md)

## Usage

### Data Generation Tab

1. **Upload DDL Schema**: Upload a `.ddl`, `.sql`, or `.txt` file containing your SQL schema
2. **Add Instructions**: (Optional) Provide specific instructions for data generation
3. **Configure Parameters**:
   - **Rows per Table**: Number of rows to generate (default: 1000)
   - **Temperature**: Controls randomness (0.0-1.0, default: 0.7)
4. **Generate**: Click the "Generate Data" button
5. **Preview**: View generated data in the preview section
6. **Modify**: Apply natural language modifications to generated data
7. **Export**: Download as ZIP or save to database

### Talk to your data Tab

1. **Natural Language Queries**: Ask questions about your data in plain English
2. **SQL Generation**: System automatically converts questions to SQL
3. **Visualizations**: Get charts and plots for your data
4. **Query History**: See previous questions and answers
5. **Example Queries**: Use provided examples to get started

## Sample DDL Schemas

The application works with standard SQL DDL schemas. Example schemas:

- Library Management System
- Restaurants Database
- Company Employee Database

You can find sample DDL files in the `sample_schemas/` directory.

## Architecture

### Data Generation Flow

1. **Parse DDL**: Extract tables, columns, data types, and constraints
2. **Dependency Analysis**: Determine table generation order based on foreign keys
3. **Generate Data**: Use Gemini 2.0 Flash to create realistic data
4. **Validate**: Ensure data respects all constraints
5. **Export/Save**: Download as CSV or save to PostgreSQL

### Natural Language Querying Flow

1. **User Query**: Natural language question about data
2. **SQL Generation**: Convert to SQL using Gemini
3. **Security Check**: Detect injection attempts
4. **Execute Query**: Run SQL against PostgreSQL
5. **Visualize**: Generate charts if appropriate
6. **Display Results**: Show SQL, data, and visualizations

## Key Components

- **DDLParser**: Parses SQL DDL into structured schema objects
- **DataGenerator**: Uses Gemini to generate synthetic data
- **SQLGenerator**: Converts natural language to SQL
- **DataVisualizer**: Creates charts and plots
- **DatabaseManager**: Handles PostgreSQL operations
- **ChatInterface**: Manages conversational UI

## Configuration

### Required
- `GOOGLE_API_KEY`: Google API key for Gemini access

## Security Features

✅ Prompt injection detection
✅ SQL injection pattern recognition
✅ Query execution scope limiting
✅ Warning system for suspicious queries
✅ Conversation history sanitization

## Observability

✅ Langfuse integration for tracing
✅ Query performance tracking
✅ Error monitoring
✅ Usage statistics (when Langfuse configured)

## Troubleshooting

### Database Connection Issues

```bash
# Check if PostgreSQL is running
docker ps

# Check logs
docker-compose logs postgres
```

### API Credentials Issues

- Ensure `GOOGLE_API_KEY` is set in `.env` file
- Verify the API key is valid and has Gemini access
- Check that the key is not expired

### Missing Dependencies

```bash
# Rebuild Docker image
docker-compose build --no-cache

# Or install locally
pip install -r requirements.txt
```
