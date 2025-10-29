# Quick Start Guide

This guide will help you get the application running quickly.

## Prerequisites

- Docker and Docker Compose installed
- A Google API Key (free tier available at [Google AI Studio](https://makersuite.google.com/app/apikey))

## Setup Steps

### 1. Get Your Google API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy your API key

### 2. Configure the Application

Create a `.env` file in the project root:

```bash
touch .env
```

Add your API key:

```env
GOOGLE_API_KEY=your-api-key-here
```

### 3. Run the Application

```bash
docker-compose up --build
```

This will:
- Start PostgreSQL database
- Build and start the Streamlit application
- Make the app available at `http://localhost:8501`

### 4. Access the Application

Open your browser and go to `http://localhost:8501`

## Using the Application

### Generate Data

1. Go to the **Data Generation** tab
2. Upload one of the sample DDL files from `sample_schemas/`:
   - `library_mgmt.ddl`
   - `restaurants.ddl`
   - `company_employee.ddl`
3. Optionally add custom instructions
4. Set the number of rows per table (default: 1000)
5. Click **Generate Data**

Wait for the data generation to complete. You'll see:
- Preview of generated data
- Options to export as ZIP
- Options to save to database
- Ability to modify data using natural language

### Export Data

After generating data:
- Click **Export to ZIP** to download all tables as CSV files
- Or click **Save to Database** to store data in PostgreSQL

### Modify Data

1. Select a table from the dropdown
2. Enter your modification request in natural language (e.g., "Change all email domains to gmail.com")
3. Click **Submit**
4. View the modified data

## Troubleshooting

### "Gemini not configured" Error

- Make sure your `.env` file exists in the project root
- Verify `GOOGLE_API_KEY` is set correctly
- Restart the application: `docker-compose restart`

### "Database not connected" Error

- Check if PostgreSQL is running: `docker ps`
- View logs: `docker-compose logs postgres`

### Port Already in Use

If port 8501 is already in use:

1. Stop the existing service
2. Or change the port in `docker-compose.yml`:
   ```yaml
   ports:
     - "8502:8501"  # Change 8501 to 8502
   ```

## Sample DDL Files

The `sample_schemas/` directory contains three example schemas:

1. **library_mgmt.ddl** - Library management system with books, members, loans
2. **restaurants.ddl** - Restaurant system with menu items, orders, reservations
3. **company_employee.ddl** - Employee management with departments, projects, skills

You can use these for testing or create your own DDL files.

## Getting Help

- Check the main [README.md](README.md) for detailed documentation


