SUPABASE_URL=https://lhrcxqrdmiefpzceffcl.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxocmN4cXJkbWllZnB6Y2VmZmNsIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MzY2NjAsImV4cCI6MjA3MTIxMjY2MH0.uAO4XP_c5WwU3sy6F13lKKXStlIxuVDlcFOtr6E-Am4

# For Supabase Postgres connection, you can find this in "Connect" (top middle of Supabase dashboard) -> Transaction pooler
DATABASE_URL=postgres://postgres:j7vHr3JL9Sg4iy7i@db.lhrcxqrdmiefpzceffcl.supabase.co:6543/postgres

----

import os
import logging
from typing import Optional
from supabase import create_client, Client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class SupabaseManager:
    """
    Manages Supabase client connection and operations
    """
    
    def _init_(self):
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_key = os.getenv("SUPABASE_KEY")
        self.client: Optional[Client] = None
        self._initialize_client()
    
    def _initialize_client(self) -> None:
        """Initialize the Supabase client with extended timeout settings"""
        logging.info(f"SUPABASE_URL loaded: {self.supabase_url is not None}")
        logging.info(f"SUPABASE_KEY loaded: {self.supabase_key is not None}")
        
        if self.supabase_url:
            logging.info(f"SUPABASE_URL: {self.supabase_url}")
        
        if self.supabase_url and self.supabase_key:
            try:
                # Create client with extended timeout for large batch operations
                # Note: Supabase client options format may vary by version
                try:
                    # Try with options parameter (newer versions)
                    options = {
                        "timeout": 120,  # 2 minutes timeout instead of default
                    }
                    self.client = create_client(
                        self.supabase_url, 
                        self.supabase_key,
                        options=options
                    )
                except Exception as options_error:
                    # Fallback to basic client creation
                    logging.warning(f"Options parameter failed, using basic client: {str(options_error)}")
                    self.client = create_client(self.supabase_url, self.supabase_key)
                logging.info("✅ Supabase client initialized successfully with extended timeout")
                
                # Test the connection immediately with master_opportunities table
                test_response = self.client.table("master_opportunities").select("id").limit(1).execute()
                logging.info("✅ Supabase connection test successful")
                
            except Exception as e:
                logging.error(f"❌ Supabase initialization failed: {str(e)}")
                # Fallback to basic client initialization
                try:
                    self.client = create_client(self.supabase_url, self.supabase_key)
                    logging.info("✅ Supabase client initialized with basic settings")
                except Exception as fallback_error:
                    logging.error(f"❌ Fallback Supabase initialization failed: {str(fallback_error)}")
                    self.client = None
        else:
            logging.warning("❌ Supabase credentials not found in environment variables")
            logging.warning(f"SUPABASE_URL present: {bool(self.supabase_url)}")
            logging.warning(f"SUPABASE_KEY present: {bool(self.supabase_key)}")
    
    def get_client(self) -> Optional[Client]:
        """Get the Supabase client instance"""
        return self.client
    
    def is_connected(self) -> bool:
        """Check if Supabase client is connected"""
        return self.client is not None
    
    def reconnect(self) -> bool:
        """Attempt to reconnect to Supabase with extended timeout settings and health check"""
        if self.supabase_url and self.supabase_key:
            try:
                # Force close existing connection
                self.client = None
                
                # Try with extended timeout first
                options = {
                    "timeout": 120,  # 2 minutes timeout
                    "retry": {
                        "max_retries": 3,
                        "retry_delay": 1
                    }
                }
                
                self.client = create_client(
                    self.supabase_url, 
                    self.supabase_key,
                    options=options
                )
                
                # Test the new connection immediately
                test_response = self.client.table("master_opportunities").select("id").limit(1).execute()
                
                logging.info("✅ Supabase client reconnected successfully with extended timeout")
                return True
                
            except Exception as e:
                logging.error(f"❌ Failed to reconnect to Supabase with extended timeout: {str(e)}")
                # Fallback to basic reconnection
                try:
                    self.client = create_client(self.supabase_url, self.supabase_key)
                    
                    # Test the basic connection
                    test_response = self.client.table("master_opportunities").select("id").limit(1).execute()
                    
                    logging.info("✅ Supabase client reconnected with basic settings")
                    return True
                    
                except Exception as fallback_error:
                    logging.error(f"❌ Failed to reconnect to Supabase: {str(fallback_error)}")
                    self.client = None
                    return False
        return False
    
    def health_check(self) -> bool:
        """Perform a quick health check on the current connection"""
        if not self.client:
            return False
        
        try:
            # Quick test query using master_opportunities table
            response = self.client.table("master_opportunities").select("id").limit(1).execute()
            return True
        except Exception as e:
            logging.warning(f"Health check failed: {str(e)}")
            return False
    
    def ensure_connection(self) -> bool:
        """Ensure we have a working connection, reconnect if needed"""
        if not self.client or not self.health_check():
            logging.info("Connection lost or unhealthy, attempting to reconnect...")
            return self.reconnect()
        return True
    
    def test_connection(self) -> dict:
        """Test the Supabase connection and return status"""
        if not self.client:
            # Try to reconnect
            if not self.reconnect():
                return {
                    "status": "error",
                    "message": "Supabase client not initialized",
                    "debug": {
                        "supabase_url_present": bool(self.supabase_url),
                        "supabase_key_present": bool(self.supabase_key),
                        "supabase_url_value": self.supabase_url,
                        "reconnect_attempted": True
                    }
                }
        
        try:
            # Try to test connection with master_opportunities table
            logging.info("Attempting to test Supabase connection...")
            response = self.client.table("master_opportunities").select("*").limit(5).execute()
            logging.info(f"Connection test successful. Data: {response.data}")
            
            return {
                "status": "success",
                "message": "Supabase connection working",
                "existing_records": len(response.data) if response.data else 0,
                "sample_data": response.data[:2] if response.data else [],
                "table_accessible": True
            }
        except Exception as e:
            logging.error(f"Supabase test failed: {str(e)}")
            return {
                "status": "error", 
                "message": f"Supabase connection failed: {str(e)}",
                "table_accessible": False
            }

# Global instance
supabase_manager = SupabaseManager()