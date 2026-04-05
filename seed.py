from app.database import SessionLocal, engine
from app import models

models.Base.metadata.create_all(bind=engine)

from app import crud, schemas, auth
from app.models import Role

db = SessionLocal()

existing = crud.get_user_by_username(db, "admin")
if existing:
    if not auth.verify_password("admin", existing.hashed_password):
        existing.hashed_password = crud.get_password_hash("admin")
        db.commit()
        print("Admin password updated to default: admin")
    else:
        print("Admin user already exists: username=admin")
else:
    user = schemas.UserCreate(username="admin", email="admin@example.com", password="admin", role=Role.admin)
    crud.create_user(db, user)
    print("Admin user created: username=admin, password=admin")

db.close()