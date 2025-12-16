#!/usr/bin/env python3
"""
Quick script to whitelist a user via database
Usage: python whitelist_user.py <user_id>
"""
import sys
import os
import asyncio
from dotenv import load_dotenv
from database import Database

load_dotenv()


async def main():
    if len(sys.argv) < 2:
        print("Usage: python whitelist_user.py <user_id>")
        print("Example: python whitelist_user.py 123456789")
        sys.exit(1)
    
    try:
        user_id = int(sys.argv[1])
    except ValueError:
        print("Error: user_id must be a number")
        sys.exit(1)
    
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        print("Error: DATABASE_URL not found in .env file")
        sys.exit(1)
    
    db = Database(database_url)
    
    try:
        await db.connect()
        print(f"Connected to database")
        
        # Check if user exists
        user = await db.get_user(user_id)
        if not user:
            print(f"❌ User {user_id} not found in database")
            print(f"   User must send /start to the bot first")
            sys.exit(1)
        
        print(f"Found user:")
        print(f"  User ID: {user['user_id']}")
        print(f"  Username: @{user['username'] or 'N/A'}")
        print(f"  Currently whitelisted: {user['is_whitelisted']}")
        
        if user['is_whitelisted']:
            print(f"✅ User is already whitelisted")
        else:
            # Whitelist user
            await db.whitelist_user(user_id)
            print(f"✅ User {user_id} has been whitelisted!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())

