from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from app.core import security

oauth2_scheme=OAuth2PasswordBearer(tokenUrl="/login")

def get_current_user(token: str=Depends(oauth2_scheme)):
    credentials_exception=HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
    )

    try:
        payload=jwt.decode(token, security.SECRET_KEY, algorithms=[security.ALGORITHM])
        user_id: str=payload.get("sub")
        if user_id is None:
            raise credentials_exception
        
        return user_id

    except JWTError:
        raise credentials_exception
    