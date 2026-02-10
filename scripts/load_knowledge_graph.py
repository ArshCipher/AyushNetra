"""
Load Knowledge Graph Data into Neo4j

Reads structured JSON and populates Neo4j with diseases, herbs, and relationships.
"""

from neo4j import GraphDatabase
import json
from pathlib import Path
import argparse
from tqdm import tqdm


class KnowledgeGraphLoader:
    """Loads AYUSH knowledge graph into Neo4j"""
    
    def __init__(self, uri: str, username: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(username, password))
    
    def close(self):
        self.driver.close()
    
    def clear_database(self):
        """Clear all nodes and relationships"""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            print("✅ Cleared existing data")
    
    def create_indexes(self):
        """Create indexes for fast queries"""
        with self.driver.session() as session:
            # Disease indexes
            session.run("CREATE INDEX disease_id IF NOT EXISTS FOR (d:Disease) ON (d.id)")
            session.run("CREATE INDEX disease_name IF NOT EXISTS FOR (d:Disease) ON (d.name)")
            
            # Herb indexes
            session.run("CREATE INDEX herb_id IF NOT EXISTS FOR (h:Herb) ON (h.id)")
            session.run("CREATE INDEX herb_name IF NOT EXISTS FOR (h:Herb) ON (h.name)")
            session.run("CREATE INDEX herb_botanical IF NOT EXISTS FOR (h:Herb) ON (h.botanical_name)")
            
            print("✅ Created indexes")
    
    def load_diseases(self, diseases: list):
        """Load disease nodes"""
        with self.driver.session() as session:
            for disease in tqdm(diseases, desc="Loading diseases"):
                session.run("""
                    CREATE (d:Disease {
                        id: $id,
                        name: $name,
                        sanskrit_name: $sanskrit_name,
                        dosha_involvement: $dosha_involvement,
                        symptoms: $symptoms,
                        severity: $severity,
                        icd_code: $icd_code,
                        source: $source
                    })
                """, disease)
        
        print(f"✅ Loaded {len(diseases)} diseases")
    
    def load_herbs(self, herbs: list):
        """Load herb nodes"""
        with self.driver.session() as session:
            for herb in tqdm(herbs, desc="Loading herbs"):
                # Convert dosha_effect dict to properties
                dosha_vata = herb['dosha_effect'].get('vata', 'neutral')
                dosha_pitta = herb['dosha_effect'].get('pitta', 'neutral')
                dosha_kapha = herb['dosha_effect'].get('kapha', 'neutral')
                
                session.run("""
                    CREATE (h:Herb {
                        id: $id,
                        name: $name,
                        sanskrit_name: $sanskrit_name,
                        botanical_name: $botanical_name,
                        rasa: $rasa,
                        guna: $guna,
                        virya: $virya,
                        vipaka: $vipaka,
                        dosha_vata: $dosha_vata,
                        dosha_pitta: $dosha_pitta,
                        dosha_kapha: $dosha_kapha,
                        parts_used: $parts_used,
                        safety_rating: $safety_rating,
                        contraindications: $contraindications
                    })
                """, {
                    **herb,
                    'dosha_vata': dosha_vata,
                    'dosha_pitta': dosha_pitta,
                    'dosha_kapha': dosha_kapha
                })
        
        print(f"✅ Loaded {len(herbs)} herbs")
    
    def load_treatments(self, treatments: list):
        """Load treatment relationships"""
        with self.driver.session() as session:
            for treatment in tqdm(treatments, desc="Loading treatments"):
                session.run("""
                    MATCH (d:Disease {id: $disease_id})
                    MATCH (h:Herb {id: $herb_id})
                    CREATE (h)-[:TREATS {
                        efficacy_score: $efficacy_score,
                        evidence_level: $evidence_level,
                        source: $source,
                        dosage_min_mg: $dosage_min_mg,
                        dosage_max_mg: $dosage_max_mg,
                        dosage_default_mg: $dosage_default_mg
                    }]->(d)
                """, {
                    'disease_id': treatment['disease_id'],
                    'herb_id': treatment['herb_id'],
                    'efficacy_score': treatment['efficacy_score'],
                    'evidence_level': treatment['evidence_level'],
                    'source': treatment['source'],
                    'dosage_min_mg': treatment['dosage_range']['min_mg'],
                    'dosage_max_mg': treatment['dosage_range']['max_mg'],
                    'dosage_default_mg': treatment['dosage_range']['default_mg']
                })
        
        print(f"✅ Created {len(treatments)} treatment relationships")
    
    def validate_graph(self):
        """Run validation checks"""
        with self.driver.session() as session:
            # Count nodes
            disease_count = session.run("MATCH (d:Disease) RETURN count(d) as count").single()['count']
            herb_count = session.run("MATCH (h:Herb) RETURN count(h) as count").single()['count']
            treatment_count = session.run("MATCH ()-[t:TREATS]->() RETURN count(t) as count").single()['count']
            
            print("\n" + "=" * 50)
            print("Knowledge Graph Summary")
            print("=" * 50)
            print(f"Diseases:   {disease_count:,}")
            print(f"Herbs:      {herb_count:,}")
            print(f"Treatments: {treatment_count:,}")
            
            # Check for orphan nodes
            orphan_diseases = session.run("""
                MATCH (d:Disease)
                WHERE NOT (d)<-[:TREATS]-()
                RETURN count(d) as count
            """).single()['count']
            
            orphan_herbs = session.run("""
                MATCH (h:Herb)
                WHERE NOT (h)-[:TREATS]->()
                RETURN count(h) as count
            """).single()['count']
            
            print(f"\nOrphan diseases (no treatments): {orphan_diseases}")
            print(f"Orphan herbs (no uses): {orphan_herbs}")
            
            if orphan_diseases > 0:
                print("⚠️  Warning: Some diseases have no treatments")
            if orphan_herbs > 0:
                print("⚠️  Warning: Some herbs have no uses")
            
            # Sample queries
            print("\n" + "=" * 50)
            print("Sample Queries")
            print("=" * 50)
            
            # Most common herbs
            top_herbs = session.run("""
                MATCH (h:Herb)-[:TREATS]->()
                RETURN h.name as herb, count(*) as disease_count
                ORDER BY disease_count DESC
                LIMIT 5
            """).values()
            
            print("\nTop 5 herbs (by disease coverage):")
            for herb, count in top_herbs:
                print(f"  - {herb}: {count} diseases")
            
            # Diseases with most treatment options
            top_diseases = session.run("""
                MATCH ()-[:TREATS]->(d:Disease)
                RETURN d.name as disease, count(*) as herb_count
                ORDER BY herb_count DESC
                LIMIT 5
            """).values()
            
            print("\nTop 5 diseases (by treatment options):")
            for disease, count in top_diseases:
                print(f"  - {disease}: {count} herbs")
            
            print("=" * 50)


def main():
    parser = argparse.ArgumentParser(description="Load AYUSH Knowledge Graph into Neo4j")
    parser.add_argument('--input', type=str, required=True, help='Path to JSON file')
    parser.add_argument('--neo4j-uri', type=str, default='bolt://localhost:7687', help='Neo4j URI')
    parser.add_argument('--username', type=str, default='neo4j', help='Neo4j username')
    parser.add_argument('--password', type=str, default='ayushnetra', help='Neo4j password')
    parser.add_argument('--clear', action='store_true', help='Clear existing data')
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("AYUSH Knowledge Graph Loader")
    print("=" * 60)
    
    # Load JSON data
    print(f"\nLoading data from {args.input}...")
    with open(args.input, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    diseases = data.get('diseases', [])
    herbs = data.get('herbs', [])
    treatments = data.get('treatments', [])
    
    print(f"  Diseases:   {len(diseases)}")
    print(f"  Herbs:      {len(herbs)}")
    print(f"  Treatments: {len(treatments)}")
    
    # Connect to Neo4j
    print(f"\nConnecting to Neo4j at {args.neo4j_uri}...")
    loader = KnowledgeGraphLoader(args.neo4j_uri, args.username, args.password)
    
    try:
        # Clear database if requested
        if args.clear:
            print("\nClearing existing database...")
            loader.clear_database()
        
        # Create indexes
        print("\nCreating indexes...")
        loader.create_indexes()
        
        # Load data
        print("\nLoading nodes and relationships...")
        loader.load_diseases(diseases)
        loader.load_herbs(herbs)
        loader.load_treatments(treatments)
        
        # Validate
        print("\nValidating knowledge graph...")
        loader.validate_graph()
        
        print("\n✅ Knowledge Graph loaded successfully!")
        print(f"\n🔗 Neo4j Browser: http://localhost:7474")
        print(f"   Username: {args.username}")
        print(f"   Password: {args.password}")
        
    finally:
        loader.close()


if __name__ == "__main__":
    main()
