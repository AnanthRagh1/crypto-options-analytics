from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, JSON
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

DATABASE_URL = "sqlite:///./options_app.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class SearchHistory(Base):
    __tablename__ = "search_history"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    ticker = Column(String, index=True)
    target_price = Column(Float)
    investment_amount = Column(Float)
    target_days = Column(Integer, nullable=True)
    is_crypto = Column(Boolean, default=False)
    
    # Store the top 3 results as JSON string for quick retrieval
    top_results_json = Column(JSON)

class Bookmark(Base):
    __tablename__ = "bookmarks"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    ticker = Column(String, index=True)
    strike = Column(Float)
    expiry = Column(String)
    option_type = Column(String) # 'call' or 'put'
    notes = Column(String, nullable=True)

# Create the tables
Base.metadata.create_all(bind=engine)
