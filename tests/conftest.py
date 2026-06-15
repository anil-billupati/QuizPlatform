import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.base import Base
from app.db.session import get_db


# In-memory SQLite for testing
TEST_SQLALCHEMY_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="function")
async def test_db():
    """Create test database engine and session."""
    engine = create_async_engine(
        TEST_SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with AsyncSessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    yield AsyncSessionLocal

    await engine.dispose()


@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


@pytest.fixture
async def test_user(test_db):
    """Create test user."""
    from app.models.user import User
    from app.core.security import hash_password

    async with test_db() as session:
        user = User(
            email="test@example.com",
            hashed_password=hash_password("testpass123"),
            role="PARTICIPANT",
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


@pytest.fixture
async def test_admin(test_db):
    """Create test admin user."""
    from app.models.user import User
    from app.core.security import hash_password

    async with test_db() as session:
        admin = User(
            email="admin@example.com",
            hashed_password=hash_password("adminpass123"),
            role="ADMIN",
        )
        session.add(admin)
        await session.commit()
        await session.refresh(admin)
        return admin


@pytest.fixture
async def test_quiz(test_db, test_admin):
    """Create test quiz."""
    from app.models.quiz import Quiz

    async with test_db() as session:
        quiz = Quiz(
            title="Test Quiz",
            description="A test quiz",
            active=True,
            created_by_id=test_admin.id,
        )
        session.add(quiz)
        await session.commit()
        await session.refresh(quiz)
        return quiz
