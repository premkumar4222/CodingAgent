import logging
from typing import List, Dict, Any
from rdflib import Graph, Literal, RDF, URIRef, Namespace
from rdflib.namespace import RDFS, OWL

logger = logging.getLogger(__name__)

# Define Namespace for Pharma STTM Ontology
PHARMA = Namespace("http://enterprise.org/ontology/pharma#")

class OntologyService:
    def __init__(self):
        logger.info("Initializing RDFLib Ontology Graph...")
        self.g = Graph()
        self.g.bind("pharma", PHARMA)
        self.g.bind("rdfs", RDFS)
        self.g.bind("rdf", RDF)
        self.g.bind("owl", OWL)
        
        self._initialize_base_ontology()

    def _initialize_base_ontology(self):
        """Builds standard CDISC and clinical mappings ontology hierarchies."""
        # Concept Classes
        self.g.add((PHARMA.Domain, RDF.type, OWL.Class))
        self.g.add((PHARMA.Field, RDF.type, OWL.Class))
        self.g.add((PHARMA.SubjectAttribute, RDF.type, OWL.Class))
        self.g.add((PHARMA.Identifier, RDF.type, OWL.Class))
        
        # Subclass hierarchies
        self.g.add((PHARMA.DemographicsDomain, RDFS.subClassOf, PHARMA.Domain))
        self.g.add((PHARMA.AdverseEventsDomain, RDFS.subClassOf, PHARMA.Domain))
        self.g.add((PHARMA.LabDomain, RDFS.subClassOf, PHARMA.Domain))
        
        # Labels and Descriptions
        self.g.add((PHARMA.DemographicsDomain, RDFS.label, Literal("Demographics Domain (DM)")))
        self.g.add((PHARMA.AdverseEventsDomain, RDFS.label, Literal("Adverse Events Domain (AE)")))
        self.g.add((PHARMA.LabDomain, RDFS.label, Literal("Laboratory Test Results Domain (LB)")))
        
        # Define Object Properties
        self.g.add((PHARMA.belongsToDomain, RDF.type, OWL.ObjectProperty))
        self.g.add((PHARMA.belongsToDomain, RDFS.domain, PHARMA.Field))
        self.g.add((PHARMA.belongsToDomain, RDFS.range, PHARMA.Domain))

        self.g.add((PHARMA.hasAttributeType, RDF.type, OWL.ObjectProperty))
        
        # Inject standard mapping nodes into triple store
        # DM Core Ontology
        self.g.add((PHARMA.USUBJID, RDF.type, PHARMA.Field))
        self.g.add((PHARMA.USUBJID, RDFS.label, Literal("Unique Subject Identifier")))
        self.g.add((PHARMA.USUBJID, PHARMA.belongsToDomain, PHARMA.DemographicsDomain))
        self.g.add((PHARMA.USUBJID, PHARMA.hasAttributeType, PHARMA.Identifier))

        self.g.add((PHARMA.AGE, RDF.type, PHARMA.Field))
        self.g.add((PHARMA.AGE, RDFS.label, Literal("Subject Age")))
        self.g.add((PHARMA.AGE, PHARMA.belongsToDomain, PHARMA.DemographicsDomain))
        self.g.add((PHARMA.AGE, PHARMA.hasAttributeType, PHARMA.SubjectAttribute))

        self.g.add((PHARMA.SEX, RDF.type, PHARMA.Field))
        self.g.add((PHARMA.SEX, RDFS.label, Literal("Subject Sex / Gender")))
        self.g.add((PHARMA.SEX, PHARMA.belongsToDomain, PHARMA.DemographicsDomain))
        self.g.add((PHARMA.SEX, PHARMA.hasAttributeType, PHARMA.SubjectAttribute))

        # AE Core Ontology
        self.g.add((PHARMA.AETERM, RDF.type, PHARMA.Field))
        self.g.add((PHARMA.AETERM, RDFS.label, Literal("Adverse Event Verbatim Term")))
        self.g.add((PHARMA.AETERM, PHARMA.belongsToDomain, PHARMA.AdverseEventsDomain))

        self.g.add((PHARMA.AEDECOD, RDF.type, PHARMA.Field))
        self.g.add((PHARMA.AEDECOD, RDFS.label, Literal("Adverse Event Dictionary Preferred Term (MedDRA coded)")))
        self.g.add((PHARMA.AEDECOD, PHARMA.belongsToDomain, PHARMA.AdverseEventsDomain))
        
        logger.info(f"Ontology initialized with {len(self.g)} triples.")

    def add_mapping_triple(self, mapping_rule_id: str, field_name: str, domain_name: str):
        """Dynamically add parsed STTM mapping information to ontology graph."""
        rule_uri = URIRef(PHARMA[mapping_rule_id])
        field_uri = URIRef(PHARMA[field_name])
        
        # Decide domain URI
        if domain_name.upper() == "DM":
            domain_uri = PHARMA.DemographicsDomain
        elif domain_name.upper() == "AE":
            domain_uri = PHARMA.AdverseEventsDomain
        elif domain_name.upper() == "LB":
            domain_uri = PHARMA.LabDomain
        else:
            domain_uri = URIRef(PHARMA[f"{domain_name}Domain"])

        self.g.add((field_uri, RDF.type, PHARMA.Field))
        self.g.add((field_uri, RDFS.label, Literal(field_name)))
        self.g.add((field_uri, PHARMA.belongsToDomain, domain_uri))
        self.g.add((rule_uri, RDF.type, OWL.NamedIndividual))
        self.g.add((rule_uri, RDFS.label, Literal(f"Mapping rule {mapping_rule_id} for {field_name}")))
        self.g.add((rule_uri, PHARMA.mapsToField, field_uri))

    def sparql_query(self, query_str: str) -> List[Dict[str, Any]]:
        """Run standard SPARQL semantic reasoning query against the store."""
        try:
            qres = self.g.query(query_str)
            results = []
            for row in qres:
                row_dict = {}
                for idx, var in enumerate(qres.vars):
                    # Convert rdflib types to readable string formats
                    val = row[idx]
                    if val is not None:
                        row_dict[str(var)] = str(val.toPython() if hasattr(val, 'toPython') else val)
                    else:
                        row_dict[str(var)] = None
                results.append(row_dict)
            return results
        except Exception as e:
            logger.error(f"SPARQL execution failed: {e}")
            return []

    def get_ontology_concept(self, term: str) -> List[Dict[str, Any]]:
        """Lookup RDF labels and relationships corresponding to a term name."""
        # Simple SPARQL lookup for semantic metadata
        query = f"""
        PREFIX pharma: <http://enterprise.org/ontology/pharma#>
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        
        SELECT ?concept ?label ?domain ?domainLabel WHERE {{
            ?concept rdfs:label ?label .
            FILTER (regex(str(?concept), "{term}", "i") || regex(str(?label), "{term}", "i"))
            OPTIONAL {{
                ?concept pharma:belongsToDomain ?domain .
                ?domain rdfs:label ?domainLabel .
            }}
        }}
        """
        return self.sparql_query(query)

# Singleton instance
ontology_service = OntologyService()
