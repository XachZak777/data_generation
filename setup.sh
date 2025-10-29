#!/bin/bash

echo "🚀 Setting up Conversational AI Application"
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cat > .env << EOF
# Google API Key (get one at https://makersuite.google.com/app/apikey)
GOOGLE_API_KEY=your-api-key-here

# PostgreSQL (default values)
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=genai
POSTGRES_PASSWORD=genai123
POSTGRES_DB=genai_db

# Optional: Langfuse for observability
# LANGFUSE_PUBLIC_KEY=your-public-key
# LANGFUSE_SECRET_KEY=your-secret-key
# LANGFUSE_HOST=https://cloud.langfuse.com
EOF
    echo "✅ .env file created!"
    echo ""
    echo "⚠️  IMPORTANT: Please edit .env and add your Google API key"
    echo "   Get a free API key at: https://makersuite.google.com/app/apikey"
    echo ""
else
    echo "✅ .env file already exists"
fi

# Create required directories
echo "📁 Creating required directories..."
mkdir -p uploads
mkdir -p generated_data
echo "✅ Directories created"

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env and add your GOOGLE_API_KEY"
echo "2. Run: docker-compose up --build"
echo "3. Open: http://localhost:8501"

