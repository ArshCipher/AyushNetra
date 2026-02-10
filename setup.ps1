# Setup Script for AyushNetra Development Environment
# Run this script to set up your development environment

Write-Host "=== AyushNetra v2.0 Setup ===" -ForegroundColor Cyan
Write-Host ""

# Check Python version
Write-Host "Checking Python version..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if ($pythonVersion -match "Python 3\.(10|11|12)") {
    Write-Host "✓ Python version OK: $pythonVersion" -ForegroundColor Green
} else {
    Write-Host "✗ Python 3.10+ required. Found: $pythonVersion" -ForegroundColor Red
    exit 1
}

# Create virtual environment
Write-Host ""
Write-Host "Creating virtual environment..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "✓ Virtual environment already exists" -ForegroundColor Green
} else {
    python -m venv venv
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
}

# Activate virtual environment
Write-Host ""
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& .\venv\Scripts\Activate.ps1

# Upgrade pip
Write-Host ""
Write-Host "Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip

# Install dependencies
Write-Host ""
Write-Host "Installing dependencies (this may take several minutes)..." -ForegroundColor Yellow
pip install -r requirements.txt

# Download Whisper model
Write-Host ""
Write-Host "Downloading Whisper ASR model..." -ForegroundColor Yellow
python -c "import whisper; whisper.load_model('small')"
Write-Host "✓ Whisper model downloaded" -ForegroundColor Green

# Download SpaCy model
Write-Host ""
Write-Host "Downloading SpaCy model..." -ForegroundColor Yellow
python -m spacy download en_core_web_sm
Write-Host "✓ SpaCy model downloaded" -ForegroundColor Green

# Create .env file
Write-Host ""
Write-Host "Creating .env file..." -ForegroundColor Yellow
if (Test-Path ".env") {
    Write-Host "✓ .env file already exists" -ForegroundColor Green
} else {
    Copy-Item ".env.example" ".env"
    Write-Host "✓ .env file created from template" -ForegroundColor Green
    Write-Host "  ⚠ Please edit .env with your actual credentials" -ForegroundColor Yellow
}

# Create necessary directories
Write-Host ""
Write-Host "Creating project directories..." -ForegroundColor Yellow
$dirs = @(
    "data/raw",
    "data/processed",
    "data/knowledge_graph",
    "models",
    "logs",
    "mlruns"
)

foreach ($dir in $dirs) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        Write-Host "✓ Created $dir" -ForegroundColor Green
    }
}

# Test imports
Write-Host ""
Write-Host "Testing module imports..." -ForegroundColor Yellow
$testScript = @"
import sys
try:
    from modules.voiceehr import VoiceEHRPipeline
    from modules.outbreaknet import AnomalyDetector
    print('✓ All modules imported successfully')
    sys.exit(0)
except Exception as e:
    print(f'✗ Import error: {e}')
    sys.exit(1)
"@

$testScript | python
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Module imports successful" -ForegroundColor Green
} else {
    Write-Host "✗ Module import failed" -ForegroundColor Red
}

# Summary
Write-Host ""
Write-Host "=== Setup Complete ===" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "  1. Edit .env file with your credentials"
Write-Host "  2. Run: docker-compose up -d  (to start services)"
Write-Host "  3. Run: pytest tests/ -v  (to run tests)"
Write-Host "  4. Read IMPLEMENTATION_GUIDE.md for detailed instructions"
Write-Host ""
Write-Host "To activate the virtual environment in the future:"
Write-Host "  .\venv\Scripts\Activate.ps1"
Write-Host ""
Write-Host "Happy coding! 🚀" -ForegroundColor Green
