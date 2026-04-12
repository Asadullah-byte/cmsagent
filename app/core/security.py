from app.core.config import settings
import jwt
from passlib.context import CryptContext

hash_context = CryptContext(schemes=[
                              "argon2"], deprecated="auto", argon2__memory_cost=131072, argon2__time_cost=4)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return hash_context.verify(plain_password, hashed_password)

def hash_password(password: str)-> str:
    return hash_context.hash(password)

def create_session_token(data: dict) -> str:
    to_encode = data.copy()
    encoded_jwt = jwt.encode(to_encode, settings.SESSION_SECRET_KEY, algorithm=settings.SESSION_ALGORITHM)
    return encoded_jwt