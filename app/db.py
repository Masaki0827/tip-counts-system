import os
import logging
from decimal import Decimal

import psycopg2
from psycopg2 import Error
from psycopg2.errors import UniqueViolation
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure logging settings
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

# Create a logger instance for this module
logger = logging.getLogger(__name__)

def get_connection():
    """
    Establish and return a connection to the PostgreSQL database using credentials from environment variables.
    """
    conn = None
    try:
        conn = psycopg2.connect(
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME"),
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT")
        )
        logger.info("Database connection established successfully.")
        return conn
    except Error as e:
        logger.error(f"Error while connecting to PostgreSQL: {e}")
        if conn is not None:
            conn.close()
            logger.info("Database connection closed due to error.")
        return conn

def create_tables():
    """
    Migrate the legacy stuff names and create the required database tables.
    """
    conn = get_connection()
    if conn is None:
        logger.error("Failed to establish database connection. Cannot create tables.")
        return False

    try:
        cur = conn.cursor()
        cur.execute("""
        DO $$
        BEGIN
            IF to_regclass('public.staff') IS NULL
               AND to_regclass('public.stuff') IS NOT NULL THEN
                ALTER TABLE stuff RENAME TO staff;
            END IF;
        END
        $$;

        CREATE TABLE IF NOT EXISTS staff (
            id SERIAL PRIMARY KEY,
            name VARCHAR(255) UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'tips'
                  AND column_name = 'stuff_id'
            ) THEN
                ALTER TABLE tips RENAME COLUMN stuff_id TO staff_id;
            END IF;
        END
        $$;

        CREATE TABLE IF NOT EXISTS tips (
            id SERIAL PRIMARY KEY,
            staff_id INT NOT NULL
                REFERENCES staff(id)
                ON DELETE CASCADE,

            amount NUMERIC(10, 2) NOT NULL
                CHECK (amount > 0),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        ALTER TABLE tips
        ALTER COLUMN amount TYPE NUMERIC(10, 2)
        USING amount::NUMERIC(10, 2);
        """)
        conn.commit()
        logger.info("Database migration and table creation completed successfully.")
        return True
    except Error as e:
        conn.rollback()
        logger.error(f"Error while migrating or creating tables: {e}")
        return False
    finally:
        if conn is not None:
            conn.close()
            logger.info("Database connection closed after table creation.")

def add_staff(name):
    """
    Add a new entry to the 'staff' table in the PostgreSQL database.
    """
    name = name.strip()

    conn = get_connection()
    if conn is None:
        logger.error("Failed to establish database connection. Cannot add staff.")
        return {
            "success": False,
            "error": "connection_failed",
            "staff_id": None,
        }

    try:
        cur = conn.cursor()
        sql = "INSERT INTO staff (name) VALUES (%s) RETURNING id;"

        cur.execute(sql, (name,))
        staff_id = cur.fetchone()[0]
        conn.commit()
        logger.info(f"Staff added successfully with ID: {staff_id}")
        return {
            "success": True,
            "error": None,
            "staff_id": staff_id,
        }
    except UniqueViolation:
        conn.rollback()
        logger.warning(f"Staff member '{name}' already exists.")
        return {
            "success": False,
            "error": "duplicate_name",
            "staff_id": None,
        }
    except Error as e:
        conn.rollback()
        logger.error(f"Error while adding staff: {e}")
        return {
            "success": False,
            "error": "database_error",
            "staff_id": None,
        }
    finally:
        if conn is not None:
            conn.close()
            logger.info("Database connection closed after adding staff.")

def add_tip_by_name(name, amount):
    """
    Add a tip for a staff member using their name instead of ID.
    """
    conn = get_connection()
    if conn is None:
        logger.error("Database connection failed. Cannot add tip.")
        return None

    try:
        cur = conn.cursor()
        
        # 1. Search for the staff ID by name (SELECT)
        sql = """
            SELECT id
            FROM staff
            WHERE name = %s;
        """
        cur.execute(sql, (name,))
        result = cur.fetchone()
        
        if result is None:
            logger.error(f"Staff member with name '{name}' does not exist.")
            return None
            
        staff_id = result[0]
        amount_usd = Decimal(str(amount)).quantize(Decimal("0.01"))

        # 2. Insert tip into tips table (INSERT)
        sql = "INSERT INTO tips (staff_id, amount) VALUES (%s, %s) RETURNING id;"
        cur.execute(sql, (staff_id, amount_usd))
        new_id = cur.fetchone()[0]  # [0] is used to get the first element of the tuple returned by fetchone()
        
        conn.commit()
        logger.info(f"Successfully added tip: ${amount_usd} USD for {name} (Tip ID: {new_id})")
        return new_id
        
    except Error as e:
        conn.rollback()
        logger.error(f"Error while adding tip by name: {e}")
        return None
        
    finally:
        if conn is not None:
            conn.close()

def get_staff_tip_totals():
    """
    Retrieve the total tips for each staff member from the database.
    Returns a list of tuples containing (name, total_tips).
    """

    conn = get_connection()
    if conn is None:
        logger.error("Database connection failed. Cannot retrieve tip totals.")
        return None

    try:
        cur = conn.cursor()
        sql = """
            SELECT s.name, COALESCE(SUM(t.amount), 0) AS total_tips
            FROM staff s
            LEFT JOIN tips t ON s.id = t.staff_id
            GROUP BY s.name
            ORDER BY total_tips DESC;
        """
        cur.execute(sql)
        results = cur.fetchall()
        logger.info("Successfully retrieved tip totals.")
        return results
    except Error as e:
        logger.error(f"Error while retrieving tip totals: {e}")
        return None
    finally:
        if conn is not None:
            conn.close()

def update_tip_amount(name, new_amount):
    """
    Update the latest tip amount for a specific staff member by name.
    """
    conn = get_connection()
    if conn is None:
        logger.error("Database connection failed. Cannot update tip amount.")
        return None

    try:
        cur = conn.cursor()
        # 1. Search for the latest tip ID for the staff member (SELECT)
        sql_select = """
            SELECT t.id 
            FROM tips t
            JOIN staff s ON t.staff_id = s.id
            WHERE s.name = %s
            ORDER BY t.created_at DESC, t.id DESC
            LIMIT 1;
        """
        cur.execute(sql_select, (name,))
        result = cur.fetchone()
        
        if result is None:
            logger.error(f"No tip history found for '{name}'.")
            return None
            
        latest_tip_id = result[0]

        # 2. Update tip in tips table (UPDATE)
        sql_update = """
            UPDATE tips 
            SET amount = %s 
            WHERE id = %s;
        """
        amount_usd = Decimal(str(new_amount)).quantize(Decimal("0.01"))
        cur.execute(sql_update, (amount_usd, latest_tip_id))
        conn.commit()
        
        logger.info(f"Successfully updated the latest tip for {name} to ${amount_usd} USD (Tip ID: {latest_tip_id}).")
        return True

    except Error as e:
        conn.rollback()
        logger.error(f"Error while updating tip for {name}: {e}")
        return False

    finally:
        if conn is not None:
            conn.close()


def get_all_staff():
    """
    Retrieve all staff names from the database as a list.
    """
    conn = get_connection()
    if conn is None:
        return []

    try:
        cur = conn.cursor()
        sql = """SELECT name
                 FROM staff
                 ORDER BY name ASC;
        """
        cur.execute(sql)
        results = cur.fetchall()  #  [('Alice',), ('Bob',)]
        return [row[0] for row in results]

    except Error as e:
        logger.error(f"Error while fetching staff list: {e}")
        return []

    finally:
        if conn is not None:
            conn.close()


def get_staff_tip_summary(name):
    """
    Retrieve the number and total amount of tips associated with a staff member.
    Returns a tuple containing (tip_count, total_amount).
    """
    conn = get_connection()
    if conn is None:
        logger.error("Database connection failed. Cannot retrieve tip summary.")
        return None

    try:
        cur = conn.cursor()
        sql = """
            SELECT COUNT(t.id), COALESCE(SUM(t.amount), 0)
            FROM staff s
            LEFT JOIN tips t ON s.id = t.staff_id
            WHERE s.name = %s
            GROUP BY s.id;
        """
        cur.execute(sql, (name,))
        result = cur.fetchone()

        if result is None:
            logger.error(f"Staff member with name '{name}' does not exist.")
            return None

        return result

    except Error as e:
        logger.error(f"Error while retrieving tip summary for '{name}': {e}")
        return None

    finally:
        if conn is not None:
            conn.close()


def delete_staff(name):
    """
    Delete a staff member and their associated tips from the database by name.
    """
    conn = get_connection()
    if conn is None:
        logger.error("Database connection failed. Cannot update tip amount.")
        return None

    try:
        cur = conn.cursor()

        # Delete the staff member. Associated tips are deleted via ON DELETE CASCADE.
        sql_delete = """
            DELETE 
            FROM staff
            WHERE name = %s
            RETURNING id;
        """
        cur.execute(sql_delete, (name,))
        result = cur.fetchone()
        if result is None:
            logger.error(f"Staff member with name '{name}' does not exist.")
            return False

        conn.commit()
        logger.info(f"Successfully deleted staff member '{name}' (ID: {result[0]}) and their associated tips.")
        return True
    
    except Error as e:
        conn.rollback()
        logger.error(f"Error while deleting staff member '{name}': {e}")
        return False
    finally:
        if conn is not None:
            conn.close()
