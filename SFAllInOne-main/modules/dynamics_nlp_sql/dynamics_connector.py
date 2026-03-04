"""
Microsoft Dynamics 365 Database Connector
Handles secure connections and query execution
"""

import pyodbc
import msal
import json
import time
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import logging
from .models import DynamicsConnection, QueryHistory
from modules.web_scanner.models import db


class DynamicsConnector:
    """Handles connections to Microsoft Dynamics 365 database"""
    
    def __init__(self, connection_id: Optional[int] = None):
        self.connection_id = connection_id
        self.connection_config = None
        self.connection = None
        self.logger = logging.getLogger(__name__)
        
        if connection_id:
            self._load_connection_config(connection_id)
    
    def _load_connection_config(self, connection_id: int):
        """Load connection configuration from database"""
        try:
            self.connection_config = DynamicsConnection.query.get(connection_id)
            if not self.connection_config:
                raise ValueError(f"Connection configuration not found for ID: {connection_id}")
            
            if not self.connection_config.is_active:
                raise ValueError(f"Connection configuration is inactive: {connection_id}")
                
        except Exception as e:
            self.logger.error(f"Failed to load connection config: {e}")
            raise
    
    def test_connection(self, connection_config: Dict = None) -> Tuple[bool, str]:
        """Test database connection"""
        try:
            if connection_config:
                # Test with provided config
                conn_str = self._build_connection_string(connection_config)
            else:
                # Test with loaded config
                if not self.connection_config:
                    return False, "No connection configuration available"
                conn_str = self.connection_config.connection_string
            
            # Attempt connection
            with pyodbc.connect(conn_str, timeout=10) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchone()
            
            return True, "Connection successful"
            
        except pyodbc.Error as e:
            error_msg = f"Database connection failed: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
        
        except Exception as e:
            error_msg = f"Unexpected error during connection test: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
    
    def connect(self) -> bool:
        """Establish database connection"""
        try:
            if not self.connection_config:
                raise ValueError("No connection configuration loaded")
            
            # Build connection string
            conn_str = self.connection_config.connection_string
            if not conn_str:
                conn_str = self._build_connection_string({
                    'server': self.connection_config.server,
                    'database': self.connection_config.database,
                    'username': self.connection_config.username
                })
            
            # Establish connection
            self.connection = pyodbc.connect(conn_str, timeout=30)
            self.connection.autocommit = True  # For read-only operations
            
            self.logger.info(f"Connected to Dynamics 365 database: {self.connection_config.name}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to connect to database: {str(e)}"
            self.logger.error(error_msg)
            raise ConnectionError(error_msg)
    
    def disconnect(self):
        """Close database connection"""
        if self.connection:
            try:
                self.connection.close()
                self.connection = None
                self.logger.info("Database connection closed")
            except Exception as e:
                self.logger.warning(f"Error closing connection: {e}")
    
    def execute_query(self, sql: str, natural_query: str = "", 
                     user_session: str = None) -> Tuple[List[Dict], Dict]:
        """Execute SQL query and return results with metadata"""
        
        if not self.connection:
            if not self.connect():
                raise ConnectionError("Could not establish database connection")
        
        start_time = time.time()
        query_history = None
        
        try:
            # Create query history record
            query_history = QueryHistory(
                natural_query=natural_query,
                generated_sql=sql,
                status='pending',
                user_session=user_session,
                connection_id=self.connection_id
            )
            db.session.add(query_history)
            db.session.commit()
            
            # Execute query
            cursor = self.connection.cursor()
            cursor.execute(sql)
            
            # Fetch results
            columns = [column[0] for column in cursor.description]
            rows = cursor.fetchall()
            
            # Convert to list of dictionaries
            results = []
            for row in rows:
                row_dict = {}
                for i, value in enumerate(row):
                    # Handle different data types
                    if isinstance(value, datetime):
                        row_dict[columns[i]] = value.isoformat()
                    elif value is None:
                        row_dict[columns[i]] = None
                    else:
                        row_dict[columns[i]] = str(value)
                results.append(row_dict)
            
            # Calculate execution time
            execution_time = time.time() - start_time
            
            # Update query history
            if query_history:
                query_history.execution_time = execution_time
                query_history.row_count = len(results)
                query_history.status = 'success'
                db.session.commit()
            
            # Prepare metadata
            metadata = {
                'execution_time': execution_time,
                'row_count': len(results),
                'columns': columns,
                'query_id': query_history.id if query_history else None,
                'timestamp': datetime.utcnow().isoformat()
            }
            
            self.logger.info(f"Query executed successfully: {len(results)} rows in {execution_time:.2f}s")
            return results, metadata
            
        except pyodbc.Error as e:
            error_msg = f"SQL execution error: {str(e)}"
            self.logger.error(error_msg)
            
            # Update query history with error
            if query_history:
                query_history.status = 'error'
                query_history.error_message = error_msg
                query_history.execution_time = time.time() - start_time
                db.session.commit()
            
            raise RuntimeError(error_msg)
            
        except Exception as e:
            error_msg = f"Unexpected error during query execution: {str(e)}"
            self.logger.error(error_msg)
            
            # Update query history with error
            if query_history:
                query_history.status = 'error'
                query_history.error_message = error_msg
                query_history.execution_time = time.time() - start_time
                db.session.commit()
            
            raise RuntimeError(error_msg)
    
    def execute_query_with_pagination(self, sql: str, page_size: int = 1000, 
                                    natural_query: str = "", 
                                    user_session: str = None) -> Tuple[List[Dict], Dict]:
        """Execute query with pagination for large result sets"""
        
        # Add pagination to SQL (SQL Server syntax)
        if 'ORDER BY' not in sql.upper():
            # Add default ordering for pagination
            sql += " ORDER BY (SELECT NULL)"
        
        # Add OFFSET and FETCH for pagination
        paginated_sql = f"{sql} OFFSET 0 ROWS FETCH NEXT {page_size} ROWS ONLY"
        
        return self.execute_query(paginated_sql, natural_query, user_session)
    
    def get_schema_info(self, entity_name: str = None) -> Dict[str, Any]:
        """Get schema information for entities"""
        
        if not self.connection:
            if not self.connect():
                raise ConnectionError("Could not establish database connection")
        
        try:
            cursor = self.connection.cursor()
            
            if entity_name:
                # Get columns for specific table
                cursor.execute("""
                    SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_DEFAULT
                    FROM INFORMATION_SCHEMA.COLUMNS
                    WHERE TABLE_NAME = ?
                    ORDER BY ORDINAL_POSITION
                """, entity_name)
                
                columns = cursor.fetchall()
                return {
                    'entity': entity_name,
                    'columns': [
                        {
                            'name': col[0],
                            'data_type': col[1],
                            'nullable': col[2] == 'YES',
                            'default': col[3]
                        }
                        for col in columns
                    ]
                }
            else:
                # Get all tables
                cursor.execute("""
                    SELECT TABLE_NAME, TABLE_TYPE
                    FROM INFORMATION_SCHEMA.TABLES
                    WHERE TABLE_TYPE = 'BASE TABLE'
                    AND TABLE_NAME NOT LIKE 'sys%'
                    ORDER BY TABLE_NAME
                """)
                
                tables = cursor.fetchall()
                return {
                    'entities': [
                        {
                            'name': table[0],
                            'type': table[1]
                        }
                        for table in tables
                    ]
                }
                
        except Exception as e:
            error_msg = f"Failed to retrieve schema information: {str(e)}"
            self.logger.error(error_msg)
            raise RuntimeError(error_msg)
    
    def _build_connection_string(self, config: Dict) -> str:
        """Build ODBC connection string"""
        
        # Basic SQL Server connection string
        conn_str_parts = [
            f"DRIVER={{ODBC Driver 17 for SQL Server}}",
            f"SERVER={config['server']}",
            f"DATABASE={config['database']}"
        ]
        
        # Add authentication
        if config.get('username'):
            conn_str_parts.extend([
                f"UID={config['username']}",
                f"PWD={config.get('password', '')}"
            ])
        else:
            # Use Windows Authentication
            conn_str_parts.append("Trusted_Connection=yes")
        
        # Add additional options
        conn_str_parts.extend([
            "Encrypt=yes",
            "TrustServerCertificate=no",
            "Connection Timeout=30"
        ])
        
        return ';'.join(conn_str_parts)
    
    def validate_sql_security(self, sql: str) -> Tuple[bool, List[str]]:
        """Validate SQL for security issues"""
        
        security_issues = []
        sql_lower = sql.lower()
        
        # Check for dangerous operations
        dangerous_operations = [
            'drop', 'delete', 'truncate', 'alter', 'create', 'insert', 'update',
            'exec', 'execute', 'sp_', 'xp_', 'bulk', 'openrowset', 'opendatasource'
        ]
        
        for operation in dangerous_operations:
            if f' {operation} ' in f' {sql_lower} ' or sql_lower.startswith(f'{operation} '):
                security_issues.append(f"Dangerous operation detected: {operation}")
        
        # Check for SQL injection patterns
        injection_patterns = [
            r';\s*--',  # Comment injection
            r'union\s+select',  # Union injection
            r'or\s+1\s*=\s*1',  # Always true condition
            r'and\s+1\s*=\s*1',  # Always true condition
            r"'\s*or\s*'",  # Quote injection
            r'--\s*\w',  # Comment with content
        ]
        
        import re
        for pattern in injection_patterns:
            if re.search(pattern, sql_lower):
                security_issues.append(f"Potential SQL injection pattern: {pattern}")
        
        # Only allow SELECT statements
        if not sql_lower.strip().startswith('select'):
            security_issues.append("Only SELECT statements are allowed")
        
        return len(security_issues) == 0, security_issues
    
    @staticmethod
    def create_connection_config(name: str, server: str, database: str, 
                               username: str = None, password: str = None) -> DynamicsConnection:
        """Create new connection configuration"""
        
        try:
            # Build connection string
            config = {
                'server': server,
                'database': database,
                'username': username,
                'password': password
            }
            
            connector = DynamicsConnector()
            conn_str = connector._build_connection_string(config)
            
            # Test connection before saving
            test_success, test_message = connector.test_connection(config)
            if not test_success:
                raise ValueError(f"Connection test failed: {test_message}")
            
            # Create configuration record
            connection_config = DynamicsConnection(
                name=name,
                server=server,
                database=database,
                username=username,
                connection_string=conn_str,
                is_active=True
            )
            
            db.session.add(connection_config)
            db.session.commit()
            
            return connection_config
            
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"Failed to create connection configuration: {str(e)}")
    
    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()
