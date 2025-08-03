#!/bin/bash

# Video Compression App Launcher
# This script starts the Flask web application

echo "🎬 Starting Video Compression App..."
echo "=================================="

# Check if Python is available
if ! command -v python &> /dev/null; then
    echo "❌ Python is not installed or not in PATH"
    echo "Please install Python 3.7+ and try again"
    exit 1
fi

# Check Python version
python_version=$(python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "🐍 Python version: $python_version"

# Create directories if they don't exist
mkdir -p uploads
mkdir -p outputs

echo "📁 Created necessary directories"

# Check if required packages are available
echo "🔍 Checking required packages..."

required_packages=("flask" "cv2" "numpy" "PIL")
missing_packages=()

for package in "${required_packages[@]}"; do
    if ! python -c "import $package" 2>/dev/null; then
        missing_packages+=("$package")
    fi
done

if [ ${#missing_packages[@]} -ne 0 ]; then
    echo "❌ Missing required packages: ${missing_packages[*]}"
    echo "Please install them and try again"
    exit 1
fi

echo "✅ All required packages are available"
echo ""
echo "🚀 Starting the web server..."
echo "📡 The app will be available at: http://localhost:5000"
echo "🛑 Press Ctrl+C to stop the server"
echo ""

# Start the Flask app
python app.py
