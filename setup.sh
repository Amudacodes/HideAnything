#!/bin/bash

echo "🚀 Setting up Video Logo Remover..."
echo ""

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.7 or higher."
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d ' ' -f 2 | cut -d '.' -f 1,2)
echo "✓ Found Python $PYTHON_VERSION"

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is not installed. Installing..."
    sudo apt-get update
    sudo apt-get install -y python3-pip
fi

echo "✓ pip3 is available"
echo ""

# Install dependencies
echo "📦 Installing dependencies..."
pip3 install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "✓ Dependencies installed successfully"
else
    echo "❌ Failed to install dependencies"
    exit 1
fi

# Create examples directory if it doesn't exist
if [ ! -d "examples" ]; then
    mkdir examples
    echo "✓ Created examples directory"
fi

# Make script executable
chmod +x remove_logo_regions.py

echo ""
echo "✅ Setup complete!"
echo ""
echo "Quick test:"
echo "  python3 remove_logo_regions.py --help"
echo ""
echo "Example usage:"
echo "  python3 remove_logo_regions.py -v input.mp4 -r \"x=85%,y=90%,w=12%,h=6%\" -o output.mp4"
echo ""