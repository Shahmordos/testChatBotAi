from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncAttrs
from sqlalchemy.orm import DeclarativeBase, relationship
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from datetime import datetime

class Base(AsyncAttrs, DeclarativeBase):
    pass

class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, nullable=False)
    current_model = Column(String, default="meta-llama/llama-3.3-70b-instruct:free", nullable=False)
    access_granted = Column(Integer, default=0, nullable=False) 

    history = relationship("History", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"User(id={self.telegram_id}, model='{self.current_model}', access={self.access_granted})"

class History(Base):
    __tablename__ = 'history'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    model_used = Column(String, nullable=False)
    role = Column(String, nullable=False)
    content = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="history")

DB_URL = "sqlite+aiosqlite:///ai_bot.db"
async_engine = create_async_engine(DB_URL)
AsyncSessionLocal = async_sessionmaker(async_engine, expire_on_commit=False)

async def create_db_and_tables():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)