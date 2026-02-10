"""
Generate Sample AYUSH Clinical Sentences for NER Annotation

This creates realistic clinical sentences you can annotate immediately.
"""

import random
import argparse
from pathlib import Path


# Real AYUSH entities for generation
PRAKRITI_TYPES = [
    "Vata", "Pitta", "Kapha",
    "Vata-Pitta", "Pitta-Kapha", "Vata-Kapha",
    "Tridoshaja"
]

DISEASES = [
    "Ashmari", "Amavata", "Prameha", "Vatavyadhi", "Pandu",
    "Kamala", "Arsha", "Grahani", "Agnimandya", "Madhumeha",
    "Sandhivata", "Gridhrasi", "Mutrakrichra", "Shotha", "Kustha",
    "Udara", "Pravahika", "Atisara", "Jwara", "Kasa"
]

HERBS = [
    "Ashwagandha", "Guduchi", "Guggulu", "Varuna", "Shilajit",
    "Triphala", "Trikatu", "Dashamoola", "Punarnava", "Gokshura",
    "Shatavari", "Brahmi", "Shankhapushpi", "Haritaki", "Amalaki",
    "Arjuna", "Tulsi", "Neem", "Turmeric", "Ginger"
]

FORMULATIONS = [
    "Varunadi Kwatha", "Maharasnadi Kwatha", "Dashamoolarishta",
    "Chandraprabha Vati", "Yogaraja Guggulu", "Punarnavadi Mandura",
    "Arogyavardhini Vati", "Triphala Churna", "Avipattikar Churna",
    "Hingwashtak Churna"
]

PROCEDURES = [
    "Abhyanga", "Swedana", "Virechana", "Vamana", "Basti",
    "Nasya", "Shirodhara", "Udvartana", "Lepa", "Agnikarma"
]

DIET_ITEMS = [
    "Kulatha soup", "Barley water", "Moong dal", "Buttermilk",
    "Warm water", "Ginger tea", "Coconut water", "Pomegranate juice"
]

DOSAGES = [
    "500mg", "1g", "2g", "3g", "5g",
    "20ml", "40ml", "60ml",
    "1 tablet", "2 tablets", "2 capsules"
]

FREQUENCIES = [
    "once daily", "twice daily", "thrice daily",
    "before meals", "after meals", "at bedtime",
    "morning and evening", "empty stomach"
]

ANUPANA = [
    "honey", "warm water", "milk", "ghee", "coconut water"
]


SENTENCE_TEMPLATES = [
    # Disease + Treatment
    "Patient diagnosed with {disease}, prescribed {herb} {dosage} {frequency}.",
    "Clinical presentation of {disease}. Treatment includes {formulation} {dosage} {frequency}.",
    "{disease} patient advised {herb} with {anupana} as Anupana.",
    
    # Prakriti + Disease
    "{prakriti} Prakriti individual with {disease} diagnosis.",
    "Patient with {prakriti} constitution presenting {disease} symptoms.",
    
    # Complex treatment
    "For {disease}, recommended {formulation} {dosage} {frequency} along with {procedure}.",
    "{disease} managed with {herb} {dosage}, {procedure}, and {diet} in diet.",
    
    # Diet recommendations
    "Patient advised Pathya-Ahara including {diet} and avoiding spicy foods.",
    "Dietary modifications: include {diet} and {diet}, avoid heavy foods.",
    
    # Panchakarma
    "Panchakarma therapy: {procedure} for 7 days followed by {herb} administration.",
    "{procedure} indicated for {disease}. Post-therapy {formulation} prescribed.",
    
    # Multiple herbs
    "Combination therapy: {herb} {dosage} with {herb} {dosage} {frequency}.",
    "Formulation contains {herb}, {herb}, and {herb} in equal proportions.",
    
    # Dosha specific
    "Vata aggravation noted. {herb} with warm {anupana} recommended.",
    "Kapha-dominant {disease}. Ruksha treatment with {herb} advised.",
    "Pitta pacifying therapy: {herb} {dosage} with cooling {diet}.",
    
    # Monitoring
    "Continue {formulation} for 30 days. Monitor symptoms weekly.",
    "{disease} treatment duration: 60 days with {herb} {dosage} {frequency}.",
]


def generate_sentence():
    """Generate one random clinical sentence"""
    template = random.choice(SENTENCE_TEMPLATES)
    
    sentence = template.format(
        prakriti=random.choice(PRAKRITI_TYPES),
        disease=random.choice(DISEASES),
        herb=random.choice(HERBS),
        formulation=random.choice(FORMULATIONS),
        procedure=random.choice(PROCEDURES),
        diet=random.choice(DIET_ITEMS),
        dosage=random.choice(DOSAGES),
        frequency=random.choice(FREQUENCIES),
        anupana=random.choice(ANUPANA)
    )
    
    return sentence


def generate_batch(count: int) -> list:
    """Generate batch of unique sentences"""
    sentences = set()
    
    while len(sentences) < count:
        sentence = generate_sentence()
        sentences.add(sentence)
    
    return sorted(list(sentences))


def main():
    parser = argparse.ArgumentParser(description="Generate AYUSH sample sentences")
    parser.add_argument('--count', type=int, default=100, help='Number of sentences to generate')
    parser.add_argument('--output', type=str, default='data/sample_sentences.txt', help='Output file path')
    
    args = parser.parse_args()
    
    # Generate sentences
    print(f"Generating {args.count} AYUSH clinical sentences...")
    sentences = generate_batch(args.count)
    
    # Create output directory
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Write to file
    with open(output_path, 'w', encoding='utf-8') as f:
        for sentence in sentences:
            f.write(sentence + '\n')
    
    print(f"✅ Generated {len(sentences)} sentences")
    print(f"✅ Saved to: {output_path}")
    print(f"\nSample sentences:")
    for i, sentence in enumerate(sentences[:5], 1):
        print(f"{i}. {sentence}")
    
    print(f"\n🎯 Next step: Import {output_path} into Doccano for annotation")


if __name__ == "__main__":
    main()
