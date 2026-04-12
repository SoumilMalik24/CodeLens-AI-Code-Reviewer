from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy import MetaData
import ssl
from core.config import settings

DATABASE_URL = (
    settings.DATABASE_URL
    .replace("postgresql://", "postgresql+asyncpg://")
    .replace("?sslmode=require", "")
    .replace("&channel_binding=require", "")
    .replace("?channel_binding=require", "")
)

naming_convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=naming_convention)

# FIX: Set ssl_context.verify_mode to ssl.CERT_REQUIRED and provide a valid CA certificate to prevent man-in-the-middle attacks.
ssl_context = ssl.create_default_context()
ssl_context.check_hostname = True
ssl_context.verify_mode = ssl.CERT_REQUIRED
# Assuming 'settings.CA_CERT_PATH' is the path to the CA certificate
ssl_context.load_verify_locations(cafile=settings.CA_CERT_PATH)

# FIX: Set echo to False in production environments to avoid performance issues due to excessive logging.
engine = create_async_engine(
    DATABASE_URL,
    echo=False,  # Change this to True only for debugging purposes
    connect_args={"ssl": ssl_context}
)

AsyncSessionLocal = sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            # FIX: Log the exception details to aid in debugging.
            # Assuming 'logger' is a configured logger instance
            logger.error("An error occurred during the database session: %s", e)
            raise