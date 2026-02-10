"""
Prepare NER Training Data from Raw Sentences

Converts clinical sentences to annotated JSONL format for training.
Uses pattern matching and GPT-4 style annotation.
"""

import json
import re
from pathlib import Path
import argparse


# Entity patterns for auto-annotation
ENTITY_PATTERNS = {
    'PRAKRITI': r'\b(Vata|Pitta|Kapha|Vata-Pitta|Pitta-Kapha|Vata-Kapha|Tridoshaja)\b',
    'ROGA': r'\b(Ashmari|Amavata|Prameha|Pandu|Kamala|Arsha|Grahani|Jwara|Kasa|Shwasa|Shotha|Kustha|Sandhivata)\b',
    'DRAVYA': r'\b(Ashwagandha|Guduchi|Varuna|Guggulu|Punarnava|Triphala|Brahmi|Shatavari|Gokshura|Haritaki|Kwatha|Vati|Churna|Taila|Ghrita)\b',
    'DOSHA': r'\b(Vata|Pitta|Kapha) (aggravation|pacification|imbalance)\b',
    'KRIYA': r'\b(Abhyanga|Swedana|Virechana|Vamana|Basti|Nasya|Shirodhara)\b',
    'AHARA': r'\b(Kulatha soup|Barley water|Moong dal|Buttermilk|Pathya-Ahara|Ruksha-Ahara)\b',
    'MATRA': r'\b(\d+\s?(mg|g|ml|tablets?|capsules?))\b',
    'ANUPANA': r'\b(honey|warm water|milk|ghee) as Anupana\b',
}


def annotate_sentence(text: str):
    """Auto-annotate a sentence using pattern matching"""
    entities = []
    
    for entity_type, pattern in ENTITY_PATTERNS.items():
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            start = match.start()
            end = match.end()
            label = entity_type
            
            # Avoid overlapping entities
            overlaps = any(
                (start >= e[0] and start < e[1]) or 
                (end > e[0] and end <= e[1])
                for e in entities
            )
            
            if not overlaps:
                entities.append([start, end, label])
    
    return entities


def convert_to_jsonl(input_file: Path, output_file: Path):
    """Convert sentences file to JSONL format"""
    
    print(f"Reading sentences from: {input_file}")
    
    with open(input_file, 'r', encoding='utf-8') as f:
        sentences = [line.strip() for line in f if line.strip()]
    
    print(f"Processing {len(sentences)} sentences...")
    
    annotated_data = []
    
    for i, sentence in enumerate(sentences, 1):
        entities = annotate_sentence(sentence)
        
        annotated_data.append({
            "id": i,
            "text": sentence,
            "label": entities
        })
        
        if i % 10 == 0:
            print(f"  Processed {i}/{len(sentences)} sentences...")
    
    # Save to JSONL
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        for item in annotated_data:
            f.write(json.dumps(item) + '\n')
    
    print(f"\n✅ Saved {len(annotated_data)} annotated sentences to: {output_file}")
    
    # Print stats
    total_entities = sum(len(item['label']) for item in annotated_data)
    entity_counts = {}
    for item in annotated_data:
        for entity in item['label']:
            entity_type = entity[2]
            entity_counts[entity_type] = entity_counts.get(entity_type, 0) + 1
    
    print(f"\n📊 Annotation Statistics:")
    print(f"  Total entities: {total_entities}")
    for entity_type, count in sorted(entity_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  {entity_type:15s}: {count:4d}")


def main():
    parser = argparse.ArgumentParser(description="Prepare NER training data")
    parser.add_argument('--input', type=str, required=True, help='Input sentences file')
    parser.add_argument('--output', type=str, required=True, help='Output JSONL file')
    
    args = parser.parse_args()
    
    input_path = Path(args.input)
    output_path = Path(args.output)
    
    if not input_path.exists():
        print(f"❌ Input file not found: {input_path}")
        return
    
    convert_to_jsonl(input_path, output_path)


if __name__ == "__main__":
    main()
