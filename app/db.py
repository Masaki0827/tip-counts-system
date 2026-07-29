import os
import logging
import psycopg2
from psycopg2 import Error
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
    Create necessary tables in the PostgreSQL database.
    """
    conn = get_connection()
    if conn is None:
        logger.error("Failed to establish database connection. Cannot create tables.")
        return

    try:
        cur = conn.cursor() # cursor is used to execute SQL commands
        # Stuff table creation SQL commands here
        cur.execute("""
        CREATE TABLE IF NOT EXISTS stuff (
            id SERIAL PRIMARY KEY,
            name VARCHAR(255) UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS tips (
            id SERIAL PRIMARY KEY,
            stuff_id INT REFERENCES stuff(id) ON DELETE CASCADE,
            amount INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)
        conn.commit()
        logger.info("Tables created successfully.")
    except Error as e:
        logger.error(f"Error while creating tables: {e}")
    finally:
        if conn is not None:
            conn.close()
            logger.info("Database connection closed after table creation.")

def add_stuff(name):
    """
    Add a new entry to the 'stuff' table in the PostgreSQL database.
    """

    conn = get_connection()
    if conn is None:
        logger.error("Failed to establish database connection. Cannot add stuff.")
        return

    try:
        cur = conn.cursor()
        sql = "INSERT INTO stuff (name) VALUES (%s) RETURNING id;"

        cur.execute(sql, (name,))
        stuff_id = cur.fetchone()[0] # Return tuple, so we take the first element
        conn.commit()
        logger.info(f"Stuff added successfully with ID: {stuff_id}")
        return stuff_id
    except Error as e:
        logger.error(f"Error while adding stuff: {e}")
    finally:
        if conn is not None:
            conn.close()
            logger.info("Database connection closed after adding stuff.")

def add_tip_by_name(name, amount):
    """
    Add a tip for a stuff member using their name instead of ID.
    """
    conn = get_connection()
    if conn is None:
        logger.error("Database connection failed. Cannot add tip.")
        return None

    try:
        cur = conn.cursor()
        
        # 1. Search id of stuff by name (SELECT)
        sql = """
            SELECT id
            FROM stuff
            WHERE name = %s;
        """
        cur.execute(sql, (name,))
        result = cur.fetchone()
        
        if result is None:
            logger.error(f"Stuff with name '{name}' does not exist.")
            return None
            
        stuff_id = result[0] 

        # 2. Insert tip into tips table (INSERT)
        sql = "INSERT INTO tips (stuff_id, amount) VALUES (%s, %s) RETURNING id;"
        cur.execute(sql, (stuff_id, amount))
        new_id = cur.fetchone()[0]  # [0] is used to get the first element of the tuple returned by fetchone()
        
        conn.commit()
        logger.info(f"Successfully added tip: {amount} yen for {name} (Tip ID: {new_id})")
        return new_id
        
    except Error as e:
        logger.error(f"Error while adding tip by name: {e}")
        return None
        
    finally:
        if conn is not None:
            conn.close()

def get_stuff_tip_totals():
    """
    Retrieve the total tips for each stuff member from the database.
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
            FROM stuff s
            LEFT JOIN tips t ON s.id = t.stuff_id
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
    Update the tip amount for a specific stuff member by name.
    """
    conn = get_connection()
    if conn is None:
        logger.error("Database connection failed. Cannot update tip amount.")
        return None

    try:
        cur = conn.cursor()
        # 1. Search id of stuff by name (SELECT)
        sql_select = """
            SELECT t.id 
            FROM tips t
            JOIN stuff s ON t.stuff_id = s.id
            WHERE s.name = %s
            ORDER BY t.created_at DESC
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
        cur.execute(sql_update, (new_amount, latest_tip_id))
        conn.commit()
        
        logger.info(f"Successfully updated the latest tip for {name} to {new_amount} yen (Tip ID: {latest_tip_id}).")
        return True

    except Error as e:
        logger.error(f"Error while updating tip for {name}: {e}")
        return False

    finally:
        if conn is not None:
            conn.close()


def get_all_stuff():
    """
    Retrieve all stuff names from the database as a list.
    """
    conn = get_connection()
    if conn is None:
        return []

    try:
        cur = conn.cursor()
        spl = """SELECT name 
                 FROM stuff 
                 ORDER BY name ASC;
        """
        cur.execute(spl)
        results = cur.fetchall()  #  [('Alice',), ('Bob',)]
        return [row[0] for row in results]

    except Error as e:
        logger.error(f"Error while fetching stuff list: {e}")
        return []

    finally:
        if conn is not None:
            conn.close()


def get_stuff_tip_summary(name):
    """
    Retrieve the number and total amount of tips associated with a stuff member.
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
            FROM stuff s
            LEFT JOIN tips t ON s.id = t.stuff_id
            WHERE s.name = %s
            GROUP BY s.id;
        """
        cur.execute(sql, (name,))
        result = cur.fetchone()

        if result is None:
            logger.error(f"Stuff with name '{name}' does not exist.")
            return None

        return result

    except Error as e:
        logger.error(f"Error while retrieving tip summary for '{name}': {e}")
        return None

    finally:
        if conn is not None:
            conn.close()


def delete_stuff(name):
    """
    Delete a stuff member and their associated tips from the database by name.
    """
    conn = get_connection()
    if conn is None:
        logger.error("Database connection failed. Cannot update tip amount.")
        return None

    try:
        cur = conn.cursor()

        # 1. Delete stuff and associated tips (DELETE)
        sql_delete = """
            DELETE 
            FROM stuff
            WHERE name = %s
            RETURNING id;
        """
        cur.execute(sql_delete, (name,))
        result = cur.fetchone()
        if result is None:
            logger.error(f"Stuff with name '{name}' does not exist.")
            return False

        conn.commit()
        logger.info(f"Successfully deleted stuff '{name}' (ID: {result[0]}) and their associated tips.")
        return True
    
    except Error as e:
        logger.error(f"Error while deleting stuff '{name}': {e}")
        return False
    finally:
        if conn is not None:
            conn.close()

