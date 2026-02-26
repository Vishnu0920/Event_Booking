from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from app.core import security
from app.core.database import get_db
from sqlalchemy.orm import Session
from app.models import models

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
        
        # IMPORTANT: Convert user_id to integer for database comparison
        # JWT stores everything as strings, but our user IDs are integers in the database
        return int(user_id)

    except JWTError:
        raise credentials_exception
    except ValueError:
        # Raised if int() conversion fails
        raise credentials_exception


def get_current_admin(
    token: str = Depends(oauth2_scheme), 
    db: Session = Depends(get_db)
):
    """
    Dependency to verify that the current user is an admin.
    
    Process:
    1. Extracts user_id from JWT token
    2. Fetches user record from database
    3. Checks if user has is_admin flag set to True
    
    Returns:
        models.User - The verified admin user object
    
    Raises:
        HTTPException 401 - If token is invalid or user not found
        HTTPException 403 - If user exists but is not an admin
    """
    # 1. First, get the user_id from the token
    user_id = get_current_user(token)
    
    # 2. Fetch the user record from the database
    user = db.query(models.User).filter(models.User.id == user_id).first()
    
    # 3. Check the is_admin boolean
    if not user or not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="You do not have administrative privileges to perform this action."
        )
    
    return user  # Returns the verified admin object
    


