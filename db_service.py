from sqlalchemy import select, update
from database import AsyncSessionLocal, User, History
from typing import List, Dict, Optional

async def get_or_create_user(telegram_id: int) -> User:
    async with AsyncSessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
        
        if user is None:
            user = User(telegram_id=telegram_id)
            session.add(user)
            await session.commit()
            await session.refresh(user)
        return user

async def set_user_model(telegram_id: int, model_name: str) -> None:
    async with AsyncSessionLocal() as session:
        await session.execute(
            update(User)
            .where(User.telegram_id == telegram_id)
            .values(current_model=model_name)
        )
        await session.commit()

async def get_user_current_model(telegram_id: int) -> Optional[str]:
    async with AsyncSessionLocal() as session:
        user = await session.scalar(select(User.current_model).where(User.telegram_id == telegram_id))
        return user

async def grant_access_db(telegram_id: int) -> None:
    async with AsyncSessionLocal() as session:
        await session.execute(
            update(User)
            .where(User.telegram_id == telegram_id)
            .values(access_granted=1)
        )
        await session.commit()

async def check_access_db(telegram_id: int) -> bool:
    async with AsyncSessionLocal() as session:
        access_status = await session.scalar(select(User.access_granted).where(User.telegram_id == telegram_id))
        return bool(access_status)

async def get_history_by_model(telegram_id: int, model_name: str, limit: int = 5) -> List[Dict]:
    async with AsyncSessionLocal() as session:
        user = await session.scalar(
            select(User)
            .where(User.telegram_id == telegram_id)
        )
        
        if user is None:
            return []
            
        history_records = await session.scalars(
            select(History)
            .where(History.user_id == user.id)
            .where(History.model_used == model_name)
            .order_by(History.timestamp.desc())
            .limit(limit * 2)
        )
        
        messages = [
            {"role": rec.role, "content": rec.content} 
            for rec in history_records.all()
        ]
        
        return messages[::-1]

async def add_message_db(telegram_id: int, model_name: str, role: str, content: str) -> None:
    async with AsyncSessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
        
        if user:
            new_message = History(
                user_id=user.id,
                model_used=model_name,
                role=role,
                content=content
            )
            session.add(new_message)
            await session.commit()