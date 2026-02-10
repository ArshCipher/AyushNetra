"""
Safety Constraints for AYUSH Treatment Recommendations

Implements safety checks based on classical texts and modern pharmacology.
"""

from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import numpy as np


@dataclass
class DosageRange:
    """Safe dosage range for a herb"""
    min_mg: float
    max_mg: float
    default_mg: float
    form: str  # 'powder', 'decoction', 'tablet', 'extract'
    frequency_per_day: int
    duration_max_days: int


# Standard dosage ranges from AYUSH formulary
HERB_DOSAGES = {
    "VARUNA": DosageRange(
        min_mg=500,
        max_mg=3000,
        default_mg=1500,
        form="powder",
        frequency_per_day=2,
        duration_max_days=90
    ),
    "GUGGULU": DosageRange(
        min_mg=500,
        max_mg=2000,
        default_mg=1000,
        form="extract",
        frequency_per_day=2,
        duration_max_days=120
    ),
    "GUDUCHI": DosageRange(
        min_mg=1000,
        max_mg=5000,
        default_mg=3000,
        form="powder",
        frequency_per_day=2,
        duration_max_days=180
    ),
    "ASHWAGANDHA": DosageRange(
        min_mg=500,
        max_mg=6000,
        default_mg=3000,
        form="powder",
        frequency_per_day=2,
        duration_max_days=180
    ),
    "TURMERIC": DosageRange(
        min_mg=500,
        max_mg=8000,
        default_mg=2000,
        form="powder",
        frequency_per_day=2,
        duration_max_days=365
    )
}


class SafetyConstraints:
    """
    Validates treatment recommendations for safety.
    """
    
    def __init__(self):
        self.dosage_db = HERB_DOSAGES
        
        # Contraindications by patient condition
        self.contraindications = {
            "pregnancy": ["GUGGULU", "VARUNA", "SHILAJIT"],
            "lactation": ["GUGGULU"],
            "bleeding_disorders": ["GUGGULU", "GARLIC"],
            "kidney_disease": ["LICORICE"],
            "liver_disease": ["KAVA"],
            "hypertension": ["LICORICE", "EPHEDRA"],
            "diabetes_medications": ["FENUGREEK", "GYMNEMA"],
            "blood_thinners": ["GUGGULU", "GARLIC", "TURMERIC"]
        }
        
        # Maximum number of herbs in a formulation
        self.max_herbs_per_formula = 15  # Classical Ayurvedic limit
        
        # Minimum gap between contradictory herbs (hours)
        self.min_gap_hours = 2
    
    def validate_dosage(
        self,
        herb_id: str,
        dosage_mg: float,
        duration_days: int
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate herb dosage is within safe range.
        
        Args:
            herb_id: Herb identifier
            dosage_mg: Daily dosage in milligrams
            duration_days: Treatment duration
            
        Returns:
            (is_valid, error_message)
        """
        if herb_id not in self.dosage_db:
            return False, f"Unknown herb: {herb_id}"
        
        dosage_range = self.dosage_db[herb_id]
        
        # Check dosage range
        if dosage_mg < dosage_range.min_mg:
            return False, (
                f"Dosage too low: {dosage_mg}mg < {dosage_range.min_mg}mg minimum"
            )
        
        if dosage_mg > dosage_range.max_mg:
            return False, (
                f"Dosage too high: {dosage_mg}mg > {dosage_range.max_mg}mg maximum"
            )
        
        # Check duration
        if duration_days > dosage_range.duration_max_days:
            return False, (
                f"Duration too long: {duration_days} days > "
                f"{dosage_range.duration_max_days} days maximum"
            )
        
        return True, None
    
    def check_contraindications(
        self,
        herb_ids: List[str],
        patient_conditions: List[str]
    ) -> List[str]:
        """
        Check for contraindications.
        
        Args:
            herb_ids: List of herbs in treatment
            patient_conditions: Patient's conditions/medications
            
        Returns:
            List of warning messages
        """
        warnings = []
        
        for condition in patient_conditions:
            if condition in self.contraindications:
                contraindicated_herbs = self.contraindications[condition]
                
                for herb_id in herb_ids:
                    if herb_id in contraindicated_herbs:
                        warnings.append(
                            f"CONTRAINDICATION: {herb_id} is contraindicated "
                            f"in {condition.replace('_', ' ')}"
                        )
        
        return warnings
    
    def check_formula_complexity(
        self,
        herb_ids: List[str]
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate formula complexity.
        
        Classical Ayurveda recommends simpler formulations.
        """
        if len(herb_ids) > self.max_herbs_per_formula:
            return False, (
                f"Too many herbs: {len(herb_ids)} > "
                f"{self.max_herbs_per_formula} maximum"
            )
        
        if len(herb_ids) == 0:
            return False, "No herbs in formulation"
        
        return True, None
    
    def validate_treatment_protocol(
        self,
        herbs: List[Dict],
        patient_conditions: List[str]
    ) -> Tuple[bool, List[str]]:
        """
        Complete validation of treatment protocol.
        
        Args:
            herbs: List of {'herb_id', 'dosage_mg', 'duration_days'}
            patient_conditions: Patient conditions/medications
            
        Returns:
            (is_safe, warnings_list)
        """
        warnings = []
        is_safe = True
        
        # Check formula complexity
        herb_ids = [h['herb_id'] for h in herbs]
        valid, msg = self.check_formula_complexity(herb_ids)
        if not valid:
            warnings.append(f"FORMULA ERROR: {msg}")
            is_safe = False
        
        # Check each herb's dosage
        for herb in herbs:
            valid, msg = self.validate_dosage(
                herb['herb_id'],
                herb['dosage_mg'],
                herb['duration_days']
            )
            if not valid:
                warnings.append(f"DOSAGE ERROR: {msg}")
                is_safe = False
        
        # Check contraindications
        contra_warnings = self.check_contraindications(herb_ids, patient_conditions)
        if contra_warnings:
            warnings.extend(contra_warnings)
            # Contraindications are serious - mark as unsafe
            if any("CONTRAINDICATION" in w for w in contra_warnings):
                is_safe = False
        
        return is_safe, warnings


def validate_dosage(herb_id: str, dosage_mg: float, duration_days: int) -> Tuple[bool, Optional[str]]:
    """Convenience function for dosage validation"""
    constraints = SafetyConstraints()
    return constraints.validate_dosage(herb_id, dosage_mg, duration_days)


def check_herb_safety(
    herbs: List[Dict],
    patient_conditions: List[str]
) -> Tuple[bool, List[str]]:
    """Convenience function for safety check"""
    constraints = SafetyConstraints()
    return constraints.validate_treatment_protocol(herbs, patient_conditions)
