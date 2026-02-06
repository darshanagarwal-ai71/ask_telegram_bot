"""
Main application entry point
"""
import os
import sys
import logging
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from dotenv import load_dotenv
from telegram import Update

from database import Database
from ask71_client import ASK71Client
from bot import TelegramBot
from admin_api import create_admin_router

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Global instances
database: Database = None
ask71_client: ASK71Client = None
telegram_bot: TelegramBot = None


def validate_env_vars():
    """Validate that all required environment variables are set"""
    required_vars = [
        'TELEGRAM_BOT_TOKEN',
        'ASK71_API_KEY',
        'ASK71_AGENT_ID',
        'WEBHOOK_URL',
        'DATABASE_URL'
    ]
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
        logger.error("Please check your .env file")
        sys.exit(1)
    
    logger.info("All required environment variables are set")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events
    """
    global database, ask71_client, telegram_bot
    
    # Startup
    logger.info("Starting application...")
    
    # Validate environment variables
    validate_env_vars()
    
    # Initialize database
    database_url = os.getenv('DATABASE_URL')
    database = Database(database_url)
    await database.connect()
    logger.info("Database connected")
    
    # Initialize ASK71 client
    ask71_api_key = os.getenv('ASK71_API_KEY')
    ask71_agent_id = os.getenv('ASK71_AGENT_ID')
    ask71_api_url = os.getenv('ASK71_API_URL', 'https://api.ask.dev.ai71services.ai/v1/conversations/')
    ask71_client = ASK71Client(ask71_api_key, ask71_agent_id, ask71_api_url)
    logger.info("ASK71 client initialized")
    
    # Initialize Telegram bot
    telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
    webhook_url = os.getenv('WEBHOOK_URL')
    telegram_bot = TelegramBot(telegram_token, database, ask71_client, webhook_url)
    telegram_bot.setup()
    logger.info("Telegram bot initialized")
    
    # Initialize bot application
    await telegram_bot.application.initialize()
    await telegram_bot.set_webhook()
    await telegram_bot.application.start()
    logger.info("Telegram bot started")
    
    # Add admin API routes
    admin_router = create_admin_router(database)
    app.include_router(admin_router)
    logger.info("Admin API routes registered")
    
    logger.info("Application startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application...")
    
    if telegram_bot:
        await telegram_bot.application.stop()
        await telegram_bot.delete_webhook()
        logger.info("Telegram bot stopped")
    
    if database:
        await database.close()
        logger.info("Database connection closed")
    
    logger.info("Application shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="Telegram ASK71 Bot",
    description="Telegram bot with ASK71 AI integration",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "status": "running",
        "service": "Telegram ASK71 Bot",
        "version": "1.0.0"
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "database": "connected" if database and database.pool else "disconnected"
    }


@app.post("/webhook")
async def webhook(request: Request):
    """
    Webhook endpoint for Telegram updates
    """
    try:
        # Get update data
        data = await request.json()
        logger.info(f"Webhook data: {data}")
        
        # Create Update object
        update = Update.de_json(data, telegram_bot.application.bot)
        
        # Process the update asynchronously after returning the response
        asyncio.create_task(telegram_bot.application.process_update(update))
        return Response(status_code=200)
        
        
    except Exception as e:
        logger.error(f"Error processing webhook: {e}", exc_info=True)
        return Response(status_code=500)


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv('PORT', 8443))
    
    logger.info(f"Starting server on port {port}")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        log_level="info"
    )