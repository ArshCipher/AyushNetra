"""
Automatic Speech Recognition using Whisper and Bhashini
"""

import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Optional, Union

import numpy as np
import torch
import whisper
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class ASRResult(BaseModel):
    """ASR output model"""
    text: str
    language: str
    confidence: float
    duration: float
    segments: Optional[list] = None


class BaseASR(ABC):
    """Abstract base class for ASR engines"""
    
    @abstractmethod
    def transcribe(self, audio_path: Union[str, Path, np.ndarray]) -> ASRResult:
        """Transcribe audio to text"""
        pass


class WhisperASR(BaseASR):
    """
    Whisper-based ASR for edge deployment
    Uses OpenAI Whisper (MIT License) with ONNX optimization
    """
    
    def __init__(
        self,
        model_size: str = "small",  # small, medium, large-v3
        device: str = "auto",
        compute_type: str = "float32",
        use_onnx: bool = False,
        model_cache_dir: Optional[str] = None,
    ):
        """
        Initialize Whisper ASR
        
        Args:
            model_size: Whisper model variant (small ~244MB, medium ~769MB)
            device: Device for inference (cpu, cuda, auto)
            compute_type: Precision (float32, float16, int8)
            use_onnx: Use ONNX runtime for edge deployment
            model_cache_dir: Directory to cache models
        """
        self.model_size = model_size
        self.device = self._get_device(device)
        self.use_onnx = use_onnx
        self.model_cache_dir = model_cache_dir
        
        logger.info(f"Loading Whisper model: {model_size} on {self.device}")
        
        if use_onnx:
            self.model = self._load_onnx_model()
        else:
            self.model = whisper.load_model(
                model_size,
                device=self.device,
                download_root=model_cache_dir,
            )
        
        logger.info("Whisper ASR initialized successfully")
    
    def _get_device(self, device: str) -> str:
        """Determine compute device"""
        if device == "auto":
            return "cuda" if torch.cuda.is_available() else "cpu"
        return device
    
    def _load_onnx_model(self):
        """Load ONNX-optimized Whisper model for edge"""
        # TODO: Implement ONNX loading
        # import onnxruntime as ort
        # session = ort.InferenceSession(f"{self.model_cache_dir}/whisper-{self.model_size}.onnx")
        # return session
        raise NotImplementedError("ONNX loading will be implemented in edge deployment phase")
    
    def transcribe(
        self,
        audio_path: Union[str, Path, np.ndarray],
        language: Optional[str] = None,
        task: str = "transcribe",
    ) -> ASRResult:
        """
        Transcribe audio file or numpy array
        
        Args:
            audio_path: Path to audio file or numpy array
            language: Language code (None for auto-detect)
            task: 'transcribe' or 'translate' (to English)
        
        Returns:
            ASRResult with transcription and metadata
        """
        try:
            # Preprocess audio
            if isinstance(audio_path, (str, Path)):
                audio = whisper.load_audio(str(audio_path))
            else:
                audio = audio_path
            
            audio = whisper.pad_or_trim(audio)
            
            # Make log-Mel spectrogram
            mel = whisper.log_mel_spectrogram(audio).to(self.device)
            
            # Detect language if not specified
            if language is None:
                _, probs = self.model.detect_language(mel)
                language = max(probs, key=probs.get)
                confidence = probs[language]
                logger.info(f"Detected language: {language} (confidence: {confidence:.2f})")
            else:
                confidence = 1.0
            
            # Decode audio
            options = whisper.DecodingOptions(
                language=language,
                task=task,
                fp16=(self.device == "cuda"),
            )
            result = whisper.decode(self.model, mel, options)
            
            # For detailed transcription with timestamps
            detailed_result = self.model.transcribe(
                audio,
                language=language,
                task=task,
                verbose=False,
            )
            
            return ASRResult(
                text=detailed_result["text"].strip(),
                language=language,
                confidence=confidence,
                duration=detailed_result.get("duration", 0.0),
                segments=detailed_result.get("segments"),
            )
        
        except Exception as e:
            logger.error(f"ASR transcription failed: {e}")
            raise
    
    def transcribe_streaming(self, audio_stream):
        """
        Real-time streaming transcription
        TODO: Implement for live voice input
        """
        raise NotImplementedError("Streaming transcription coming in future release")


class BhashiniASR(BaseASR):
    """
    Bhashini API integration for cloud-based ASR
    Fallback when edge ASR fails or for unsupported languages
    """
    
    def __init__(
        self,
        api_key: str,
        user_id: str,
        base_url: str = "https://dhruva-api.bhashini.gov.in",
    ):
        """
        Initialize Bhashini ASR client
        
        Args:
            api_key: Bhashini API key
            user_id: Bhashini user ID
            base_url: Bhashini API endpoint
        """
        self.api_key = api_key
        self.user_id = user_id
        self.base_url = base_url
        logger.info("Bhashini ASR client initialized")
    
    def transcribe(
        self,
        audio_path: Union[str, Path, np.ndarray],
        source_language: str = "hi",
    ) -> ASRResult:
        """
        Transcribe using Bhashini API
        
        Args:
            audio_path: Path to audio file
            source_language: Language code (hi, en, ta, te, etc.)
        
        Returns:
            ASRResult
        """
        import requests
        import base64
        
        try:
            # Read audio file
            if isinstance(audio_path, (str, Path)):
                with open(audio_path, "rb") as f:
                    audio_bytes = f.read()
            else:
                # Convert numpy array to bytes
                # TODO: Implement numpy to audio bytes conversion
                raise NotImplementedError("Numpy array input not yet supported for Bhashini")
            
            # Encode audio to base64
            audio_base64 = base64.b64encode(audio_bytes).decode("utf-8")
            
            # Prepare request
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            
            payload = {
                "pipelineTasks": [
                    {
                        "taskType": "asr",
                        "config": {
                            "language": {
                                "sourceLanguage": source_language
                            }
                        }
                    }
                ],
                "inputData": {
                    "audio": [
                        {
                            "audioContent": audio_base64
                        }
                    ]
                }
            }
            
            # Call Bhashini API
            response = requests.post(
                f"{self.base_url}/services/inference/pipeline",
                headers=headers,
                json=payload,
                timeout=30,
            )
            
            response.raise_for_status()
            result = response.json()
            
            # Parse response
            transcription = result["pipelineResponse"][0]["output"][0]["source"]
            
            return ASRResult(
                text=transcription,
                language=source_language,
                confidence=0.9,  # Bhashini doesn't provide confidence
                duration=0.0,  # Not provided by API
            )
        
        except Exception as e:
            logger.error(f"Bhashini ASR failed: {e}")
            raise


class HybridASR:
    """
    Hybrid ASR that tries Whisper first, falls back to Bhashini
    """
    
    def __init__(
        self,
        whisper_model: WhisperASR,
        bhashini_model: Optional[BhashiniASR] = None,
        prefer_local: bool = True,
    ):
        self.whisper = whisper_model
        self.bhashini = bhashini_model
        self.prefer_local = prefer_local
    
    def transcribe(
        self,
        audio_path: Union[str, Path, np.ndarray],
        language: Optional[str] = None,
    ) -> ASRResult:
        """Try Whisper first, fallback to Bhashini"""
        
        if self.prefer_local:
            try:
                return self.whisper.transcribe(audio_path, language=language)
            except Exception as e:
                logger.warning(f"Whisper ASR failed, trying Bhashini: {e}")
                if self.bhashini:
                    return self.bhashini.transcribe(audio_path, source_language=language or "hi")
                else:
                    raise
        else:
            if self.bhashini:
                try:
                    return self.bhashini.transcribe(audio_path, source_language=language or "hi")
                except Exception as e:
                    logger.warning(f"Bhashini ASR failed, trying Whisper: {e}")
                    return self.whisper.transcribe(audio_path, language=language)
            else:
                return self.whisper.transcribe(audio_path, language=language)


if __name__ == "__main__":
    # Example usage
    import sys
    
    logging.basicConfig(level=logging.INFO)
    
    if len(sys.argv) < 2:
        print("Usage: python asr.py <audio_file>")
        sys.exit(1)
    
    audio_file = sys.argv[1]
    
    # Initialize Whisper ASR
    asr = WhisperASR(model_size="small", device="cpu")
    
    # Transcribe
    result = asr.transcribe(audio_file)
    
    print(f"\nTranscription:")
    print(f"Text: {result.text}")
    print(f"Language: {result.language}")
    print(f"Confidence: {result.confidence:.2f}")
    print(f"Duration: {result.duration:.2f}s")
