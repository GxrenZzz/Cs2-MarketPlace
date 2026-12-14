from app.core.config import settings
from app.modules.users.models import User
from app.database import SessionLocal
from sqlalchemy import select
from app.core.security import hash_password



def create_admin():
  # validate credentials 
  admin_email = settings.ADMIN_EMAIL

  admin_password = settings.ADMIN_PASSWORD

  if admin_email is None or  admin_password is None:

    raise ValueError("Admin Credentials are missing")

  # normalize email 

  admin_email = admin_email.lower().strip()

  # extract password

  admin_password = admin_password.get_secret_value()

  
  # database verification 

  with SessionLocal() as session:
      
      stmt = select(User).where(User.email == admin_email)

      existing_user = session.scalar(stmt)

      if existing_user is not None:
          
          if existing_user.role == "admin":
            print("Admin already exists")
            return
          raise ValueError("Email already belongs to a regular user")


      # hash_password 
      hashed_password = hash_password(admin_password)

      # Instantiate user

      new_user = User(
         email = admin_email,
         password_hash = hashed_password,
         role = "admin"
      )

      session.add(new_user)
      session.commit() 



if __name__ == "__main__":
    create_admin()