from datetime import datetime, date, time
from typing import Optional, List
from enum import Enum as PyEnum
from app.database.connection import engine
from sqlalchemy.orm import Mapped, mapped_column, relationship, DeclarativeBase
from sqlalchemy import BigInteger, ForeignKey, DateTime, String, Integer, Boolean, Float, Text, Enum, Date, Time, CheckConstraint, Index
from sqlalchemy.ext.asyncio import AsyncAttrs


class Base(AsyncAttrs, DeclarativeBase):
    pass


class PriorityType(PyEnum):
    HARD = "HARD"
    NORMAL = "NORMAL"
    EASY = "EASY"


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "timezone IS NULL OR (timezone >= -12 AND timezone <= 14)", 
            name="check_timezone_range"
        ),
        Index("idx_users_tg_id", "tg_id", unique=True)
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    birth_date: Mapped[date] = mapped_column(Date)
    timezone: Mapped[int] = mapped_column(Integer)
    
    tasks: Mapped[List["Task"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Task(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(64))
    note: Mapped[Optional[str]] = mapped_column(Text)
    priority: Mapped[PriorityType] = mapped_column(Enum(PriorityType))
    repeat_days: Mapped[Optional[int]] = mapped_column(Integer)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    completed_date: Mapped[Optional[date]] = mapped_column(Date)
    
    user: Mapped["User"] = relationship(back_populates="tasks")


async def create_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def drop_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)