from app.core.database import SessionLocal
from app.seed.mock_data import seed_database


def main():
    db = SessionLocal()
    try:
        seed_database(db)
        print("Seed complete: additive room and resource inventory synchronized.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
