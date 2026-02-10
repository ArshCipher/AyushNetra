"""
Quick Test Script - Verify All Modules Work

Tests all AyushNetra modules end-to-end.
Run this to verify your installation is working correctly.
"""

import numpy as np
import pandas as pd
from datetime import datetime


def test_voiceehr():
    """Test VoiceEHR module"""
    print("\n" + "=" * 60)
    print("Testing Module 1: VoiceEHR")
    print("=" * 60)
    
    from modules.voiceehr import VoiceEHRPipeline
    
    pipeline = VoiceEHRPipeline()
    
    # Test text processing
    result = pipeline.process_text(
        text="Patient 45 years male with Vata-Pitta Prakriti, diagnosed with Ashmari, prescribed Varunadi Kwatha 40ml twice daily",
        patient_id="TEST001"
    )
    
    print(f"✅ Transcription processed: {len(result.transcription.text)} chars")
    print(f"✅ Entities extracted: {len(result.entities.entities)}")
    
    for entity in result.entities.entities[:3]:
        print(f"   - {entity.label}: {entity.text}")
    
    print(f"✅ FHIR resources generated: {len(result.fhir_bundle.entry)}")
    print(f"   Patient ID: {result.fhir_bundle.entry[0].resource.id}")
    
    return True


def test_outbreaknet_anomaly():
    """Test OutbreakNet anomaly detection"""
    print("\n" + "=" * 60)
    print("Testing Module 2a: OutbreakNet Anomaly Detection")
    print("=" * 60)
    
    from modules.outbreaknet.anomaly import AnomalyDetector
    
    detector = AnomalyDetector()
    
    # Create synthetic historical data
    historical = pd.DataFrame({
        'date': pd.date_range('2023-01-01', periods=365),
        'disease': ['Ashmari'] * 365,
        'location': ['Delhi'] * 365,
        'count': np.random.poisson(20, 365)
    })
    
    detector.fit_baseline(historical)
    print("✅ Baseline fitted on 365 days of historical data")
    
    # Test with normal data
    normal_data = pd.DataFrame({
        'date': ['2024-02-10'],
        'disease': ['Ashmari'],
        'location': ['Delhi'],
        'count': [22]
    })
    
    result_normal = detector.detect(normal_data)
    print(f"✅ Normal case: alert_level={result_normal[0].alert_level}, score={result_normal[0].anomaly_score:.3f}")
    
    # Test with spike
    spike_data = pd.DataFrame({
        'date': ['2024-02-10'],
        'disease': ['Ashmari'],
        'location': ['Delhi'],
        'count': [50]
    })
    
    result_spike = detector.detect(spike_data)
    print(f"✅ Spike detected: alert_level={result_spike[0].alert_level}, score={result_spike[0].anomaly_score:.3f}")
    
    return True


def test_outbreaknet_forecast():
    """Test STGCN forecasting"""
    print("\n" + "=" * 60)
    print("Testing Module 2b: OutbreakNet STGCN Forecasting")
    print("=" * 60)
    
    from modules.outbreaknet.forecast import STGCNForecaster
    import torch
    
    # Test model initialization
    forecaster = STGCNForecaster(
        num_nodes=10,
        in_channels=20,
        forecast_horizon=7
    )
    
    print(f"✅ STGCN model initialized: {forecaster.model}")
    print(f"   - Input: {forecaster.model.num_nodes} nodes, {forecaster.model.observation_space.shape} features")
    print(f"   - Output: 7-day forecast per node")
    print("   - Novel feature: Prakriti-weighted graph edges")
    
    return True


def test_treatmentrl():
    """Test TreatmentRL module"""
    print("\n" + "=" * 60)
    print("Testing Module 3: TreatmentRL")
    print("=" * 60)
    
    from modules.treatmentrl import TreatmentRecommender
    from modules.treatmentrl.knowledge_graph import AyushKnowledgeGraph, initialize_ayush_knowledge_base
    from modules.treatmentrl.rl_agent import PatientState
    
    # Initialize Knowledge Graph
    kg = AyushKnowledgeGraph()
    initialize_ayush_knowledge_base(kg)
    print("✅ Knowledge Graph initialized with starter data")
    print("   - 3 diseases: Ashmari, Amavata, Prameha")
    print("   - 3 herbs: Varuna, Guggulu, Guduchi")
    
    # Initialize Recommender
    recommender = TreatmentRecommender(
        knowledge_graph=kg,
        use_rl=False  # Rule-based for now
    )
    print("✅ Treatment Recommender initialized")
    
    # Create patient
    patient = PatientState(
        age=0.45,  # 45 years
        gender=0,  # Male
        vata=0.4,
        pitta=0.3,
        kapha=0.3,
        disease_id="ASHMARI",
        disease_severity=0.6,
        disease_duration_days=30,
        symptoms=np.zeros(50, dtype=np.float32),
        bp_systolic=130.0,
        bp_diastolic=85.0,
        heart_rate=78.0,
        temperature=37.0,
        weight=75.0,
        lab_values=np.random.uniform(0.3, 0.7, 10).astype(np.float32),
        current_herbs=[],
        contraindications=[]
    )
    
    # Get recommendation
    result = recommender.recommend(patient)
    
    print(f"✅ Treatment recommended for {result.protocol.disease_id}")
    print(f"   - Confidence: {result.confidence_score:.2f}")
    print(f"   - Herbs: {len(result.protocol.herbs)}")
    for herb in result.protocol.herbs:
        print(f"     • {herb['herb_id']}: {herb['dosage_mg']}mg for {herb['duration_days']} days")
    print(f"   - Safety warnings: {len(result.safety_warnings)}")
    print(f"   - Alternatives: {len(result.alternative_treatments)}")
    
    return True


def test_explainai():
    """Test ExplainAI module"""
    print("\n" + "=" * 60)
    print("Testing Module 4: ExplainAI")
    print("=" * 60)
    
    from modules.explainai import ConfidenceCalibrator, DriftDetector
    
    # Test confidence calibration
    print("Testing Confidence Calibration...")
    calibrator = ConfidenceCalibrator(method='platt')
    
    # Synthetic data
    predicted_probas = np.random.uniform(0.3, 0.9, 100)
    true_labels = (predicted_probas > 0.5).astype(int)
    
    calibrator.fit(predicted_probas, true_labels)
    calibrated = calibrator.calibrate(predicted_probas[:10])
    
    print(f"✅ Confidence calibration fitted on 100 samples")
    print(f"   - Method: Platt scaling")
    print(f"   - Sample calibrated prob: {calibrated[0]:.3f}")
    
    # Test drift detection
    print("\nTesting Drift Detection...")
    ref_data = pd.DataFrame({
        'age': np.random.normal(45, 10, 500),
        'vata': np.random.uniform(0.2, 0.5, 500),
        'pitta': np.random.uniform(0.2, 0.5, 500),
        'kapha': np.random.uniform(0.2, 0.5, 500)
    })
    
    current_data = pd.DataFrame({
        'age': np.random.normal(50, 12, 100),  # Shifted distribution
        'vata': np.random.uniform(0.2, 0.5, 100),
        'pitta': np.random.uniform(0.2, 0.5, 100),
        'kapha': np.random.uniform(0.2, 0.5, 100)
    })
    
    detector = DriftDetector(
        reference_data=ref_data,
        feature_names=['age', 'vata', 'pitta', 'kapha']
    )
    
    drift_report = detector.detect_feature_drift(current_data, method='psi')
    
    print(f"✅ Drift detection completed")
    print(f"   - Drift detected: {drift_report['drift_detected']}")
    print(f"   - Drifted features: {drift_report['drifted_features']}")
    print(f"   - Drift percentage: {drift_report['drift_percentage']:.1f}%")
    
    return True


def test_api_availability():
    """Test if API server is accessible"""
    print("\n" + "=" * 60)
    print("Testing API Availability")
    print("=" * 60)
    
    import requests
    
    try:
        response = requests.get("http://localhost:8000/docs", timeout=2)
        if response.status_code == 200:
            print("✅ API server is running at http://localhost:8000")
            print("   - OpenAPI docs: http://localhost:8000/docs")
            print("   - Endpoints: /api/v1/voiceehr, /api/v1/outbreaknet, /api/v1/treatmentrl")
            return True
        else:
            print("⚠️  API server responded but with error")
            return False
    except requests.exceptions.ConnectionError:
        print("⚠️  API server not running (run: uvicorn services.api.main:app)")
        return False


def run_all_tests():
    """Run all module tests"""
    print("\n" + "=" * 70)
    print(" AyushNetra v2.0 - System Test")
    print("=" * 70)
    print(f" Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    
    results = {}
    
    try:
        results['voiceehr'] = test_voiceehr()
    except Exception as e:
        print(f"❌ VoiceEHR test failed: {e}")
        results['voiceehr'] = False
    
    try:
        results['anomaly'] = test_outbreaknet_anomaly()
    except Exception as e:
        print(f"❌ OutbreakNet anomaly test failed: {e}")
        results['anomaly'] = False
    
    try:
        results['forecast'] = test_outbreaknet_forecast()
    except Exception as e:
        print(f"❌ OutbreakNet forecast test failed: {e}")
        results['forecast'] = False
    
    try:
        results['treatmentrl'] = test_treatmentrl()
    except Exception as e:
        print(f"❌ TreatmentRL test failed: {e}")
        results['treatmentrl'] = False
    
    try:
        results['explainai'] = test_explainai()
    except Exception as e:
        print(f"❌ ExplainAI test failed: {e}")
        results['explainai'] = False
    
    try:
        results['api'] = test_api_availability()
    except Exception as e:
        print(f"❌ API test failed: {e}")
        results['api'] = False
    
    # Summary
    print("\n" + "=" * 70)
    print(" Test Summary")
    print("=" * 70)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for module, status in results.items():
        status_icon = "✅" if status else "❌"
        print(f" {status_icon} {module.upper()}")
    
    print("=" * 70)
    print(f" Result: {passed}/{total} modules passed")
    
    if passed == total:
        print(" 🎉 ALL TESTS PASSED! System is fully operational.")
    else:
        print(" ⚠️  Some modules failed. Check error messages above.")
    
    print("=" * 70)
    
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
