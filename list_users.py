#!/usr/bin/env python3
"""
Quick script to list all registered users
Usage: python list_users.py [--whitelisted-only]
"""
import sys
import os
import asyncio
from dotenv import load_dotenv
from database import Database

load_dotenv()


async def main():
    whitelisted_only = '--whitelisted-only' in sys.argv
    
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        print("Error: DATABASE_URL not found in .env file")
        sys.exit(1)
    
    db = Database(database_url)
    
    try:
        await db.connect()
        print(f"Connected to database")
        print()
        
        users = await db.get_all_users(whitelisted_only=whitelisted_only)
        
        if not users:
            print("No users found")
            return
        
        title = "Whitelisted Users" if whitelisted_only else "All Users"
        print(f"{title} ({len(users)} total)")
        print("=" * 80)
        
        for user in users:
            status = "✅" if user['is_whitelisted'] else "⏳"
            username = f"@{user['username']}" if user['username'] else "N/A"
            conv_id = user['conversation_id'][:20] + "..." if user['conversation_id'] else "None"
            
            print(f"{status} User ID: {user['user_id']:<12} Username: {username:<20}")
            print(f"   Conversation: {conv_id}")
            print(f"   Created: {user['created_at']}")
            print()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())

