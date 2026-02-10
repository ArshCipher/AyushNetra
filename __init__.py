"""
AyushNetra v2.0
AI-Enabled Integrated Early Warning, Treatment & Lifestyle Recommendation System for AHMIS

IndiaAI Innovation Challenge 2026 | Problem Statement 3 — Ministry of AYUSH
"""

__version__ = "2.0.0"
__author__ = "AyushNetra Team"
__license__ = "MIT"

import logging
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/ayushnetra.log") if sys.stdout.isatty() else logging.NullHandler(),
    ],
)

logger = logging.getLogger(__name__)

# Import main components
try:
    from modules.voiceehr import VoiceEHRPipeline
    from modules.outbreaknet import AnomalyDetector, OutbreakPipeline
    
    logger.info("AyushNetra modules loaded successfully")
except ImportError as e:
    logger.error(f"Failed to import AyushNetra modules: {e}")
    logger.info("Run 'pip install -r requirements.txt' to install dependencies")

__all__ = [
    "VoiceEHRPipeline",
    "AnomalyDetector",
    "OutbreakPipeline",
]


def get_version():
    """Get AyushNetra version"""
    return __version__


def system_info():
    """Print system information"""
    import platform
    import torch
    
    info = {
        "AyushNetra Version": __version__,
        "Python Version": platform.python_version(),
        "OS": f"{platform.system()} {platform.release()}",
        "PyTorch Version": torch.__version__,
        "CUDA Available": torch.cuda.is_available(),
    }
    
    if torch.cuda.is_available():
        info["CUDA Version"] = torch.version.cuda
        info["GPU"] = torch.cuda.get_device_name(0)
    
    return info


if __name__ == "__main__":
    print("=" * 60)
    print("AyushNetra v2.0")
    print("AI-Enabled AYUSH Healthcare Platform")
    print("=" * 60)
    print()
    
    info = system_info()
    for key, value in info.items():
        print(f"{key:.<30} {value}")
    
    print()
    print("Quick Start:")
    print("  from modules.voiceehr import VoiceEHRPipeline")
    print("  pipeline = VoiceEHRPipeline()")
    print("  result = pipeline.process_text('Patient has Ashmari', 'PAT001')")
    print()
    print("Documentation: README.md, QUICKSTART.md")
    print("API Docs: http://localhost:8000/docs (when server running)")
    print("=" * 60)
