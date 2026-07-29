from unittest.mock import patch

from psycopg2 import Error
from psycopg2.errors import UniqueViolation

from app import db


def test_create_tables_returns_true_and_commits(
    mock_connection,
    mock_cursor,
):
    with patch.object(db, "get_connection", return_value=mock_connection):
        result = db.create_tables()

    assert result is True
    mock_cursor.execute.assert_called_once()
    mock_connection.commit.assert_called_once()
    mock_connection.rollback.assert_not_called()
    mock_connection.close.assert_called_once()


def test_create_tables_rolls_back_on_database_error(
    mock_connection,
    mock_cursor,
):
    mock_cursor.execute.side_effect = Error("migration failed")

    with patch.object(db, "get_connection", return_value=mock_connection):
        result = db.create_tables()

    assert result is False
    mock_connection.commit.assert_not_called()
    mock_connection.rollback.assert_called_once()
    mock_connection.close.assert_called_once()


def test_create_tables_returns_false_when_connection_fails():
    with patch.object(db, "get_connection", return_value=None):
        result = db.create_tables()

    assert result is False


def test_add_staff_returns_staff_id_and_strips_name(
    mock_connection,
    mock_cursor,
):
    mock_cursor.fetchone.return_value = (42,)

    with patch.object(db, "get_connection", return_value=mock_connection):
        result = db.add_staff("  Alice  ")

    assert result == {
        "success": True,
        "error": None,
        "staff_id": 42,
    }
    mock_cursor.execute.assert_called_once_with(
        "INSERT INTO staff (name) VALUES (%s) RETURNING id;",
        ("Alice",),
    )
    mock_connection.commit.assert_called_once()
    mock_connection.rollback.assert_not_called()
    mock_connection.close.assert_called_once()


def test_add_staff_returns_duplicate_name_and_rolls_back(
    mock_connection,
    mock_cursor,
):
    mock_cursor.execute.side_effect = UniqueViolation()

    with patch.object(db, "get_connection", return_value=mock_connection):
        result = db.add_staff("Alice")

    assert result == {
        "success": False,
        "error": "duplicate_name",
        "staff_id": None,
    }
    mock_connection.commit.assert_not_called()
    mock_connection.rollback.assert_called_once()
    mock_connection.close.assert_called_once()


def test_add_staff_returns_connection_failed():
    with patch.object(db, "get_connection", return_value=None):
        result = db.add_staff("Alice")

    assert result == {
        "success": False,
        "error": "connection_failed",
        "staff_id": None,
    }


def test_add_staff_returns_database_error_and_rolls_back(
    mock_connection,
    mock_cursor,
):
    mock_cursor.execute.side_effect = Error("insert failed")

    with patch.object(db, "get_connection", return_value=mock_connection):
        result = db.add_staff("Alice")

    assert result == {
        "success": False,
        "error": "database_error",
        "staff_id": None,
    }
    mock_connection.commit.assert_not_called()
    mock_connection.rollback.assert_called_once()
    mock_connection.close.assert_called_once()
