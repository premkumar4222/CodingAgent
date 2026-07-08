import logging
from sqlalchemy import create_engine, Column, String, Text, Integer, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
from app.config.config import settings

logger = logging.getLogger(__name__)

Base = declarative_base()

class IngestionJob(Base):
    __tablename__ = 'ingestion_jobs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(255), nullable=False)
    status = Column(String(50), default="PENDING")
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)

class MappingRule(Base):
    __tablename__ = 'mapping_rules'
    
    mapping_rule_id = Column(String(100), primary_key=True)
    source_system = Column(String(100))
    source_dataset = Column(String(100))
    source_field = Column(String(255))
    source_data_type = Column(String(100))
    target_standard = Column(String(100))
    target_domain = Column(String(50))
    target_field = Column(String(100))
    target_data_type = Column(String(100))
    controlled_terminology = Column(String(255))
    transformation_logic = Column(Text)
    business_rules = Column(Text)
    sql_snippet = Column(Text)
    comments = Column(Text)
    job_id = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

# Engine setup
engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    logger.info("Initializing metadata database...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables initialized.")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
