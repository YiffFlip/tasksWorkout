import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, date, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, and_, or_, func
from sqlalchemy.orm import selectinload, joinedload
from app.database.connection import async_session
from app.database.models import User, Task, PriorityType


logger = logging.getLogger(__name__)

async def get_user(tg_id: int, session: AsyncSession = None) -> Optional[User]:
    local_session = None
    try:
        if session is None:
            local_session = async_session()
            session = await local_session.__aenter__()
        
        return await session.scalar(select(User).where(User.tg_id == tg_id))
    except Exception as e:
        logger.error(f"Error getting user with tg_id={tg_id}: {e}")
        return None
    finally:
        if local_session is not None:
            await local_session.__aexit__(None, None, None)

async def get_user_by_id(user_id: int, session: AsyncSession = None) -> Optional[User]:
    local_session = None
    try:
        if session is None:
            local_session = async_session()
            session = await local_session.__aenter__()
        
        return await session.scalar(select(User).where(User.id == user_id))
    except Exception as e:
        logger.error(f"Error getting user by id: {e}")
        return None
    finally:
        if local_session is not None:
            await local_session.__aexit__(None, None, None)

async def get_tasks(tg_id: int, session: AsyncSession = None) -> List[Task]:
    local_session = None
    try:
        if session is None:
            local_session = async_session()
            session = await local_session.__aenter__()
        
        user = await get_user(tg_id, session)
        if not user:
            return []
        
        result = await session.scalars(select(Task).where(Task.user_id == user.id))
        return result.all()
    except Exception as e:
        logger.error(f"Error getting tasks for tg_id={tg_id}: {e}")
        return []
    finally:
        if local_session is not None:
            await local_session.__aexit__(None, None, None)

async def get_task_by_id(task_id: int, session: AsyncSession = None) -> Optional[Task]:
    local_session = None
    try:
        if session is None:
            local_session = async_session()
            session = await local_session.__aenter__()
        
        result = await session.execute(select(Task).where(Task.id == task_id))
        return result.scalar_one_or_none()
    except Exception as e:
        logger.error(f"Error getting task id={task_id}: {e}")
        return None
    finally:
        if local_session is not None:
            await local_session.__aexit__(None, None, None)

async def create_user(
    tg_id: int,
    timezone: int,
    birth_date: date,
    session: AsyncSession = None,
    **kwargs
) -> Optional[User]:
    local_session = None
    try:
        if session is None:
            local_session = async_session()
            session = await local_session.__aenter__()
        
        user = User(
            tg_id=tg_id,
            timezone=timezone,
            birth_date=birth_date,
            **kwargs
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user
    except Exception as e:
        await session.rollback()
        logger.error(f"Error creating user tg_id={tg_id}: {e}")
        return None
    finally:
        if local_session is not None:
            await local_session.__aexit__(None, None, None)


async def create_task(
    tg_id: int,
    title: str,
    priority: PriorityType,
    start_date: date,
    end_date: date,
    session: AsyncSession = None,
    **kwargs
) -> Optional[Task]:
    local_session = None
    try:
        if session is None:
            local_session = async_session()
            session = await local_session.__aenter__()
        
        user = await get_user(tg_id, session)
        if not user:
            return None
        
        task = Task(
            user_id=user.id,
            title=title,
            priority=priority,
            start_date=start_date,
            end_date=end_date,
            **{k: v for k, v in kwargs.items() if v is not None}
        )
        
        session.add(task)
        await session.commit()
        await session.refresh(task)
        return task
        
    except Exception as e:
        if session:
            await session.rollback()
        logger.error(f"Error creating task for tg_id={tg_id}: {e}")
        return None
    finally:
        if local_session is not None:
            await local_session.__aexit__(None, None, None)

async def update_user(
    tg_id: int,
    session: AsyncSession = None,
    **kwargs
) -> bool:
    local_session = None
    try:
        if session is None:
            local_session = async_session()
            session = await local_session.__aenter__()
        
        result = await session.execute(
            update(User)
            .where(User.tg_id == tg_id)
            .values(**kwargs)
        )
        await session.commit()
        return result.rowcount > 0
    except Exception as e:
        await session.rollback()
        logger.error(f"Error updating user tg_id={tg_id}: {e}")
        return False
    finally:
        if local_session is not None:
            await local_session.__aexit__(None, None, None)

async def update_task(
    task_id: int,
    values: Dict[str, Any]= None,
    session: AsyncSession = None,
    **kwargs
) -> bool:
    local_session = None
    try:
        if session is None:
            local_session = async_session()
            session = await local_session.__aenter__()
        
        result = await session.execute(
            update(Task)
            .where(Task.id == task_id)
            .values(**kwargs)
            .values(values)
        )
        await session.commit()
        return result.rowcount > 0
    except Exception as e:
        await session.rollback()
        logger.error(f"Error updating task id={task_id}: {e}")
        return False
    finally:
        if local_session is not None:
            await local_session.__aexit__(None, None, None)

async def delete_task(task_id: int, session: AsyncSession = None) -> bool:
    local_session = None
    try:
        if session is None:
            local_session = async_session()
            session = await local_session.__aenter__()
        
        result = await session.execute(
            delete(Task)
            .where(Task.id == task_id)
        )
        await session.commit()
        return result.rowcount > 0
    except Exception as e:
        await session.rollback()
        logger.error(f"Error deleting task id={task_id}: {e}")
        return False
    finally:
        if local_session is not None:
            await local_session.__aexit__(None, None, None)
