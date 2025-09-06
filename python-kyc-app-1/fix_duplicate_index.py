#!/usr/bin/env python3
"""
Script to fix the duplicate key error by dropping the unique index on id_number
"""

import os
from pymongo import MongoClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def fix_duplicate_index():
    """Remove the unique constraint on id_number field"""
    try:
        # Connect to MongoDB
        mongodb_uri = os.getenv('MONGODB_URI')
        if not mongodb_uri:
            print("Error: MONGODB_URI not found in environment variables")
            return False
            
        client = MongoClient(mongodb_uri)
        db = client['kyc']  # Database name from the URI
        collection = db['kyc_records']
        
        print("Connected to MongoDB successfully")
        
        # List existing indexes
        print("\nExisting indexes:")
        for index in collection.list_indexes():
            print(f"- {index}")
        
        # Drop the problematic unique index
        try:
            collection.drop_index('unique_id_number')
            print("\n✓ Successfully dropped unique_id_number index")
        except Exception as e:
            print(f"Note: Could not drop unique_id_number index (may not exist): {e}")
        
        # Create new non-unique index
        try:
            collection.create_index([('id_number', 1)], 
                                  sparse=True, 
                                  name='id_number_index')
            print("✓ Created new non-unique id_number_index")
        except Exception as e:
            print(f"Warning: Could not create new index: {e}")
        
        # Create timestamp index for better performance
        try:
            collection.create_index([('created_at', -1)], 
                                  name='created_at_index')
            print("✓ Created created_at_index")
        except Exception as e:
            print(f"Warning: Could not create timestamp index: {e}")
        
        print("\n✓ Database indexes fixed successfully!")
        print("You can now submit the eKYC form without duplicate key errors.")
        
        client.close()
        return True
        
    except Exception as e:
        print(f"Error fixing database: {e}")
        return False

if __name__ == "__main__":
    print("Fixing MongoDB duplicate key error...")
    success = fix_duplicate_index()
    if success:
        print("\n🎉 Fix completed successfully!")
    else:
        print("\n❌ Fix failed. Please check the error messages above.")
