"""
Train AYUSH NER Model (Week 2)

Trains SpaCy NER model on annotated data.
Target: F1 > 0.85
"""

import spacy
from spacy.training import Example
from spacy.util import minibatch, compounding
import random
from pathlib import Path
import json
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import argparse


def load_jsonl_data(file_path: str):
    """Load annotations from Doccano JSONL export"""
    data = []
    
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            item = json.loads(line)
            
            text = item['text']
            entities = []
            
            for label_data in item.get('label', []):
                start = label_data[0]
                end = label_data[1]
                label = label_data[2]
                
                entities.append((start, end, label))
            
            data.append((text, {'entities': entities}))
    
    return data


def create_blank_model():
    """Create blank SpaCy model with NER pipeline"""
    nlp = spacy.blank("en")
    
    if "ner" not in nlp.pipe_names:
        ner = nlp.add_pipe("ner")
    else:
        ner = nlp.get_pipe("ner")
    
    # Add labels
    labels = [
        "ROGA", "DRAVYA", "PRAKRITI", "DOSHA",
        "KRIYA", "AHARA", "VIHARA", "MATRA", "ANUPANA"
    ]
    
    for label in labels:
        ner.add_label(label)
    
    return nlp


def train_model(
    train_data,
    val_data,
    n_iter: int = 30,
    batch_size: int = 8,
    dropout: float = 0.5
):
    """Train NER model"""
    
    print("Creating blank model...")
    nlp = create_blank_model()
    
    # Get NER component
    ner = nlp.get_pipe("ner")
    
    # Initialize optimizer
    optimizer = nlp.begin_training()
    
    print(f"\nTraining for {n_iter} iterations...")
    print(f"Training samples: {len(train_data)}")
    print(f"Validation samples: {len(val_data)}")
    print("=" * 50)
    
    best_f1 = 0
    
    for iteration in range(n_iter):
        random.shuffle(train_data)
        losses = {}
        
        # Batch training
        batches = minibatch(train_data, size=compounding(4.0, 32.0, 1.001))
        
        for batch in batches:
            examples = []
            for text, annotations in batch:
                doc = nlp.make_doc(text)
                example = Example.from_dict(doc, annotations)
                examples.append(example)
            
            nlp.update(examples, drop=dropout, losses=losses, sgd=optimizer)
        
        # Evaluate every 5 iterations
        if (iteration + 1) % 5 == 0:
            val_scores = evaluate_model(nlp, val_data)
            
            print(f"Iteration {iteration + 1:3d} | "
                  f"Loss: {losses['ner']:.4f} | "
                  f"P: {val_scores['precision']:.3f} | "
                  f"R: {val_scores['recall']:.3f} | "
                  f"F1: {val_scores['f1']:.3f}")
            
            # Save best model
            if val_scores['f1'] > best_f1:
                best_f1 = val_scores['f1']
                nlp.to_disk("models/ner_best")
                print(f"  ✅ Saved new best model (F1: {best_f1:.3f})")
    
    print("=" * 50)
    print(f"Training complete! Best F1: {best_f1:.3f}")
    
    return nlp


def evaluate_model(nlp, test_data):
    """Evaluate model on test data"""
    true_entities = []
    pred_entities = []
    
    for text, annotations in test_data:
        doc = nlp(text)
        
        # Get predicted entities
        pred_ents = [(ent.start_char, ent.end_char, ent.label_) for ent in doc.ents]
        
        # Get true entities
        true_ents = annotations['entities']
        
        # Convert to token-level labels for comparison
        for ent in true_ents:
            true_entities.append(ent[2])  # Label
        
        for ent in pred_ents:
            pred_entities.append(ent[2])  # Label
    
    # Compute metrics
    from sklearn.metrics import precision_recall_fscore_support
    
    if len(true_entities) == 0 or len(pred_entities) == 0:
        return {'precision': 0, 'recall': 0, 'f1': 0}
    
    # Pad to same length
    max_len = max(len(true_entities), len(pred_entities))
    true_entities += ['O'] * (max_len - len(true_entities))
    pred_entities += ['O'] * (max_len - len(pred_entities))
    
    precision, recall, f1, _ = precision_recall_fscore_support(
        true_entities,
        pred_entities,
        average='weighted',
        zero_division=0
    )
    
    return {
        'precision': precision,
        'recall': recall,
        'f1': f1
    }


def main():
    parser = argparse.ArgumentParser(description="Train AYUSH NER model")
    parser.add_argument('--data', type=str, required=True, help='Path to JSONL annotations')
    parser.add_argument('--epochs', type=int, default=30, help='Training epochs')
    parser.add_argument('--batch-size', type=int, default=8, help='Batch size')
    parser.add_argument('--output', type=str, default='models/ayush_ner', help='Output directory')
    
    args = parser.parse_args()
    
    print("=" * 50)
    print("AYUSH NER Model Training")
    print("=" * 50)
    
    # Load data
    print(f"\nLoading data from {args.data}...")
    all_data = load_jsonl_data(args.data)
    
    print(f"✅ Loaded {len(all_data)} annotated sentences")
    
    # Split data
    train_data, test_data = train_test_split(all_data, test_size=0.2, random_state=42)
    train_data, val_data = train_test_split(train_data, test_size=0.1, random_state=42)
    
    print(f"   Train: {len(train_data)} sentences")
    print(f"   Val:   {len(val_data)} sentences")
    print(f"   Test:  {len(test_data)} sentences")
    
    # Train model
    nlp = train_model(
        train_data,
        val_data,
        n_iter=args.epochs,
        batch_size=args.batch_size
    )
    
    # Final evaluation on test set
    print("\n" + "=" * 50)
    print("Final Test Set Evaluation")
    print("=" * 50)
    
    test_scores = evaluate_model(nlp, test_data)
    
    print(f"Precision: {test_scores['precision']:.3f}")
    print(f"Recall:    {test_scores['recall']:.3f}")
    print(f"F1 Score:  {test_scores['f1']:.3f}")
    
    # Save final model
    output_path = Path(args.output)
    output_path.mkdir(parents=True, exist_ok=True)
    nlp.to_disk(output_path)
    
    print(f"\n✅ Model saved to: {output_path}")
    
    # Test on sample
    print("\n" + "=" * 50)
    print("Sample Predictions")
    print("=" * 50)
    
    test_sentences = [
        "Patient with Vata-Pitta Prakriti diagnosed with Ashmari, prescribed Varunadi Kwatha 40ml twice daily.",
        "Amavata patient advised Abhyanga with warm oil and Kulatha soup in diet.",
        "For Prameha, recommended Chandraprabha Vati 2 tablets twice daily with honey."
    ]
    
    for sent in test_sentences:
        doc = nlp(sent)
        print(f"\nText: {sent}")
        print("Entities:")
        for ent in doc.ents:
            print(f"  - {ent.text:20s} → {ent.label_}")
    
    # Achievement check
    print("\n" + "=" * 50)
    if test_scores['f1'] >= 0.85:
        print("🎉 TARGET ACHIEVED! F1 ≥ 0.85")
        print("✅ Ready for production deployment")
    else:
        print(f"⚠️  Target not met. F1 = {test_scores['f1']:.3f} < 0.85")
        print("📝 Recommendations:")
        print("   1. Collect 500 more annotated sentences")
        print("   2. Balance entity type distribution")
        print("   3. Train for more epochs (50-100)")
        print("   4. Try transformer model (spacy-transformers)")
    print("=" * 50)


if __name__ == "__main__":
    main()
