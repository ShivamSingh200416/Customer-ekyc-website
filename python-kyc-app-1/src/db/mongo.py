from pymongo import MongoClient
from bson import ObjectId
import os

_mongo_client = None
_mongo_db = None

def get_database():
    """Get or create MongoDB database connection"""
    global _mongo_client, _mongo_db
    
    if _mongo_db is None:
        try:
            mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/kyc")
            if not mongodb_uri:
                raise ValueError("MONGODB_URI environment variable is not set")
                
            _mongo_client = MongoClient(mongodb_uri, serverSelectionTimeoutMS=5000)
            _mongo_db = _mongo_client.get_default_database()
            
            # Verify connection
            _mongo_client.server_info()
            
            # Setup indexes
            setup_collections(_mongo_db)
            
        except Exception as e:
            raise Exception(f"Failed to connect to MongoDB: {str(e)}")
            
    return _mongo_db

def setup_collections(db):
    """Setup collections and their indexes"""
    try:
        # KYC Records collection
        kyc_collection = db['kyc_records']
        
        # Drop existing indexes to avoid conflicts
        kyc_collection.drop_indexes()
        
        # Create new indexes without unique constraint to allow duplicate ID numbers
        kyc_collection.create_index([('id_number', 1)], 
                                 sparse=True,  # Index only non-empty values
                                 name='id_number_index')
        
        # Create index on created_at for better query performance
        kyc_collection.create_index([('created_at', -1)], name='created_at_index')
        
    except Exception as e:
        print(f"Warning: Failed to setup indexes: {e}")
        # Continue without indexes rather than failing completely

class MongoDB:
    def __init__(self):
        self.db = get_database()
            
    def setup_collections(self):
        """Setup collections and their indexes"""
        try:
            # KYC Records collection
            kyc_collection = self.db['kyc_records']
            
            # Drop existing indexes to recreate them
            kyc_collection.drop_indexes()
            
            # Create new indexes without unique constraint
            kyc_collection.create_index([('id_number', 1)], 
                                     sparse=True,  # Index only non-empty values
                                     name='id_number_index')
            
            # Create index on created_at for better query performance
            kyc_collection.create_index([('created_at', -1)], name='created_at_index')
            
        except Exception as e:
            print(f"Warning: Failed to setup indexes: {e}")
            # Continue without indexes rather than failing completely

    def insert_one(self, collection_name, document):
        """Insert a single document"""
        try:
            collection = self.db[collection_name]
            result = collection.insert_one(document)
            print(f"Successfully inserted document with ID: {result.inserted_id}")
            return result.inserted_id
        except Exception as e:
            print(f"Error inserting document: {e}")
            import traceback
            traceback.print_exc()
            raise e

    def find_one(self, collection_name, query):
        collection = self.db[collection_name]
        return collection.find_one(query)

    def find_all(self, collection_name):
        collection = self.db[collection_name]
        return list(collection.find())

    def update_one(self, collection_name, query, update):
        collection = self.db[collection_name]
        result = collection.update_one(query, update)
        return result.modified_count

    def delete_one(self, collection_name, query):
        collection = self.db[collection_name]
        result = collection.delete_one(query)
        return result.deleted_count

    def close(self):
        self.client.close()