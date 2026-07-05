from sqlalchemy.ext.asyncio import AsyncSession

from tickethub.db.session import create_engine, create_session_maker


async def test_create_session_maker_returns_async_sessions() -> None:
    engine = create_engine("sqlite+aiosqlite:///:memory:")
    session_maker = create_session_maker(engine)

    async with session_maker() as session:
        assert isinstance(session, AsyncSession)

    await engine.dispose()
