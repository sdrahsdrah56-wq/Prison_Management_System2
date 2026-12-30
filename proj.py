from connection import engine, Base
from models import Prisoner, Employee

def create_database():
    Base.metadata.create_all(bind=engine)
    print("Database created successfully!")

if __name__ == "__main__":
    create_database()