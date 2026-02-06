"""
SQLAlchemy models for the Telegram bot database
"""
from datetime import datetime
from sqlalchemy import BigInteger, Boolean, String, DateTime, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    """Base class for all database models"""
    pass


class User(Base):
    """User model for storing Telegram user information"""
    
    __tablename__ = "users"
    
    # Primary key
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    
    # User information
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    conversation_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    
    # Access control
    is_whitelisted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    
    # Indexes
    __table_args__ = (
        Index('idx_users_whitelisted', 'is_whitelisted'),
    )
    
    def __repr__(self) -> str:
        return f"<User(user_id={self.user_id}, username={self.username}, is_whitelisted={self.is_whitelisted})>"
    
    def to_dict(self) -> dict:
        """Convert user to dictionary"""
        return {
            "user_id": self.user_id,
            "username": self.username,
            "conversation_id": self.conversation_id,
            "is_whitelisted": self.is_whitelisted,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

class Message(Base):
    """Message model for storing message information"""
    
    __tablename__ = "messages"
    
    # Primary key
    message_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    conversation_id: Mapped[str] = mapped_column(String(255),index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    
    def __repr__(self) -> str:
        return f"<Message(message_id={self.message_id}, conversation_id={self.conversation_id}, user_id={self.user_id})>"