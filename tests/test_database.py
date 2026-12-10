from app.activity import get_session_factory
from app.core.database import SessionLocal, get_db


def test_get_db_yields_a_session_and_closes_it():
    generator = get_db()
    session = next(generator)
    assert session.is_active
    generator.close()  # runs the cleanup code in the finally block


def test_the_default_session_factory_is_the_real_one():
    assert get_session_factory() is SessionLocal
