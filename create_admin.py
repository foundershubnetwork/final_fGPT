from database import SessionLocal
from models import AdminUser
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def create_admin(username: str, email: str, password: str):
    db = SessionLocal()
    try:
        hashed_password = pwd_context.hash(password)
        admin = AdminUser(
            username=username,
            email=email,
            hashed_password=hashed_password
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        print(f"Admin user '{username}' created successfully!")
    except Exception as e:
        print(f"Error creating admin user: {str(e)}")
    finally:
        db.close()

if __name__ == "__main__":
    username = input("Enter admin username: ")
    email = input("Enter admin email: ")
    password = input("Enter admin password: ")
    create_admin(username, email, password) 