from argon2 import PasswordHasher , Type
from argon2.exceptions import VerifyMismatchError, InvalidHashError

ph = PasswordHasher(
  memory_cost=65536,
  time_cost=3,
  parallelism=4,
  hash_len=32,
  salt_len=16,
  encoding="utf-8",
  type= Type.ID,
)


def hash_password(password:str) -> str:
  
  return ph.hash(password)

def verify_password(password:str , password_hash:str) -> bool:

  try : 
    return ph.verify(password_hash,password)
  except (VerifyMismatchError,InvalidHashError):
    return False


def needs_rehash(password_hash:str) -> bool:

  return ph.check_needs_rehash(password_hash)