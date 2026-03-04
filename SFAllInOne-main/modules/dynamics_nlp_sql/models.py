"""
Database models for Dynamics NLP SQL module
"""

from modules.web_scanner.models import db
from datetime import datetime
import json


class DynamicsConnection(db.Model):
    """Model to store Dynamics 365 connection configurations"""
    __tablename__ = 'dynamics_connections'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    server = db.Column(db.String(200), nullable=False)
    database = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(100), nullable=True)
    connection_string = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<DynamicsConnection {self.name}>'


class QueryHistory(db.Model):
    """Model to store query history and results"""
    __tablename__ = 'dynamics_query_history'
    
    id = db.Column(db.Integer, primary_key=True)
    natural_query = db.Column(db.Text, nullable=False)
    generated_sql = db.Column(db.Text, nullable=False)
    execution_time = db.Column(db.Float, nullable=True)  # in seconds
    row_count = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(20), nullable=False, default='pending')  # pending, success, error
    error_message = db.Column(db.Text, nullable=True)
    user_session = db.Column(db.String(100), nullable=True)
    connection_id = db.Column(db.Integer, db.ForeignKey('dynamics_connections.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    connection = db.relationship('DynamicsConnection', backref='queries')
    
    def __repr__(self):
        return f'<QueryHistory {self.id}: {self.natural_query[:50]}...>'


class SchemaMapping(db.Model):
    """Model to store entity and field mappings for Dynamics 365"""
    __tablename__ = 'dynamics_schema_mappings'
    
    id = db.Column(db.Integer, primary_key=True)
    connection_id = db.Column(db.Integer, db.ForeignKey('dynamics_connections.id'), nullable=False)
    entity_type = db.Column(db.String(50), nullable=False)  # 'entity' or 'field'
    natural_name = db.Column(db.String(100), nullable=False)  # e.g., 'customers', 'customer_name'
    dynamics_name = db.Column(db.String(100), nullable=False)  # e.g., 'account', 'name'
    data_type = db.Column(db.String(50), nullable=True)  # for fields: string, int, datetime, etc.
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    connection = db.relationship('DynamicsConnection', backref='schema_mappings')
    
    def __repr__(self):
        return f'<SchemaMapping {self.natural_name} -> {self.dynamics_name}>'


class QueryCache(db.Model):
    """Model to cache frequently used queries and their results"""
    __tablename__ = 'dynamics_query_cache'
    
    id = db.Column(db.Integer, primary_key=True)
    query_hash = db.Column(db.String(64), nullable=False, unique=True)  # MD5 hash of the query
    natural_query = db.Column(db.Text, nullable=False)
    generated_sql = db.Column(db.Text, nullable=False)
    result_data = db.Column(db.Text, nullable=True)  # JSON serialized results
    hit_count = db.Column(db.Integer, default=1)
    last_accessed = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_result_data(self):
        """Deserialize result data from JSON"""
        if self.result_data:
            return json.loads(self.result_data)
        return None
    
    def set_result_data(self, data):
        """Serialize result data to JSON"""
        self.result_data = json.dumps(data, default=str)
    
    def __repr__(self):
        return f'<QueryCache {self.query_hash}: {self.hit_count} hits>'
