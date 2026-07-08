import pytest
import os
from sqlalchemy.orm import Session
from app.database.db_service import SessionLocal, MappingRule, init_db
from app.utils.parsers import parse_sttm_file

@pytest.fixture(scope="module")
def setup_db():
    init_db()
    db = SessionLocal()
    yield db
    db.close()

def test_csv_parser_sync(setup_db):
    db = setup_db
    
    # Create temporary mock csv file
    mock_csv = "temp_mock_sttm.csv"
    with open(mock_csv, "w", encoding="utf-8") as f:
        f.write(
            "Mapping_Rule_ID,Source_System,Source_Dataset,Source_Field,Source_Data_Type,Target_Standard,Target_Domain,Target_Field,Target_Data_Type,Controlled_Terminology,Transformation_Logic,Business_Rules,SQL_Snippet,Comments\n"
            "STTM_DM_099,EDC_Medidata_Rave,RAW_DEMOG,SUBJ_ID,VARCHAR(10),CDISC_SDTM_v2.0,DM,SUBJID,char,N/A,Map subject identifier directly.,Unique identifier for subject.,src.SUBJ_ID,Test entry."
        )
        
    try:
        result = parse_sttm_file(mock_csv, db)
        assert result["status"] == "SUCCESS"
        assert result["records_count"] == 1
        
        # Verify from database
        rule = db.query(MappingRule).filter(MappingRule.mapping_rule_id == "STTM_DM_099").first()
        assert rule is not None
        assert rule.target_field == "SUBJID"
        assert rule.source_field == "SUBJ_ID"
    finally:
        if os.path.exists(mock_csv):
            os.remove(mock_csv)
