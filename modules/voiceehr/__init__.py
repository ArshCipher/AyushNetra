"""
AyushNetra Module 1: VoiceEHR
Voice-based multilingual EHR creation with ASR, NER, and FHIR mapping
"""

__version__ = "2.0.0"
__author__ = "AyushNetra Team"

from .asr import WhisperASR, BhashiniASR
from .ner import AyushNER
from .fhir import FHIRMapper
from .pipeline import VoiceEHRPipeline

__all__ = [
    "WhisperASR",
    "BhashiniASR",
    "AyushNER",
    "FHIRMapper",
    "VoiceEHRPipeline",
]
