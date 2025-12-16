"""
Admin API for managing users and whitelisting
"""
import os
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Depends, Header
from pydantic import BaseModel

from database import Database

# Admin API key from environment
ADMIN_API_KEY = os.getenv('ADMIN_API_KEY', 'change-me-in-production')


class WhitelistRequest(BaseModel):
    """Request model for whitelisting a user"""
    user_id: int


class WhitelistResponse(BaseModel):
    """Response model for whitelist operation"""
    success: bool
    message: str
    user_id: int


class UserResponse(BaseModel):
    """Response model for user data"""
    user_id: int
    username: Optional[str]
    conversation_id: Optional[str]
    is_whitelisted: bool
    created_at: str
    updated_at: str


def verify_admin_key(x_admin_key: str = Header(...)):
    """Verify admin API key"""
    if x_admin_key != ADMIN_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid admin API key")
    return True


def create_admin_router(database: Database):
    """
    Create admin API router
    
    Args:
        database: Database instance
    
    Returns:
        FastAPI router with admin endpoints
    """
    from fastapi import APIRouter
    
    router = APIRouter(prefix="/admin", tags=["admin"])
    
    @router.post("/whitelist", response_model=WhitelistResponse)
    async def whitelist_user(
        request: WhitelistRequest,
        authorized: bool = Depends(verify_admin_key)
    ):
        """
        Whitelist a user by user_id
        
        Requires: x-admin-key header with valid admin API key
        """
        try:
            # Check if user exists
            user = await database.get_user(request.user_id)
            if not user:
                raise HTTPException(
                    status_code=404,
                    detail=f"User {request.user_id} not found. User must use /start first."
                )
            
            # Whitelist the user
            await database.whitelist_user(request.user_id)
            
            return WhitelistResponse(
                success=True,
                message=f"User {request.user_id} has been whitelisted",
                user_id=request.user_id
            )
            
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.get("/users", response_model=List[UserResponse])
    async def get_users(
        whitelisted_only: bool = False,
        authorized: bool = Depends(verify_admin_key)
    ):
        """
        Get all users
        
        Query params:
        - whitelisted_only: If true, only return whitelisted users
        
        Requires: x-admin-key header with valid admin API key
        """
        try:
            users = await database.get_all_users(whitelisted_only=whitelisted_only)
            
            return [
                UserResponse(
                    user_id=user['user_id'],
                    username=user['username'],
                    conversation_id=user['conversation_id'],
                    is_whitelisted=user['is_whitelisted'],
                    created_at=user['created_at'].isoformat(),
                    updated_at=user['updated_at'].isoformat()
                )
                for user in users
            ]
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.get("/users/{user_id}", response_model=UserResponse)
    async def get_user(
        user_id: int,
        authorized: bool = Depends(verify_admin_key)
    ):
        """
        Get user by user_id
        
        Requires: x-admin-key header with valid admin API key
        """
        try:
            user = await database.get_user(user_id)
            
            if not user:
                raise HTTPException(status_code=404, detail=f"User {user_id} not found")
            
            return UserResponse(
                user_id=user['user_id'],
                username=user['username'],
                conversation_id=user['conversation_id'],
                is_whitelisted=user['is_whitelisted'],
                created_at=user['created_at'].isoformat(),
                updated_at=user['updated_at'].isoformat()
            )
            
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    return router

