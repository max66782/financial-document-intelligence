
from src.database.session import Base, engine

# Import models so SQLAlchemy registers their tables.
from src.database.models import Document, ReviewQueue


def create_tables():
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    create_tables()
    print("Database tables created successfully.")
