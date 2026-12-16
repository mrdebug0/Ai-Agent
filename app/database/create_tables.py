from app.database.db import engine
from app.database.models import Base


def create_tables() -> None:
    """Create all database tables defined in SQLAlchemy models."""
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully!")


if __name__ == "__main__":
    create_tables()
