import os
import logging
from typing import Optional, List, Dict, Any
import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import SimpleConnectionPool
from dotenv import load_dotenv

load_dotenv()

class DatabaseManager:
    """Manages PostgreSQL database connection and operations"""
    
    def __init__(self):
        self.database_url = os.getenv("DATABASE_URL")
        self.pool: Optional[SimpleConnectionPool] = None
        self._initialize_connection()
    
    def _initialize_connection(self) -> None:
        """Initialize the PostgreSQL connection pool"""
        if self.database_url:
            try:
                self.pool = SimpleConnectionPool(
                    minconn=1,
                    maxconn=10,
                    dsn=self.database_url
                )
                logging.info("✅ PostgreSQL connection pool initialized successfully")
                
                # Test the connection
                conn = self.pool.getconn()
                try:
                    with conn.cursor() as cur:
                        cur.execute("SELECT 1")
                    logging.info("✅ PostgreSQL connection test successful")
                finally:
                    self.pool.putconn(conn)
                    
            except Exception as e:
                logging.error(f"❌ PostgreSQL initialization failed: {str(e)}")
                self.pool = None
        else:
            logging.warning("❌ DATABASE_URL not found in environment variables")
    
    def get_connection(self):
        """Get a connection from the pool"""
        if self.pool:
            return self.pool.getconn()
        return None
    
    def return_connection(self, conn):
        """Return a connection to the pool"""
        if self.pool and conn:
            self.pool.putconn(conn)
    
    def is_connected(self) -> bool:
        """Check if database connection pool is available"""
        return self.pool is not None
    
    # Deep research memory operations
    def get_search_history(self) -> List[Dict[str, Any]]:
        """Get all previous search queries and country codes"""
        conn = None
        try:
            conn = self.get_connection()
            if not conn:
                return []
            
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute('SELECT "Query", "Country code" FROM "Deep research memorey"')
                results = cur.fetchall()
                return [dict(row) for row in results]
        except Exception as e:
            logging.error(f"Failed to get search history: {str(e)}")
            return []
        finally:
            if conn:
                self.return_connection(conn)
    
    def save_search_query(self, query: str, country_code: str) -> bool:
        """Save a new search query to prevent duplicates"""
        conn = None
        try:
            conn = self.get_connection()
            if not conn:
                return False
            
            with conn.cursor() as cur:
                cur.execute(
                    'INSERT INTO "Deep research memorey" ("Query", "Country code") VALUES (%s, %s)',
                    (query, country_code)
                )
                conn.commit()
            return True
        except Exception as e:
            logging.error(f"Failed to save search query: {str(e)}")
            if conn:
                conn.rollback()
            return False
        finally:
            if conn:
                self.return_connection(conn)
    
    # Deep research lead operations
    def check_lead_exists(self, linkedin_url: str) -> Optional[Dict[str, Any]]:
        """Check if a lead already exists in the database"""
        conn = None
        try:
            conn = self.get_connection()
            if not conn:
                return None
            
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    'SELECT * FROM "Deep research" WHERE "LinkedIn URL" = %s',
                    (linkedin_url,)
                )
                result = cur.fetchone()
                return dict(result) if result else None
        except Exception as e:
            logging.error(f"Failed to check lead existence: {str(e)}")
            return None
        finally:
            if conn:
                self.return_connection(conn)
    
    def save_lead(self, lead_data: Dict[str, Any]) -> bool:
        """Save a qualified lead to the database"""
        conn = None
        try:
            conn = self.get_connection()
            if not conn:
                return False
            
            with conn.cursor() as cur:
                cur.execute(
                    '''INSERT INTO "Deep research" 
                    ("Name", "Company", "Title", "Email", "LinkedIn URL", 
                     "Quality Score:", "Justification", "Personalization Notes:")
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)''',
                    (
                        lead_data.get('Name'),
                        lead_data.get('Company'),
                        lead_data.get('Title'),
                        lead_data.get('Email'),
                        lead_data.get('LinkedIn URL'),
                        lead_data.get('Quality Score'),
                        lead_data.get('Justification'),
                        lead_data.get('Personalization Notes')
                    )
                )
                conn.commit()
            logging.info(f"✅ Saved lead: {lead_data.get('Name')}")
            return True
        except Exception as e:
            logging.error(f"Failed to save lead: {str(e)}")
            if conn:
                conn.rollback()
            return False
        finally:
            if conn:
                self.return_connection(conn)
    
    def get_all_leads(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get all leads from the database"""
        conn = None
        try:
            conn = self.get_connection()
            if not conn:
                return []
            
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    'SELECT * FROM "Deep research" ORDER BY created_at DESC LIMIT %s',
                    (limit,)
                )
                results = cur.fetchall()
                return [dict(row) for row in results]
        except Exception as e:
            logging.error(f"Failed to get leads: {str(e)}")
            return []
        finally:
            if conn:
                self.return_connection(conn)
    
    def close(self):
        """Close all connections in the pool"""
        if self.pool:
            self.pool.closeall()
            logging.info("✅ PostgreSQL connection pool closed")

# Global instance
database_manager = DatabaseManager()
