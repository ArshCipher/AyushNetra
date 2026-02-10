"""
AYUSH-specific Named Entity Recognition
Fine-tuned SpaCy model for extracting AYUSH clinical entities
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import spacy
from spacy.tokens import Doc, Span
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class AyushEntity(BaseModel):
    """AYUSH clinical entity"""
    text: str
    label: str  # ROGA, DRAVYA, PRAKRITI, DOSHA, KRIYA, AHARA, VIHARA, MATRA, ANUPANA
    start: int
    end: int
    confidence: float = 1.0


class NERResult(BaseModel):
    """NER extraction result"""
    text: str
    entities: List[AyushEntity]
    language: str


class AyushNER:
    """
    AYUSH-specific Named Entity Recognition
    
    Entities extracted:
    - ROGA: Disease names (Amlapitta, Prameha, Ashmari, Sthaulya)
    - DRAVYA: Herbs/minerals (Guduchi, Triphala, Ashwagandha, Shilajit)
    - PRAKRITI: Constitution (Vata, Pitta, Kapha, Vata-Pitta, etc.)
    - DOSHA: Imbalance state (Vata-Vriddhi, Pitta-Kshaya)
    - KRIYA: Procedures (Vamana, Virechana, Basti, Nasya)
    - AHARA: Dietary items (Pathya/Apathya)
    - VIHARA: Lifestyle (Dinacharya, Ritucharya, Yoga asanas)
    - MATRA: Dosage (1 Pala, 2 Karsha)
    - ANUPANA: Vehicle/adjuvant (Madhu, Ghrita, Ushna Jala)
    """
    
    ENTITY_LABELS = [
        "ROGA",      # Disease
        "DRAVYA",    # Medicine/Herb
        "PRAKRITI",  # Constitution
        "DOSHA",     # Imbalance
        "KRIYA",     # Procedure
        "AHARA",     # Diet
        "VIHARA",    # Lifestyle
        "MATRA",     # Dosage
        "ANUPANA",   # Adjuvant
    ]
    
    def __init__(
        self,
        model_path: Optional[str] = None,
        use_gpu: bool = False,
    ):
        """
        Initialize AYUSH NER model
        
        Args:
            model_path: Path to fine-tuned SpaCy model
            use_gpu: Use GPU for inference
        """
        self.model_path = model_path
        self.use_gpu = use_gpu
        
        if use_gpu and spacy.prefer_gpu():
            logger.info("Using GPU for NER")
        
        # Load model
        if model_path and Path(model_path).exists():
            logger.info(f"Loading fine-tuned AYUSH NER model from {model_path}")
            self.nlp = spacy.load(model_path)
        else:
            logger.warning("Fine-tuned model not found. Using base model + rule-based patterns")
            self.nlp = self._create_base_model()
        
        logger.info(f"AYUSH NER initialized with labels: {self.ENTITY_LABELS}")
    
    def _create_base_model(self):
        """
        Create base NER model with rule-based patterns
        This is a placeholder until fine-tuned model is ready
        """
        # Load blank model
        nlp = spacy.blank("multi")  # Multilingual
        
        # Add entity ruler with AYUSH patterns
        ruler = nlp.add_pipe("entity_ruler", config={"overwrite_ents": True})
        
        # Sample patterns (to be expanded with full AYUSH terminology)
        patterns = [
            # Diseases (ROGA)
            {"label": "ROGA", "pattern": [{"LOWER": "amlapitta"}]},
            {"label": "ROGA", "pattern": [{"LOWER": "prameha"}]},
            {"label": "ROGA", "pattern": [{"LOWER": "ashmari"}]},
            {"label": "ROGA", "pattern": [{"LOWER": "sthaulya"}]},
            {"label": "ROGA", "pattern": [{"LOWER": "madhumeha"}]},
            
            # Herbs (DRAVYA)
            {"label": "DRAVYA", "pattern": [{"LOWER": "guduchi"}]},
            {"label": "DRAVYA", "pattern": [{"LOWER": "triphala"}]},
            {"label": "DRAVYA", "pattern": [{"LOWER": "ashwagandha"}]},
            {"label": "DRAVYA", "pattern": [{"LOWER": "shilajit"}]},
            {"label": "DRAVYA", "pattern": [{"LOWER": "varuna"}]},
            
            # Prakriti (Constitution)
            {"label": "PRAKRITI", "pattern": [{"LOWER": "vata"}]},
            {"label": "PRAKRITI", "pattern": [{"LOWER": "pitta"}]},
            {"label": "PRAKRITI", "pattern": [{"LOWER": "kapha"}]},
            {"label": "PRAKRITI", "pattern": [{"LOWER": "vata"}, {"LOWER": "-"}, {"LOWER": "pitta"}]},
            
            # Procedures (KRIYA)
            {"label": "KRIYA", "pattern": [{"LOWER": "vamana"}]},
            {"label": "KRIYA", "pattern": [{"LOWER": "virechana"}]},
            {"label": "KRIYA", "pattern": [{"LOWER": "basti"}]},
            {"label": "KRIYA", "pattern": [{"LOWER": "nasya"}]},
        ]
        
        ruler.add_patterns(patterns)
        
        return nlp
    
    def extract_entities(
        self,
        text: str,
        language: str = "hi",
    ) -> NERResult:
        """
        Extract AYUSH entities from text
        
        Args:
            text: Input clinical text
            language: Language code
        
        Returns:
            NERResult with extracted entities
        """
        try:
            # Process text
            doc = self.nlp(text)
            
            # Extract entities
            entities = []
            for ent in doc.ents:
                if ent.label_ in self.ENTITY_LABELS:
                    entities.append(
                        AyushEntity(
                            text=ent.text,
                            label=ent.label_,
                            start=ent.start_char,
                            end=ent.end_char,
                            confidence=1.0,  # TODO: Add confidence from model
                        )
                    )
            
            return NERResult(
                text=text,
                entities=entities,
                language=language,
            )
        
        except Exception as e:
            logger.error(f"NER extraction failed: {e}")
            raise
    
    def extract_structured_data(
        self,
        text: str,
        language: str = "hi",
    ) -> Dict[str, List[str]]:
        """
        Extract entities grouped by type
        
        Returns:
            Dictionary mapping entity type to list of entity texts
        """
        result = self.extract_entities(text, language)
        
        structured = {label: [] for label in self.ENTITY_LABELS}
        
        for entity in result.entities:
            if entity.label in structured:
                structured[entity.label].append(entity.text)
        
        return structured
    
    def annotate_for_training(
        self,
        text: str,
        entities: List[Tuple[int, int, str]],
    ) -> Doc:
        """
        Create annotated document for training
        
        Args:
            text: Input text
            entities: List of (start, end, label) tuples
        
        Returns:
            SpaCy Doc with entity annotations
        """
        doc = self.nlp.make_doc(text)
        ents = []
        
        for start, end, label in entities:
            span = doc.char_span(start, end, label=label)
            if span is not None:
                ents.append(span)
        
        doc.ents = ents
        return doc


class AyushNERTrainer:
    """
    Trainer for fine-tuning AYUSH NER model
    """
    
    def __init__(
        self,
        base_model: str = "en_core_web_sm",
        output_dir: str = "./models/ayush_ner",
    ):
        """
        Initialize NER trainer
        
        Args:
            base_model: Base SpaCy model to fine-tune
            output_dir: Directory to save fine-tuned model
        """
        self.base_model = base_model
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def prepare_training_data(
        self,
        annotated_texts: List[Tuple[str, Dict]],
    ):
        """
        Prepare training data in SpaCy format
        
        Args:
            annotated_texts: List of (text, {"entities": [(start, end, label)]})
        
        Example:
            [
                ("Patient has Amlapitta", {"entities": [(12, 21, "ROGA")]}),
                ("Prescribed Guduchi", {"entities": [(11, 18, "DRAVYA")]}),
            ]
        """
        import spacy.training
        
        db = spacy.training.offsets_to_biluo_tags(doc, entities)
        # TODO: Implement full training data preparation
        pass
    
    def train(
        self,
        train_data: List,
        n_iter: int = 30,
        batch_size: int = 8,
    ):
        """
        Fine-tune NER model
        
        Args:
            train_data: Training examples
            n_iter: Number of training iterations
            batch_size: Batch size
        """
        # TODO: Implement full training pipeline
        # This will be completed in Stage 1 Month 1-2
        logger.info("Training AYUSH NER model...")
        logger.warning("Training implementation pending. Using rule-based model for now.")
        pass
    
    def evaluate(self, test_data: List) -> Dict[str, float]:
        """
        Evaluate NER model
        
        Returns:
            Dictionary with precision, recall, F1 per entity type
        """
        # TODO: Implement evaluation
        pass
    
    def save_model(self, path: str):
        """Save fine-tuned model"""
        # TODO: Implement model saving
        pass


if __name__ == "__main__":
    # Example usage
    logging.basicConfig(level=logging.INFO)
    
    # Initialize NER
    ner = AyushNER()
    
    # Example clinical text in Hindi (transliterated)
    text = """
    Rogi 45 varsh, purush, vata-pitta prakriti.
    Mukhy shikayat: kamar dard 3 mahine se, mutra mein jalan, ashmari ka sandeh.
    Prescribed: Varunadi Kwatha, Chandraprabha Vati.
    """
    
    # Extract entities
    result = ner.extract_entities(text, language="hi")
    
    print("\nExtracted AYUSH Entities:")
    for entity in result.entities:
        print(f"  {entity.label:12} | {entity.text:20} | [{entity.start}:{entity.end}]")
    
    # Structured output
    structured = ner.extract_structured_data(text, language="hi")
    print("\nStructured Data:")
    for label, values in structured.items():
        if values:
            print(f"  {label}: {values}")
