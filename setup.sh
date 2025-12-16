#!/bin/bash
# Setup script for Telegram ASK71 Bot

set -e

echo "🤖 Telegram ASK71 Bot Setup"
echo "============================"
echo ""

# Check Python version
echo "📋 Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "   Found Python $python_version"

# Check if uv is installed
echo ""
echo "🔍 Checking for uv package manager..."
if ! command -v uv &> /dev/null; then
    echo "   uv not found. Installing uv..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
else
    echo "   ✓ uv is already installed"
fi

# Create virtual environment
echo ""
echo "📦 Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "   Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo ""
echo "📥 Installing dependencies using uv..."
uv pip install -e .

# Create .env if it doesn't exist
if [ ! -f .env ]; then
    echo ""
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "   ⚠️  Please edit .env with your actual credentials!"
else
    echo ""
    echo "   ℹ️  .env file already exists, skipping..."
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env with your credentials (especially DATABASE_URL)"
echo "2. Run database migrations: alembic upgrade head"
echo "3. Activate virtual environment: source venv/bin/activate"
echo "4. Run the bot: python main.py"
echo ""
echo "📚 Database migrations:"
echo "   - Create new migration: alembic revision -m \"description\""
echo "   - Apply migrations: alembic upgrade head"
echo "   - Rollback: alembic downgrade -1"
echo ""

