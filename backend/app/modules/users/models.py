from datetime import datetime

from sqlalchemy import (
  Boolean,
  CheckConstraint,
  DateTime,
  Integer,
  String,
  Text,
  UniqueConstraint,
  func,
  true,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):

  __tablename__ = "users"

  __table_args__ = (
    UniqueConstraint("email",name="uq_user_email"),
    CheckConstraint("email = lower(email)", name="ck_user_email_lowercase"),
    CheckConstraint("role IN ('user','admin')",name= "ck_user_role")
  )


  id : Mapped[int] = mapped_column(
        Integer,primary_key=True,
        nullable=False

  )

  email : Mapped[str] = mapped_column(
        String(254),
        nullable=False

  )

  password_hash : Mapped[str] = mapped_column(
        Text , 
        nullable=False

  )

  role: Mapped[str] = mapped_column(
      String(20),
      nullable=False,
      server_default="user"
  )

  is_active: Mapped[bool] = mapped_column(
      Boolean,
      nullable=False,
      server_default=true()
  )

  created_at: Mapped[datetime] = mapped_column(
      DateTime(timezone=True),
      nullable=False,
      server_default=func.now()
  )
