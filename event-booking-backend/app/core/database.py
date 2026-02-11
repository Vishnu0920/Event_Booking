from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import Session
import os

# Create the path to the db file inside your /db folder
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "db", "seat_booking.db")
SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}"

# The engine is the core interface to the DB
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})

# Each instance of this class will be a database session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# We will inherit from this class to create each of the database models
Base = declarative_base()

# This function will be used by FastAPI to give each request a DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()