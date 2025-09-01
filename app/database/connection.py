from dotenv import load_dotenv
import os
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

load_dotenv()


engine = create_async_engine(url=os.getenv("DATABASE"), echo=True)


async_session = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    autoflush=False
)