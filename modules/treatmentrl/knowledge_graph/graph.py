"""
AYUSH Knowledge Graph

Neo4j-based knowledge graph containing:
- Diseases (Roga) from classical texts
- Medicinal plants (Dravya) from AYUSH formulary
- Treatment protocols from Charaka Samhita, Sushruta Samhita
- Safety constraints and contraindications
"""

from neo4j import GraphDatabase
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import json
from pathlib import Path


@dataclass
class DiseaseNode:
    """Disease (Roga) entity"""
    id: str
    name: str
    sanskrit_name: str
    dosha_involvement: List[str]  # ['vata', 'pitta', 'kapha']
    symptoms: List[str]
    severity: str  # 'mild', 'moderate', 'severe'
    icd_code: Optional[str] = None


@dataclass
class HerbNode:
    """Medicinal plant (Dravya) entity"""
    id: str
    name: str
    sanskrit_name: str
    botanical_name: str
    rasa: List[str]  # Taste (madhura, amla, lavana, katu, tikta, kashaya)
    guna: List[str]  # Properties (laghu, guru, ruksha, snigdha, etc.)
    virya: str  # Potency (ushna/sheeta)
    vipaka: str  # Post-digestive effect
    dosha_effect: Dict[str, str]  # {'vata': 'pacifies', 'pitta': 'aggravates'}
    parts_used: List[str]  # roots, leaves, flowers, etc.
    safety_rating: str  # 'safe', 'moderate', 'restricted'
    contraindications: List[str]


@dataclass
class TreatmentProtocol:
    """Complete treatment recommendation"""
    disease_id: str
    herbs: List[Dict]  # [{'herb_id', 'dosage', 'duration', 'form'}]
    panchakarma: List[str]  # Cleansing procedures
    dietary_recommendations: List[str]
    lifestyle_modifications: List[str]
    yoga_pranayama: List[str]
    expected_duration_days: int
    contraindications: List[str]
    monitoring_parameters: List[str]


class AyushKnowledgeGraph:
    """
    Manages Neo4j knowledge graph for AYUSH domain.
    """
    
    def __init__(
        self,
        uri: str = "bolt://localhost:7687",
        user: str = "neo4j",
        password: str = "ayushnetra"
    ):
        """
        Initialize connection to Neo4j.
        
        Args:
            uri: Neo4j connection URI
            user: Database username
            password: Database password
        """
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self._initialize_schema()
    
    def close(self):
        """Close database connection"""
        self.driver.close()
    
    def _initialize_schema(self):
        """Create indexes and constraints"""
        with self.driver.session() as session:
            # Create constraints
            session.run(
                "CREATE CONSTRAINT disease_id IF NOT EXISTS "
                "FOR (d:Disease) REQUIRE d.id IS UNIQUE"
            )
            
            session.run(
                "CREATE CONSTRAINT herb_id IF NOT EXISTS "
                "FOR (h:Herb) REQUIRE h.id IS UNIQUE"
            )
            
            session.run(
                "CREATE CONSTRAINT prakriti_id IF NOT EXISTS "
                "FOR (p:Prakriti) REQUIRE p.type IS UNIQUE"
            )
            
            # Create indexes for faster queries
            session.run(
                "CREATE INDEX disease_name IF NOT EXISTS "
                "FOR (d:Disease) ON (d.name)"
            )
            
            session.run(
                "CREATE INDEX herb_name IF NOT EXISTS "
                "FOR (h:Herb) ON (h.name)"
            )
    
    def add_disease(self, disease: DiseaseNode):
        """Add disease node to graph"""
        with self.driver.session() as session:
            session.run(
                """
                MERGE (d:Disease {id: $id})
                SET d.name = $name,
                    d.sanskrit_name = $sanskrit_name,
                    d.dosha_involvement = $dosha_involvement,
                    d.symptoms = $symptoms,
                    d.severity = $severity,
                    d.icd_code = $icd_code
                """,
                id=disease.id,
                name=disease.name,
                sanskrit_name=disease.sanskrit_name,
                dosha_involvement=disease.dosha_involvement,
                symptoms=disease.symptoms,
                severity=disease.severity,
                icd_code=disease.icd_code
            )
    
    def add_herb(self, herb: HerbNode):
        """Add medicinal plant node to graph"""
        with self.driver.session() as session:
            session.run(
                """
                MERGE (h:Herb {id: $id})
                SET h.name = $name,
                    h.sanskrit_name = $sanskrit_name,
                    h.botanical_name = $botanical_name,
                    h.rasa = $rasa,
                    h.guna = $guna,
                    h.virya = $virya,
                    h.vipaka = $vipaka,
                    h.parts_used = $parts_used,
                    h.safety_rating = $safety_rating,
                    h.contraindications = $contraindications
                """,
                id=herb.id,
                name=herb.name,
                sanskrit_name=herb.sanskrit_name,
                botanical_name=herb.botanical_name,
                rasa=herb.rasa,
                guna=herb.guna,
                virya=herb.virya,
                vipaka=herb.vipaka,
                parts_used=herb.parts_used,
                safety_rating=herb.safety_rating,
                contraindications=herb.contraindications
            )
            
            # Add dosha effect relationships
            for dosha, effect in herb.dosha_effect.items():
                session.run(
                    """
                    MATCH (h:Herb {id: $herb_id})
                    MERGE (d:Dosha {name: $dosha})
                    MERGE (h)-[r:AFFECTS_DOSHA {effect: $effect}]->(d)
                    """,
                    herb_id=herb.id,
                    dosha=dosha,
                    effect=effect
                )
    
    def add_treatment_edge(
        self,
        disease_id: str,
        herb_id: str,
        efficacy_score: float,
        evidence_level: str,
        source: str
    ):
        """
        Add treatment relationship between disease and herb.
        
        Args:
            disease_id: Disease node ID
            herb_id: Herb node ID
            efficacy_score: 0-1 effectiveness score from literature
            evidence_level: 'classical_text', 'clinical_trial', 'expert_consensus'
            source: Reference citation
        """
        with self.driver.session() as session:
            session.run(
                """
                MATCH (d:Disease {id: $disease_id})
                MATCH (h:Herb {id: $herb_id})
                MERGE (h)-[t:TREATS {
                    efficacy_score: $efficacy_score,
                    evidence_level: $evidence_level,
                    source: $source
                }]->(d)
                """,
                disease_id=disease_id,
                herb_id=herb_id,
                efficacy_score=efficacy_score,
                evidence_level=evidence_level,
                source=source
            )
    
    def add_contraindication(
        self,
        herb_id: str,
        condition: str,
        severity: str = "moderate"
    ):
        """Add contraindication for herb"""
        with self.driver.session() as session:
            session.run(
                """
                MATCH (h:Herb {id: $herb_id})
                MERGE (c:Contraindication {condition: $condition})
                MERGE (h)-[r:CONTRAINDICATED_IN {severity: $severity}]->(c)
                """,
                herb_id=herb_id,
                condition=condition,
                severity=severity
            )
    
    def get_treatment_candidates(
        self,
        disease_id: str,
        prakriti: Optional[List[str]] = None,
        exclude_conditions: Optional[List[str]] = None
    ) -> List[Dict]:
        """
        Get candidate herbs for treating a disease.
        
        Args:
            disease_id: Disease to treat
            prakriti: Patient's Prakriti type
            exclude_conditions: Contraindications to avoid
            
        Returns:
            List of herb candidates with efficacy scores
        """
        with self.driver.session() as session:
            # Base query
            query = """
                MATCH (h:Herb)-[t:TREATS]->(d:Disease {id: $disease_id})
                WHERE NOT EXISTS {
                    MATCH (h)-[:CONTRAINDICATED_IN]->(c:Contraindication)
                    WHERE c.condition IN $exclude_conditions
                }
                RETURN h.id AS herb_id,
                       h.name AS herb_name,
                       h.sanskrit_name AS sanskrit_name,
                       t.efficacy_score AS efficacy,
                       t.evidence_level AS evidence,
                       h.safety_rating AS safety
                ORDER BY t.efficacy_score DESC
            """
            
            result = session.run(
                query,
                disease_id=disease_id,
                exclude_conditions=exclude_conditions or []
            )
            
            candidates = []
            for record in result:
                candidates.append({
                    'herb_id': record['herb_id'],
                    'herb_name': record['herb_name'],
                    'sanskrit_name': record['sanskrit_name'],
                    'efficacy': record['efficacy'],
                    'evidence': record['evidence'],
                    'safety': record['safety']
                })
            
            return candidates
    
    def get_herb_interactions(
        self,
        herb_ids: List[str]
    ) -> List[Dict]:
        """
        Check for herb-herb interactions.
        
        Args:
            herb_ids: List of herb IDs to check
            
        Returns:
            List of interactions
        """
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH (h1:Herb)-[i:INTERACTS_WITH]->(h2:Herb)
                WHERE h1.id IN $herb_ids AND h2.id IN $herb_ids
                RETURN h1.name AS herb1,
                       h2.name AS herb2,
                       i.interaction_type AS type,
                       i.severity AS severity,
                       i.description AS description
                """,
                herb_ids=herb_ids
            )
            
            interactions = []
            for record in result:
                interactions.append({
                    'herb1': record['herb1'],
                    'herb2': record['herb2'],
                    'type': record['type'],
                    'severity': record['severity'],
                    'description': record['description']
                })
            
            return interactions
    
    def load_from_json(self, data_path: str):
        """
        Load knowledge graph from JSON file.
        
        Expected structure:
        {
            "diseases": [...],
            "herbs": [...],
            "treatments": [...]
        }
        """
        with open(data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Load diseases
        for disease_data in data.get('diseases', []):
            disease = DiseaseNode(**disease_data)
            self.add_disease(disease)
        
        # Load herbs
        for herb_data in data.get('herbs', []):
            herb = HerbNode(**herb_data)
            self.add_herb(herb)
        
        # Load treatment relationships
        for treatment in data.get('treatments', []):
            self.add_treatment_edge(**treatment)
        
        # Load contraindications
        for contra in data.get('contraindications', []):
            self.add_contraindication(**contra)
    
    def validate_treatment_protocol(
        self,
        protocol: TreatmentProtocol,
        patient_conditions: List[str]
    ) -> Tuple[bool, List[str]]:
        """
        Validate treatment protocol for safety.
        
        Args:
            protocol: Proposed treatment
            patient_conditions: Patient's existing conditions
            
        Returns:
            (is_valid, warnings)
        """
        warnings = []
        
        # Check herb contraindications
        for herb_data in protocol.herbs:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (h:Herb {id: $herb_id})-[r:CONTRAINDICATED_IN]->(c:Contraindication)
                    WHERE c.condition IN $patient_conditions
                    RETURN c.condition AS condition, r.severity AS severity
                    """,
                    herb_id=herb_data['herb_id'],
                    patient_conditions=patient_conditions
                )
                
                for record in result:
                    warnings.append(
                        f"Contraindication: {herb_data['herb_id']} not recommended "
                        f"for {record['condition']} (severity: {record['severity']})"
                    )
        
        # Check herb interactions
        herb_ids = [h['herb_id'] for h in protocol.herbs]
        interactions = self.get_herb_interactions(herb_ids)
        
        for interaction in interactions:
            if interaction['severity'] in ['severe', 'moderate']:
                warnings.append(
                    f"Interaction: {interaction['herb1']} and {interaction['herb2']} "
                    f"({interaction['severity']}) - {interaction['description']}"
                )
        
        is_valid = all(w for w in warnings if 'severe' not in w.lower())
        
        return is_valid, warnings


def initialize_ayush_knowledge_base(kg: AyushKnowledgeGraph):
    """
    Initialize knowledge graph with core AYUSH data.
    
    This is a starter set. Full KB should be loaded from JSON.
    """
    # Sample diseases
    diseases = [
        DiseaseNode(
            id="ASHMARI",
            name="Kidney Stone",
            sanskrit_name="Ashmari",
            dosha_involvement=["kapha", "vata"],
            symptoms=["flank pain", "dysuria", "hematuria"],
            severity="moderate",
            icd_code="N20.0"
        ),
        DiseaseNode(
            id="AMAVATA",
            name="Rheumatoid Arthritis",
            sanskrit_name="Amavata",
            dosha_involvement=["vata", "kapha"],
            symptoms=["joint pain", "morning stiffness", "swelling"],
            severity="moderate",
            icd_code="M06.9"
        ),
        DiseaseNode(
            id="PRAMEHA",
            name="Diabetes Mellitus",
            sanskrit_name="Prameha",
            dosha_involvement=["kapha", "pitta"],
            symptoms=["polyuria", "polydipsia", "weight loss"],
            severity="severe",
            icd_code="E11.9"
        )
    ]
    
    # Sample herbs
    herbs = [
        HerbNode(
            id="VARUNA",
            name="Varuna",
            sanskrit_name="Varuṇa",
            botanical_name="Crataeva nurvala",
            rasa=["tikta", "kashaya"],
            guna=["laghu"],
            virya="ushna",
            vipaka="katu",
            dosha_effect={"kapha": "pacifies", "vata": "pacifies"},
            parts_used=["bark", "root"],
            safety_rating="safe",
            contraindications=["pregnancy"]
        ),
        HerbNode(
            id="GUGGULU",
            name="Guggulu",
            sanskrit_name="Guggulu",
            botanical_name="Commiphora mukul",
            rasa=["tikta", "katu", "kashaya"],
            guna=["laghu", "ruksha"],
            virya="ushna",
            vipaka="katu",
            dosha_effect={"vata": "pacifies", "kapha": "pacifies"},
            parts_used=["resin"],
            safety_rating="moderate",
            contraindications=["pregnancy", "bleeding disorders"]
        ),
        HerbNode(
            id="GUDUCHI",
            name="Guduchi",
            sanskrit_name="Guḍūcī",
            botanical_name="Tinospora cordifolia",
            rasa=["tikta", "kashaya"],
            guna=["laghu"],
            virya="ushna",
            vipaka="madhura",
            dosha_effect={"vata": "pacifies", "pitta": "pacifies", "kapha": "pacifies"},
            parts_used=["stem"],
            safety_rating="safe",
            contraindications=[]
        )
    ]
    
    # Add to graph
    for disease in diseases:
        kg.add_disease(disease)
    
    for herb in herbs:
        kg.add_herb(herb)
    
    # Add treatment relationships
    treatments = [
        {
            "disease_id": "ASHMARI",
            "herb_id": "VARUNA",
            "efficacy_score": 0.85,
            "evidence_level": "clinical_trial",
            "source": "Charaka Samhita, Chikitsa Sthana 26"
        },
        {
            "disease_id": "AMAVATA",
            "herb_id": "GUGGULU",
            "efficacy_score": 0.78,
            "evidence_level": "clinical_trial",
            "source": "Multiple RCTs, CCRAS database"
        },
        {
            "disease_id": "PRAMEHA",
            "herb_id": "GUDUCHI",
            "efficacy_score": 0.72,
            "evidence_level": "expert_consensus",
            "source": "AYUSH guidelines for diabetes"
        }
    ]
    
    for treatment in treatments:
        kg.add_treatment_edge(**treatment)
