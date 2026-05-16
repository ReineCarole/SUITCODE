from dotenv import load_dotenv
from jose import jwt, JWTError
from datetime import datetime, timedelta
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import os

# Load environment variables
load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")

print("SECRET:", SECRET_KEY)

# Bearer token security
security = HTTPBearer()


# CREATE JWT TOKEN
def create_access_token(data: dict):
    to_encode = data.copy()

    expire = datetime.utcnow() + timedelta(minutes=60)

    to_encode.update({"exp": expire})

    encoded_jwt = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return encoded_jwt


# VERIFY JWT TOKEN
def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    try:
        # Extract token only
        token = credentials.credentials

        # Decode token
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        return payload

    except JWTError as e:
        print("JWT ERROR:", e)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )


# ADMIN ONLY ACCESS
def admin_only(user=Depends(verify_token)):
    if user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admins only"
        )

    return user