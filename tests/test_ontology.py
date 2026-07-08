import pytest
from app.services.ontology_service import ontology_service

def test_ontology_initialization():
    # Verify triples exist in the ontology
    assert len(ontology_service.g) > 0

def test_ontology_concept_lookup():
    results = ontology_service.get_ontology_concept("AGE")
    assert len(results) > 0
    # Verify label maps correctly
    assert any("subject age" in str(r.get("label")).lower() for r in results)
