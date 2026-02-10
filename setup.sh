#!/bin/bash
# Setup Script for AyushNetra Development Environment (Linux/Mac)

echo "=== AyushNetra v2.0 Setup ==="
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1)
if [[ $python_version =~ Python\ 3\.(10|11|12) ]]; then
    echo "✓ Python version OK: $python_version"
else
    echo "✗ Python 3.10+ required. Found: $python_version"
    exit 1
fi

# Create virtual environment
echo ""
echo "Creating virtual environment..."
if [ -d "venv" ]; then
    echo "✓ Virtual environment already exists"
else
    python3 -m venv venv
    echo "✓ Virtual environment created"
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo ""
echo "Upgrading pip..."
python -m pip install --upgrade pip

# Install dependencies
echo ""
echo "Installing dependencies (this may take several minutes)..."
pip install -r requirements.txt

# Download Whisper model
echo ""
echo "Downloading Whisper ASR model..."
python -c "import whisper; whisper.load_model('small')"
echo "✓ Whisper model downloaded"

# Download SpaCy model
echo ""
echo "Downloading SpaCy model..."
python -m spacy download en_core_web_sm
echo "✓ SpaCy model downloaded"

# Create .env file
echo ""
echo "Creating .env file..."
if [ -f ".env" ]; then
    echo "✓ .env file already exists"
else
    cp .env.example .env
    echo "✓ .env file created from template"
    echo "  ⚠ Please edit .env with your actual credentials"
fi

# Create necessary directories
echo ""
echo "Creating project directories..."
mkdir -p data/raw data/processed data/knowledge_graph models logs mlruns
echo "✓ Directories created"

# Test imports
echo ""
echo "Testing module imports..."
python -c "
from modules.voiceehr import VoiceEHRPipeline
from modules.outbreaknet import AnomalyDetector
print('✓ All modules imported successfully')
"

# Summary
echo ""
echo "=== Setup Complete ==="
echo ""
echo "Next steps:"
echo "  1. Edit .env file with your credentials"
echo "  2. Run: docker-compose up -d  (to start services)"
echo "  3. Run: pytest tests/ -v  (to run tests)"
echo "  4. Read IMPLEMENTATION_GUIDE.md for detailed instructions"
echo ""
echo "To activate the virtual environment in the future:"
echo "  source venv/bin/activate"
echo ""
echo "Happy coding! 🚀"
