"""
Database module for managing user state in PostgreSQL using SQLAlchemy
"""
import logging
from typing import Optional, Dict, List
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import select, update
from contextlib import asynccontextmanager

from models import Base, User, Message

logger = logging.getLogger(__name__)


class Database:
    """Database connection and operations manager using SQLAlchemy"""
    
    def __init__(self, database_url: str):
        # Convert postgresql:// to postgresql+asyncpg://
        if database_url.startswith('postgresql://'):
            database_url = database_url.replace('postgresql://', 'postgresql+asyncpg://', 1)
        elif not database_url.startswith('postgresql+asyncpg://'):
            raise ValueError("Database URL must start with 'postgresql://' or 'postgresql+asyncpg://'")
        
        self.database_url = database_url
        self.engine = None
        self.SessionLocal = None
    
    async def connect(self):
        """Initialize database connection and session factory"""
        try:
            self.engine = create_async_engine(
                self.database_url,
                echo=False,
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,
            )
            
            self.SessionLocal = async_sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            logger.info("Database connection initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize database connection: {e}")
            raise
    
    async def close(self):
        """Close database connection"""
        if self.engine:
            await self.engine.dispose()
            logger.info("Database connection closed")
    
    @asynccontextmanager
    async def get_session(self):
        """Get a database session"""
        if not self.SessionLocal:
            raise RuntimeError("Database not connected. Call connect() first.")
        
        async with self.SessionLocal() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
    
    @property
    def pool(self):
        """Compatibility property for health checks"""
        return self.engine
    
    async def create_user(self, user_id: int, username: Optional[str] = None) -> Dict:
        """
        Create a new user in the database
        
        Args:
            user_id: Telegram user ID
            username: Telegram username (optional)
        
        Returns:
            Dictionary with user data
        """
        try:
            async with self.get_session() as session:
                # Check if user exists
                result = await session.execute(
                    select(User).where(User.user_id == user_id)
                )
                user = result.scalar_one_or_none()
                
                if user:
                    # Update existing user
                    user.username = username
                    logger.info(f"User {user_id} updated in database")
                else:
                    # Create new user
                    user = User(
                        user_id=user_id,
                        username=username,
                        is_whitelisted=True
                    )
                    session.add(user)
                    logger.info(f"User {user_id} created in database")
                
                await session.flush()
                await session.refresh(user)
                return user.to_dict()
        except Exception as e:
            logger.error(f"Error creating user {user_id}: {e}")
            raise
    
    async def get_user(self, user_id: int) -> Optional[Dict]:
        """
        Get user data from database
        
        Args:
            user_id: Telegram user ID
        
        Returns:
            Dictionary with user data or None if not found
        """
        try:
            async with self.get_session() as session:
                result = await session.execute(
                    select(User).where(User.user_id == user_id)
                )
                user = result.scalar_one_or_none()
                
                if user:
                    return user.to_dict()
                return None
        except Exception as e:
            logger.error(f"Error getting user {user_id}: {e}")
            raise
    
    async def update_conversation_id(self, user_id: int, conversation_id: Optional[str]) -> bool:
        """
        Update user's conversation ID
        
        Args:
            user_id: Telegram user ID
            conversation_id: ASK71 conversation ID (None to clear)
        
        Returns:
            True if successful
        """
        try:
            async with self.get_session() as session:
                result = await session.execute(
                    select(User).where(User.user_id == user_id)
                )
                user = result.scalar_one_or_none()
                
                if user:
                    user.conversation_id = conversation_id
                    logger.info(f"Updated conversation_id for user {user_id}")
                    return True
                else:
                    logger.warning(f"User {user_id} not found for conversation_id update")
                    return False
        except Exception as e:
            logger.error(f"Error updating conversation_id for user {user_id}: {e}")
            raise
    
    async def check_whitelist(self, user_id: int) -> bool:
        """
        Check if user is whitelisted
        
        Args:
            user_id: Telegram user ID
        
        Returns:
            True if whitelisted, False otherwise
        """
        try:
            async with self.get_session() as session:
                result = await session.execute(
                    select(User.is_whitelisted).where(User.user_id == user_id)
                )
                is_whitelisted = result.scalar_one_or_none()
                
                if is_whitelisted is not None:
                    return is_whitelisted
                return False
        except Exception as e:
            logger.error(f"Error checking whitelist for user {user_id}: {e}")
            raise
    
    async def whitelist_user(self, user_id: int) -> bool:
        """
        Whitelist a user (for admin use)
        
        Args:
            user_id: Telegram user ID
        
        Returns:
            True if successful
        """
        try:
            async with self.get_session() as session:
                result = await session.execute(
                    select(User).where(User.user_id == user_id)
                )
                user = result.scalar_one_or_none()
                
                if user:
                    user.is_whitelisted = True
                    logger.info(f"User {user_id} whitelisted")
                    return True
                else:
                    logger.warning(f"User {user_id} not found for whitelisting")
                    return False
        except Exception as e:
            logger.error(f"Error whitelisting user {user_id}: {e}")
            raise
    
    async def get_all_users(self, whitelisted_only: bool = False) -> List[Dict]:
        """
        Get all users from database
        
        Args:
            whitelisted_only: If True, return only whitelisted users
        
        Returns:
            List of user dictionaries
        """
        try:
            async with self.get_session() as session:
                query = select(User).order_by(User.created_at.desc())
                
                if whitelisted_only:
                    query = query.where(User.is_whitelisted == True)
                
                result = await session.execute(query)
                users = result.scalars().all()
                
                return [user.to_dict() for user in users]
        except Exception as e:
            logger.error(f"Error getting all users: {e}")
            raise

    async def create_message(self, conversation_id: str, message_id: str, user_id: int) -> bool:
        """
        Create a new message in the database
        
        Args:
            conversation_id: ASK71 conversation ID
            message_id: ASK71 message ID
            user_id: Telegram user ID
        """
        try:
            async with self.get_session() as session:
                message = Message(
                    conversation_id=conversation_id,
                    message_id=message_id,
                    user_id=user_id
                )
                session.add(message)
                await session.commit()
                return True
        except Exception as e:
            logger.error(f"Error creating message: {e}")
            raise