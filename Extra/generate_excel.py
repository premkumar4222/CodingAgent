import os
import sys
import csv
import subprocess

# Ensure openpyxl is installed
try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    print("openpyxl is not installed. Attempting to install it...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "openpyxl"], check=True)
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
        print("openpyxl installed successfully.")
    except Exception as e:
        print(f"Failed to install openpyxl: {e}")
        sys.exit(1)

# STTM data structured as dictionary rows
sttm_data = [
    # DM (Demographics)
    {
        "Mapping_Rule_ID": "STTM_DM_001",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_DEMOG",
        "Source_Field": "STUDY_ID",
        "Source_Data_Type": "VARCHAR(50)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "DM",
        "Target_Field": "STUDYID",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Map study identifier directly from raw demographics.",
        "Business_Rules": "Must match the protocol number.",
        "SQL_Snippet": "src.STUDY_ID",
        "Comments": "Primary key component."
    },
    {
        "Mapping_Rule_ID": "STTM_DM_002",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "N/A",
        "Source_Field": "N/A",
        "Source_Data_Type": "N/A",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "DM",
        "Target_Field": "DOMAIN",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Hardcode the domain identifier as 'DM'.",
        "Business_Rules": "Must be 'DM' for demographics domain.",
        "SQL_Snippet": "'DM'",
        "Comments": "Required standard SDTM variable."
    },
    {
        "Mapping_Rule_ID": "STTM_DM_003",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_DEMOG",
        "Source_Field": "STUDY_ID; SITE_ID; SUBJ_ID",
        "Source_Data_Type": "VARCHAR(50); VARCHAR(10); VARCHAR(10)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "DM",
        "Target_Field": "USUBJID",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Concatenate STUDY_ID, SITE_ID, and SUBJ_ID separated by hyphens (e.g. 'STUDY-SITE-SUBJ').",
        "Business_Rules": "Unique subject identifier across the entire study. Must not be null or duplicated.",
        "SQL_Snippet": "CONCAT(src.STUDY_ID, '-', src.SITE_ID, '-', src.SUBJ_ID)",
        "Comments": "Critical identifier used for merging across all domains."
    },
    {
        "Mapping_Rule_ID": "STTM_DM_004",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_DEMOG",
        "Source_Field": "SUBJ_ID",
        "Source_Data_Type": "VARCHAR(10)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "DM",
        "Target_Field": "SUBJID",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Map subject identifier directly.",
        "Business_Rules": "Unique identifier for a subject within a site.",
        "SQL_Snippet": "src.SUBJ_ID",
        "Comments": "Usually a 3 or 4 digit number."
    },
    {
        "Mapping_Rule_ID": "STTM_DM_005",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_DEMOG",
        "Source_Field": "RAND_DT",
        "Source_Data_Type": "DATE",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "DM",
        "Target_Field": "RFSTDTC",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "ISO 8601",
        "Transformation_Logic": "Convert Randomization Date to ISO 8601 format (YYYY-MM-DD). If date is missing, use date of first dose.",
        "Business_Rules": "Reference Start Date. Represents the date/time of first exposure to treatment.",
        "SQL_Snippet": "CASE WHEN src.RAND_DT IS NOT NULL THEN TO_CHAR(src.RAND_DT, 'YYYY-MM-DD') ELSE (SELECT MIN(ex.EXSTDTC) FROM EX ex WHERE ex.USUBJID = target.USUBJID) END",
        "Comments": "Important baseline anchor."
    },
    {
        "Mapping_Rule_ID": "STTM_DM_006",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_DEMOG",
        "Source_Field": "LAST_VISIT_DT",
        "Source_Data_Type": "DATE",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "DM",
        "Target_Field": "RFENDTC",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "ISO 8601",
        "Transformation_Logic": "Convert Last Visit Date to ISO 8601 format (YYYY-MM-DD).",
        "Business_Rules": "Reference End Date. Represents the date of last trial participation. If deceased, use date of death.",
        "SQL_Snippet": "TO_CHAR(src.LAST_VISIT_DT, 'YYYY-MM-DD')",
        "Comments": "Used to calculate trial duration."
    },
    {
        "Mapping_Rule_ID": "STTM_DM_007",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_DEMOG",
        "Source_Field": "BIRTH_DT",
        "Source_Data_Type": "DATE",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "DM",
        "Target_Field": "BRTHDTC",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "ISO 8601",
        "Transformation_Logic": "Convert Birth Date to ISO 8601 format (YYYY-MM-DD). Handle partial dates (e.g. YYYY or YYYY-MM) if parts are missing.",
        "Business_Rules": "Used for age calculations. Date of birth must be collected in accordance with privacy laws.",
        "SQL_Snippet": "TO_CHAR(src.BIRTH_DT, 'YYYY-MM-DD')",
        "Comments": "Can be partial to protect privacy."
    },
    {
        "Mapping_Rule_ID": "STTM_DM_008",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_DEMOG",
        "Source_Field": "BIRTH_DT; INFORM_CONSENT_DT",
        "Source_Data_Type": "DATE; DATE",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "DM",
        "Target_Field": "AGE",
        "Target_Data_Type": "numeric",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Calculate the age of the subject at the time of informed consent as an integer number of years.",
        "Business_Rules": "Subject must be at least 18 years old at consent date to meet inclusion criteria.",
        "SQL_Snippet": "FLOOR(MONTHS_BETWEEN(src.INFORM_CONSENT_DT, src.BIRTH_DT) / 12)",
        "Comments": "Derived variable."
    },
    {
        "Mapping_Rule_ID": "STTM_DM_009",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "N/A",
        "Source_Field": "N/A",
        "Source_Data_Type": "N/A",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "DM",
        "Target_Field": "AGEU",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "Age Unit (C66742)",
        "Transformation_Logic": "Hardcode value as 'YEARS' when AGE is calculated.",
        "Business_Rules": "Must be 'YEARS' for adult trials.",
        "SQL_Snippet": "'YEARS'",
        "Comments": "Controlled terminology code C81255."
    },
    {
        "Mapping_Rule_ID": "STTM_DM_010",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_DEMOG",
        "Source_Field": "GENDER",
        "Source_Data_Type": "VARCHAR(10)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "DM",
        "Target_Field": "SEX",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "Sex (C66781)",
        "Transformation_Logic": "Map source gender value to SDTM sex code: 'Male' -> 'M', 'Female' -> 'F', and 'Unknown' -> 'U'.",
        "Business_Rules": "Required field. Cannot be null. Codelist C66781.",
        "SQL_Snippet": "CASE WHEN UPPER(src.GENDER) = 'MALE' THEN 'M' WHEN UPPER(src.GENDER) = 'FEMALE' THEN 'F' ELSE 'U' END",
        "Comments": "Matches CDISC standard."
    },
    {
        "Mapping_Rule_ID": "STTM_DM_011",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_DEMOG",
        "Source_Field": "RACE_CD",
        "Source_Data_Type": "VARCHAR(20)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "DM",
        "Target_Field": "RACE",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "Race (C74457)",
        "Transformation_Logic": "Map raw race codes to SDTM Controlled Terminology C74457 ('W' -> 'WHITE', 'B' -> 'BLACK OR AFRICAN AMERICAN', 'A' -> 'ASIAN', 'N' -> 'AMERICAN INDIAN OR ALASKA NATIVE', 'H' -> 'NATIVE HAWAIIAN OR OTHER PACIFIC ISLANDER', else 'OTHER').",
        "Business_Rules": "Multiple races should be handled according to protocol instructions.",
        "SQL_Snippet": "CASE WHEN src.RACE_CD = 'W' THEN 'WHITE' WHEN src.RACE_CD = 'B' THEN 'BLACK OR AFRICAN AMERICAN' WHEN src.RACE_CD = 'A' THEN 'ASIAN' WHEN src.RACE_CD = 'N' THEN 'AMERICAN INDIAN OR ALASKA NATIVE' WHEN src.RACE_CD = 'H' THEN 'NATIVE HAWAIIAN OR OTHER PACIFIC ISLANDER' ELSE 'OTHER' END",
        "Comments": "Required SDTM demographic field."
    },
    {
        "Mapping_Rule_ID": "STTM_DM_012",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_DEMOG",
        "Source_Field": "ETHNIC_CD",
        "Source_Data_Type": "VARCHAR(20)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "DM",
        "Target_Field": "ETHNIC",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "Ethnic (C66790)",
        "Transformation_Logic": "Map raw ethnicity to SDTM Controlled Terminology C66790 ('HISPANIC' -> 'HISPANIC OR LATINO', 'NOT_HISPANIC' -> 'NOT HISPANIC OR LATINO', else 'UNKNOWN').",
        "Business_Rules": "Required SDTM demographic field.",
        "SQL_Snippet": "CASE WHEN src.ETHNIC_CD = 'HISPANIC' THEN 'HISPANIC OR LATINO' WHEN src.ETHNIC_CD = 'NOT_HISPANIC' THEN 'NOT HISPANIC OR LATINO' ELSE 'UNKNOWN' END",
        "Comments": "Controlled terminology."
    },
    {
        "Mapping_Rule_ID": "STTM_DM_013",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_DEMOG",
        "Source_Field": "COUNTRY_CD",
        "Source_Data_Type": "VARCHAR(3)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "DM",
        "Target_Field": "COUNTRY",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "ISO 3166-1 Alpha-3",
        "Transformation_Logic": "Map source country code directly in 3-letter ISO-3166 alpha-3 format.",
        "Business_Rules": "Must be uppercase 3-letter format.",
        "SQL_Snippet": "UPPER(src.COUNTRY_CD)",
        "Comments": "Used for geographical subgroup analysis."
    },
    # AE (Adverse Events)
    {
        "Mapping_Rule_ID": "STTM_AE_001",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_AE",
        "Source_Field": "STUDY_ID",
        "Source_Data_Type": "VARCHAR(50)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "AE",
        "Target_Field": "STUDYID",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Map study identifier directly from raw adverse events.",
        "Business_Rules": "Must match Demographics STUDYID.",
        "SQL_Snippet": "src.STUDY_ID",
        "Comments": "Primary key component."
    },
    {
        "Mapping_Rule_ID": "STTM_AE_002",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "N/A",
        "Source_Field": "N/A",
        "Source_Data_Type": "N/A",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "AE",
        "Target_Field": "DOMAIN",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Hardcode the domain identifier as 'AE'.",
        "Business_Rules": "Must be 'AE' for adverse events domain.",
        "SQL_Snippet": "'AE'",
        "Comments": "Required standard SDTM variable."
    },
    {
        "Mapping_Rule_ID": "STTM_AE_003",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_AE",
        "Source_Field": "STUDY_ID; SITE_ID; SUBJ_ID",
        "Source_Data_Type": "VARCHAR(50); VARCHAR(10); VARCHAR(10)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "AE",
        "Target_Field": "USUBJID",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Concatenate STUDY_ID, SITE_ID, and SUBJ_ID separated by hyphens (e.g. 'STUDY-SITE-SUBJ').",
        "Business_Rules": "Must match Demographics USUBJID. Used for relationship mapping.",
        "SQL_Snippet": "CONCAT(src.STUDY_ID, '-', src.SITE_ID, '-', src.SUBJ_ID)",
        "Comments": "Primary key component."
    },
    {
        "Mapping_Rule_ID": "STTM_AE_004",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_AE",
        "Source_Field": "AE_START_DT",
        "Source_Data_Type": "DATE",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "AE",
        "Target_Field": "AESEQ",
        "Target_Data_Type": "numeric",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Assign a sequential integer number starting at 1 for each subject ordered by AE start date.",
        "Business_Rules": "Must be unique and sequential within each USUBJID.",
        "SQL_Snippet": "ROW_NUMBER() OVER (PARTITION BY src.STUDY_ID, src.SUBJ_ID ORDER BY src.AE_START_DT)",
        "Comments": "Derived sequence number."
    },
    {
        "Mapping_Rule_ID": "STTM_AE_005",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_AE",
        "Source_Field": "AE_VERBATIM",
        "Source_Data_Type": "VARCHAR(200)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "AE",
        "Target_Field": "AETERM",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Map verbatim term directly from raw adverse events.",
        "Business_Rules": "Cannot be null. Represents the event as recorded by the investigator.",
        "SQL_Snippet": "src.AE_VERBATIM",
        "Comments": "Source verbatim term."
    },
    {
        "Mapping_Rule_ID": "STTM_AE_006",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_AE",
        "Source_Field": "AE_VERBATIM",
        "Source_Data_Type": "VARCHAR(200)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "AE",
        "Target_Field": "AEDECOD",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "MedDRA PT (C11223)",
        "Transformation_Logic": "Map verbatim term to MedDRA Preferred Term (PT) using the active MedDRA coding dictionary.",
        "Business_Rules": "Coding must be done using MedDRA version 25.0.",
        "SQL_Snippet": "meddra.get_pt(src.AE_VERBATIM)",
        "Comments": "Derived using automated/manual coding dictionary."
    },
    {
        "Mapping_Rule_ID": "STTM_AE_007",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_AE",
        "Source_Field": "AE_VERBATIM",
        "Source_Data_Type": "VARCHAR(200)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "AE",
        "Target_Field": "AEBODSYS",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "MedDRA SOC (C11222)",
        "Transformation_Logic": "Map verbatim term to MedDRA System Organ Class (SOC) using the active MedDRA coding dictionary.",
        "Business_Rules": "Coding must be done using MedDRA version 25.0.",
        "SQL_Snippet": "meddra.get_soc(src.AE_VERBATIM)",
        "Comments": "Derived using automated/manual coding dictionary."
    },
    {
        "Mapping_Rule_ID": "STTM_AE_008",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_AE",
        "Source_Field": "AE_START_DT",
        "Source_Data_Type": "DATE",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "AE",
        "Target_Field": "AESTDTC",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "ISO 8601",
        "Transformation_Logic": "Convert AE Start Date/Time to ISO 8601 format (YYYY-MM-DD or YYYY-MM-DDThh:mm:ss). If date is partial (e.g. missing day or month), populate as partial ISO format (YYYY-MM).",
        "Business_Rules": "Start date/time of event.",
        "SQL_Snippet": "TO_CHAR(src.AE_START_DT, 'YYYY-MM-DD')",
        "Comments": "Start date/time of event."
    },
    {
        "Mapping_Rule_ID": "STTM_AE_009",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_AE",
        "Source_Field": "AE_END_DT; AE_ONGOING",
        "Source_Data_Type": "DATE; VARCHAR(3)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "AE",
        "Target_Field": "AEENDTC",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "ISO 8601",
        "Transformation_Logic": "Convert AE End Date/Time to ISO 8601 format. If AE is ongoing (AE_ONGOING = 'YES'), leave target field null.",
        "Business_Rules": "If event is not ongoing, end date must be populated and must be >= start date.",
        "SQL_Snippet": "CASE WHEN src.AE_ONGOING = 'YES' THEN NULL ELSE TO_CHAR(src.AE_END_DT, 'YYYY-MM-DD') END",
        "Comments": "End date/time of event."
    },
    {
        "Mapping_Rule_ID": "STTM_AE_010",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_AE",
        "Source_Field": "AE_SEVERITY",
        "Source_Data_Type": "VARCHAR(10)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "AE",
        "Target_Field": "AESEV",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "Severity (C66769)",
        "Transformation_Logic": "Map source severity to standard SDTM values: 'Mild' -> 'MILD', 'Moderate' -> 'MODERATE', 'Severe' -> 'SEVERE'.",
        "Business_Rules": "Codelist C66769.",
        "SQL_Snippet": "CASE WHEN UPPER(src.AE_SEVERITY) = 'MILD' THEN 'MILD' WHEN UPPER(src.AE_SEVERITY) = 'MODERATE' THEN 'MODERATE' WHEN UPPER(src.AE_SEVERITY) = 'SEVERE' THEN 'SEVERE' ELSE NULL END",
        "Comments": "Degree of intensity of the event."
    },
    {
        "Mapping_Rule_ID": "STTM_AE_011",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_AE",
        "Source_Field": "AE_SERIOUS_YN",
        "Source_Data_Type": "VARCHAR(3)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "AE",
        "Target_Field": "AESER",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "NY (C66742)",
        "Transformation_Logic": "Map source serious indicator: 'Yes' -> 'Y', 'No' -> 'N'.",
        "Business_Rules": "If AESER = 'Y', serious criteria must be provided.",
        "SQL_Snippet": "CASE WHEN UPPER(src.AE_SERIOUS_YN) = 'YES' THEN 'Y' ELSE 'N' END",
        "Comments": "Serious adverse event flag."
    },
    {
        "Mapping_Rule_ID": "STTM_AE_012",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_AE",
        "Source_Field": "AE_RELATION",
        "Source_Data_Type": "VARCHAR(20)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "AE",
        "Target_Field": "AEREL",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "Causality (C66775)",
        "Transformation_Logic": "Map relationship to study drug to standard terminology: 'Related' -> 'RELATED', 'Possibly Related' -> 'RELATED', 'Not Related' -> 'NOT RELATED'.",
        "Business_Rules": "Codelist C66775. Used to evaluate drug safety.",
        "SQL_Snippet": "CASE WHEN UPPER(src.AE_RELATION) IN ('RELATED', 'POSSIBLY RELATED') THEN 'RELATED' ELSE 'NOT RELATED' END",
        "Comments": "Causality assessment."
    },
    {
        "Mapping_Rule_ID": "STTM_AE_013",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_AE",
        "Source_Field": "AE_OUTCOME",
        "Source_Data_Type": "VARCHAR(30)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "AE",
        "Target_Field": "AEOUT",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "Outcome (C66768)",
        "Transformation_Logic": "Map outcome to standard values: 'Resolved' -> 'RECOVERED/RESOLVED', 'Resolving' -> 'RECOVERING/RESOLVING', 'Not Resolved' -> 'NOT RECOVERED/NOT RESOLVED', 'Fatal' -> 'FATAL'.",
        "Business_Rules": "Codelist C66768.",
        "SQL_Snippet": "CASE WHEN UPPER(src.AE_OUTCOME) = 'RESOLVED' THEN 'RECOVERED/RESOLVED' WHEN UPPER(src.AE_OUTCOME) = 'RESOLVING' THEN 'RECOVERING/RESOLVING' WHEN UPPER(src.AE_OUTCOME) = 'NOT RESOLVED' THEN 'NOT RECOVERED/NOT RESOLVED' WHEN UPPER(src.AE_OUTCOME) = 'FATAL' THEN 'FATAL' ELSE 'UNKNOWN' END",
        "Comments": "Outcome of adverse event."
    },
    # LB (Laboratory)
    {
        "Mapping_Rule_ID": "STTM_LB_001",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_LAB",
        "Source_Field": "STUDY_ID",
        "Source_Data_Type": "VARCHAR(50)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "LB",
        "Target_Field": "STUDYID",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Map study identifier directly from raw lab table.",
        "Business_Rules": "Must match Demographics STUDYID.",
        "SQL_Snippet": "src.STUDY_ID",
        "Comments": "Primary key component."
    },
    {
        "Mapping_Rule_ID": "STTM_LB_002",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "N/A",
        "Source_Field": "N/A",
        "Source_Data_Type": "N/A",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "LB",
        "Target_Field": "DOMAIN",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Hardcode the domain identifier as 'LB'.",
        "Business_Rules": "Must be 'LB' for laboratory domain.",
        "SQL_Snippet": "'LB'",
        "Comments": "Required standard SDTM variable."
    },
    {
        "Mapping_Rule_ID": "STTM_LB_003",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_LAB",
        "Source_Field": "STUDY_ID; SITE_ID; SUBJ_ID",
        "Source_Data_Type": "VARCHAR(50); VARCHAR(10); VARCHAR(10)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "LB",
        "Target_Field": "USUBJID",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Concatenate STUDY_ID, SITE_ID, and SUBJ_ID separated by hyphens (e.g. 'STUDY-SITE-SUBJ').",
        "Business_Rules": "Must match Demographics USUBJID.",
        "SQL_Snippet": "CONCAT(src.STUDY_ID, '-', src.SITE_ID, '-', src.SUBJ_ID)",
        "Comments": "Primary key component."
    },
    {
        "Mapping_Rule_ID": "STTM_LB_004",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_LAB",
        "Source_Field": "LAB_TEST_DT",
        "Source_Data_Type": "DATE",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "LB",
        "Target_Field": "LBSEQ",
        "Target_Data_Type": "numeric",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Assign sequential integer starting at 1 for each subject ordered by lab test date and time.",
        "Business_Rules": "Must be unique and sequential within each USUBJID.",
        "SQL_Snippet": "ROW_NUMBER() OVER (PARTITION BY src.STUDY_ID, src.SUBJ_ID ORDER BY src.LAB_TEST_DT)",
        "Comments": "Derived sequence number."
    },
    {
        "Mapping_Rule_ID": "STTM_LB_005",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_LAB",
        "Source_Field": "TEST_CD",
        "Source_Data_Type": "VARCHAR(10)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "LB",
        "Target_Field": "LBTESTCD",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "Lab Test Code (C67153)",
        "Transformation_Logic": "Map raw test code directly. Must be standard CDISC test code (e.g. 'ALT', 'AST', 'GLUC', 'CREAT').",
        "Business_Rules": "Must match CDISC LBTESTCD codelist C67153.",
        "SQL_Snippet": "src.TEST_CD",
        "Comments": "Short code for laboratory test."
    },
    {
        "Mapping_Rule_ID": "STTM_LB_006",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_LAB",
        "Source_Field": "TEST_NAME",
        "Source_Data_Type": "VARCHAR(50)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "LB",
        "Target_Field": "LBTEST",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "Lab Test Name (C67152)",
        "Transformation_Logic": "Map raw test name directly. Must be standard CDISC test name (e.g. 'Alanine Aminotransferase', 'Glucose').",
        "Business_Rules": "Must match CDISC LBTEST codelist C67152.",
        "SQL_Snippet": "src.TEST_NAME",
        "Comments": "Full name of laboratory test."
    },
    {
        "Mapping_Rule_ID": "STTM_LB_007",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_LAB",
        "Source_Field": "LAB_CAT",
        "Source_Data_Type": "VARCHAR(20)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "LB",
        "Target_Field": "LBCAT",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Map lab category to target (e.g. 'CHEMISTRY', 'HEMATOLOGY', 'URINALYSIS').",
        "Business_Rules": "Converts category to uppercase for consistency.",
        "SQL_Snippet": "UPPER(src.LAB_CAT)",
        "Comments": "Category of lab test."
    },
    {
        "Mapping_Rule_ID": "STTM_LB_008",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_LAB",
        "Source_Field": "RESULT_VAL",
        "Source_Data_Type": "NUMERIC",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "LB",
        "Target_Field": "LBORRES",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Convert numeric lab result to string.",
        "Business_Rules": "Original result in findings must be represented as a character string.",
        "SQL_Snippet": "CAST(src.RESULT_VAL AS VARCHAR)",
        "Comments": "Original result."
    },
    {
        "Mapping_Rule_ID": "STTM_LB_009",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_LAB",
        "Source_Field": "RESULT_VAL",
        "Source_Data_Type": "NUMERIC",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "LB",
        "Target_Field": "LBSTRESN",
        "Target_Data_Type": "numeric",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Copy numeric lab result directly into standard numeric result field.",
        "Business_Rules": "Used for calculation and statistical modeling.",
        "SQL_Snippet": "src.RESULT_VAL",
        "Comments": "Standard numeric result."
    },
    {
        "Mapping_Rule_ID": "STTM_LB_010",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_LAB",
        "Source_Field": "RESULT_UNIT",
        "Source_Data_Type": "VARCHAR(15)",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "LB",
        "Target_Field": "LBORRESU",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "Units (C71620)",
        "Transformation_Logic": "Map source result unit directly (e.g. 'g/L', 'mmol/L').",
        "Business_Rules": "Must match standard unit codelist C71620.",
        "SQL_Snippet": "src.RESULT_UNIT",
        "Comments": "Original units."
    },
    {
        "Mapping_Rule_ID": "STTM_LB_011",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_LAB",
        "Source_Field": "LAB_TEST_DT",
        "Source_Data_Type": "DATE",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "LB",
        "Target_Field": "LBDTC",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "ISO 8601",
        "Transformation_Logic": "Convert lab test date and time to ISO format (YYYY-MM-DD or YYYY-MM-DDThh:mm). If time is missing, default to YYYY-MM-DD.",
        "Business_Rules": "Sample collection date.",
        "SQL_Snippet": "TO_CHAR(src.LAB_TEST_DT, 'YYYY-MM-DD\"T\"HH24:MI')",
        "Comments": "Sample collection date."
    },
    {
        "Mapping_Rule_ID": "STTM_LB_012",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_LAB",
        "Source_Field": "REF_LOW",
        "Source_Data_Type": "NUMERIC",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "LB",
        "Target_Field": "LBREFLO",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Move reference range low limit directly.",
        "Business_Rules": "Lower limit of normal range.",
        "SQL_Snippet": "CAST(src.REF_LOW AS VARCHAR)",
        "Comments": "Normal range lower bound."
    },
    {
        "Mapping_Rule_ID": "STTM_LB_013",
        "Source_System": "EDC_Medidata_Rave",
        "Source_Dataset": "RAW_LAB",
        "Source_Field": "REF_HIGH",
        "Source_Data_Type": "NUMERIC",
        "Target_Standard": "CDISC_SDTM_v2.0",
        "Target_Domain": "LB",
        "Target_Field": "LBREFHI",
        "Target_Data_Type": "char",
        "Controlled_Terminology": "N/A",
        "Transformation_Logic": "Move reference range high limit directly.",
        "Business_Rules": "Upper limit of normal range.",
        "SQL_Snippet": "CAST(src.REF_HIGH AS VARCHAR)",
        "Comments": "Normal range upper bound."
    }
]

headers = [
    "Mapping_Rule_ID", "Source_System", "Source_Dataset", "Source_Field", 
    "Source_Data_Type", "Target_Standard", "Target_Domain", "Target_Field", 
    "Target_Data_Type", "Controlled_Terminology", "Transformation_Logic", 
    "Business_Rules", "SQL_Snippet", "Comments"
]

def write_csv(csv_path):
    print(f"Writing clean CSV to {csv_path}...")
    with open(csv_path, mode='w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for row in sttm_data:
            writer.writerow(row)
    print("CSV written successfully.")

def write_excel(excel_path):
    print(f"Creating formatted Excel file at {excel_path}...")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Source-to-Target Mapping"
    
    # Enable gridlines
    ws.views.sheetView[0].showGridLines = True

    # Styles
    navy_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    zebra_fill = PatternFill(start_color="F2F5F8", end_color="F2F5F8", fill_type="solid")
    white_font_bold = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    data_font = Font(name="Segoe UI", size=10)
    data_font_bold = Font(name="Segoe UI", size=10, bold=True)
    
    thin_side = Side(border_style="thin", color="D3D3D3")
    thin_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
    
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    data_align_left = Alignment(horizontal="left", vertical="top", wrap_text=True)
    data_align_center = Alignment(horizontal="center", vertical="top", wrap_text=True)

    # Title rows
    ws.merge_cells("A1:N1")
    title_cell = ws["A1"]
    title_cell.value = "Clinical Trial Data Pipeline: Source-to-Target Mapping (STTM)"
    title_cell.font = Font(name="Segoe UI", size=16, bold=True, color="1F4E78")
    title_cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 40

    ws.merge_cells("A2:N2")
    subtitle_cell = ws["A2"]
    subtitle_cell.value = "Target Standards: CDISC SDTM v2.0 (Demographics, Adverse Events, Lab Test Results) | Source System: EDC (Medidata Rave)"
    subtitle_cell.font = Font(name="Segoe UI", size=10, italic=True, color="555555")
    subtitle_cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[2].height = 20

    # Spacing
    ws.row_dimensions[3].height = 10

    # Write Headers (Row 4)
    ws.row_dimensions[4].height = 28
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col_idx, value=header)
        cell.font = white_font_bold
        cell.fill = navy_fill
        cell.alignment = header_align
        cell.border = thin_border

    # Write Data (Rows 5+)
    for r_idx, row_dict in enumerate(sttm_data, 5):
        ws.row_dimensions[r_idx].height = 50  # Generous height for text wrap
        is_even = (r_idx % 2 == 0)
        
        for c_idx, header in enumerate(headers, 1):
            val = row_dict[header]
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.font = data_font
            cell.border = thin_border
            
            # Alignments & formatting based on column
            if header in ["Mapping_Rule_ID", "Source_System", "Source_Data_Type", "Target_Standard", "Target_Domain", "Target_Field", "Target_Data_Type", "Controlled_Terminology"]:
                cell.alignment = data_align_center
                if header in ["Mapping_Rule_ID", "Target_Field"]:
                    cell.font = data_font_bold
            else:
                cell.alignment = data_align_left

            if is_even:
                cell.fill = zebra_fill

    # Auto-adjust column widths
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        c_idx = col[0].column
        header_name = headers[c_idx - 1]
        
        max_len = 0
        for cell in col[3:]:  # Check row 4 (header) and below
            if cell.value:
                lines = str(cell.value).split('\n')
                max_len = max(max_len, max(len(line) for line in lines))
        
        if header_name in ["Transformation_Logic", "Business_Rules", "SQL_Snippet", "Comments"]:
            col_width = 45
        elif header_name in ["Mapping_Rule_ID", "Target_Field", "Source_Field"]:
            col_width = max(max_len + 4, 15)
        else:
            col_width = max(max_len + 4, 12)
            
        ws.column_dimensions[col_letter].width = min(col_width, 60)

    # Freeze panes
    ws.freeze_panes = "A5"

    wb.save(excel_path)
    print("Excel file created successfully.")

if __name__ == "__main__":
    csv_file = r"c:\Users\premkumar\Desktop\PharmaCodeGenerator\pharma_source_to_target_mapping.csv"
    excel_file = r"c:\Users\premkumar\Desktop\PharmaCodeGenerator\pharma_source_to_target_mapping.xlsx"
    
    # Write files
    write_csv(csv_file)
    write_excel(excel_file)
    print("Done!")
