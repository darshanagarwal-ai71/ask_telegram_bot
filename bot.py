"""
Telegram bot implementation with ASK71 integration
"""
import logging
import asyncio
import re
from contextlib import suppress
from typing import Optional
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes
)
from telegram.error import TelegramError

from database import Database
from ask71_client import ASK71Client, ASK71Response

logger = logging.getLogger(__name__)


class TelegramBot:
    """Telegram bot for ASK71 integration"""
    
    def __init__(
        self,
        token: str,
        database: Database,
        ask71_client: ASK71Client,
        webhook_url: str
    ):
        self.token = token
        self.database = database
        self.ask71_client = ask71_client
        self.webhook_url = webhook_url
        self.application: Optional[Application] = None
    
    def setup(self):
        """Setup bot application and handlers"""
        self.application = Application.builder().token(self.token).build()
        
        # Add command handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("new", self.new_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        
        # Add message handler
        self.application.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message)
        )
        
        logger.info("Bot handlers registered")
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle /start command - Register user in database
        """
        user = update.effective_user
        chat_id = update.effective_chat.id
        
        logger.info(f"User {user.id} ({user.username}) started the bot")
        
        try:
            # Create user in database
            await self.database.create_user(
                user_id=user.id,
                username=user.username
            )
            
            welcome_message = (
                f"👋 Welcome {user.first_name}!\n\n"
                f"Your user ID: {user.id}\n"
                f"Username: @{user.username or 'Not set'}\n\n"
                f"📝 You have been registered. Please wait for admin approval to use the bot.\n\n"
                f"Once approved, you can:\n"
                f"• Send me any question and I'll answer using AI\n"
                f"• Use /new to start a fresh conversation\n"
                f"• Use /help for more information"
            )
            
            await update.message.reply_text(welcome_message)
            
        except Exception as e:
            logger.error(f"Error in start command: {e}")
            await update.message.reply_text(
                "⚠️ An error occurred while registering. Please try again later."
            )
    
    async def new_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle /new command - Start a new conversation
        """
        user = update.effective_user
        
        try:
            # Check if user is whitelisted
            is_whitelisted = await self.database.check_whitelist(user.id)
            
            if not is_whitelisted:
                await update.message.reply_text(
                    "🚫 Access denied. Please use /start to register and wait for admin approval."
                )
                return
            
            # Clear conversation ID
            await self.database.update_conversation_id(user.id, None)
            
            await update.message.reply_text(
                "✨ Started a new conversation! Previous context has been cleared.\n\n"
                "Send me a message to begin."
            )
            
            logger.info(f"User {user.id} started new conversation")
            
        except Exception as e:
            logger.error(f"Error in new command: {e}")
            await update.message.reply_text(
                "⚠️ An error occurred. Please try again later."
            )
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle /help command - Show help information
        """
        help_text = (
            "🤖 *Bot Commands*\n\n"
            "/start - Register with the bot\n"
            "/new - Start a new conversation (clears context)\n"
            "/help - Show this help message\n\n"
            "💬 *How to use:*\n"
            "Simply send me any text message and I'll respond using AI.\n"
            "The conversation context is maintained until you use /new.\n\n"
            "⚠️ *Note:*\n"
            "You must be whitelisted by an admin to use the bot."
        )
        
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    def _markdown_to_html(self, text: str) -> str:
        """
        Convert basic markdown to HTML for Telegram
        
        Args:
            text: Markdown formatted text
            
        Returns:
            HTML formatted text
        """
        # Bold: **text** or __text__ -> <b>text</b>
        text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
        text = re.sub(r'__(.+?)__', r'<b>\1</b>', text)
        
        # Italic: *text* or _text_ -> <i>text</i>
        text = re.sub(r'\*(.+?)\*', r'<i>\1</i>', text)
        text = re.sub(r'_(.+?)_', r'<i>\1</i>', text)
        
        # Code: `text` -> <code>text</code>
        text = re.sub(r'`(.+?)`', r'<code>\1</code>', text)
        
        # Links: [text](url) -> <a href="url">text</a>
        text = re.sub(r'\[(.+?)\]\((.+?)\)', r'<a href="\2">\1</a>', text)
        
        return text
    
    def _split_long_message(self, text: str, max_length: int = 4096) -> list[str]:
        """
        Split a long message into chunks at the nearest newline character
        
        Args:
            text: The text to split
            max_length: Maximum length of each chunk (default: 4096 for Telegram)
            
        Returns:
            List of text chunks
        """
        if len(text) <= max_length:
            return [text]
        
        chunks = []
        remaining_text = text
        
        while remaining_text:
            if len(remaining_text) <= max_length:
                chunks.append(remaining_text)
                break
            
            # Find the last newline before max_length
            split_pos = remaining_text.rfind('\n', 0, max_length)
            
            # If no newline found, split at . (fallback)
            if split_pos == -1:
                split_pos = remaining_text.rfind('.', 0, max_length)
                # If no . found, split at max_length (fallback)
                if split_pos == -1:
                    split_pos = max_length
            
            # Add the chunk and continue with the rest
            chunks.append(remaining_text[:split_pos])
            remaining_text = remaining_text[split_pos:].lstrip('\n')
        
        return chunks
    
    async def _send_formatted_response(self, update: Update, text: str):
        """
        Send formatted response to Telegram with proper error handling
        Tries multiple parse modes with fallbacks and handles long messages
        
        Args:
            update: Telegram update object
            text: Response text (may contain markdown)
        """
        # Split message if it's too long
        message_chunks = self._split_long_message(text,max_length=4000)
        
        if len(message_chunks) > 1:
            logger.info(f"Splitting message into {len(message_chunks)} chunks")
        
        # Send each chunk
        for i, chunk in enumerate(message_chunks):
            # Add indicator for multi-part messages
            if len(message_chunks) > 1:
                chunk_indicator = f"[{i+1}/{len(message_chunks)}]\n"
                chunk = chunk_indicator + chunk
            
            # Try MarkdownV2 first
            # try:
            #     await update.message.reply_text(chunk, parse_mode=ParseMode.MARKDOWN_V2)
            #     continue
            # except TelegramError as e:
            #     logger.warning(f"MarkdownV2 failed: {e}, trying Markdown")
            
            # Fallback to legacy Markdown
            try:
                await update.message.reply_text(chunk, parse_mode=ParseMode.MARKDOWN)
                continue
            except TelegramError as e:
                logger.warning(f"Markdown failed: {e}, trying HTML")
            
            # Fallback to HTML (convert basic markdown to HTML)
            try:
                html_text = self._markdown_to_html(chunk)
                await update.message.reply_text(html_text, parse_mode=ParseMode.HTML)
                continue
            except TelegramError as e:
                logger.warning(f"HTML failed: {e}, sending as plain text")
            
            # Last resort: send as plain text
            await update.message.reply_text(chunk)
    
    async def _typing_indicator_loop(self, chat):
        """Continuously send typing action to keep indicator active."""
        try:
            while True:
                await chat.send_action("typing")
                await asyncio.sleep(5)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.debug(f"Typing indicator stopped unexpectedly: {e}")
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle text messages - Send to ASK71 and get response
        """
        user = update.effective_user
        message_text = update.message.text
        
        logger.info(f"Message from user {user.id}: {message_text[:50]}...")
        
        try:
            # Check if user is whitelisted
            is_whitelisted = await self.database.check_whitelist(user.id)
            
            if not is_whitelisted:
                await update.message.reply_text(
                    "🚫 Access denied. You are not whitelisted.\n\n"
                    "Please use /start to register and contact an admin for approval."
                )
                return
            
            # Get user data
            user_data = await self.database.get_user(user.id)
            conversation_id = user_data.get('conversation_id') if user_data else None
            
            # Keep sending "typing" indicator until response is ready
            typing_task = asyncio.create_task(
                self._typing_indicator_loop(update.message.chat)
            )
            
            try:
                # Get response from ASK71
                await self._get_response(
                    update,
                    message_text,
                    conversation_id,
                    user.id
                )
            finally:
                typing_task.cancel()
                with suppress(asyncio.CancelledError):
                    await typing_task
            
        except Exception as e:
            logger.error(f"Error handling message: {e}", exc_info=True)
            await update.message.reply_text(
                "⚠️ An error occurred while processing your message. Please try again."
            )
    
    async def _get_response(
        self,
        update: Update,
        query: str,
        conversation_id: Optional[str],
        user_id: int
    ):
        """
        Get response from ASK71 and send to Telegram
        
        Args:
            update: Telegram update object
            query: User's query
            conversation_id: Existing conversation ID (if any)
            user_id: Telegram user ID
        """
        try:
            # Run the synchronous API call in a thread pool to avoid blocking
            response = await self.ask71_client.send_query(query, conversation_id)
            # Send the response to Telegram with proper markdown formatting
            await self._send_formatted_response(update, response.message)
            
            # Update conversation ID in database if it's new or changed
            if response.conversation_id != conversation_id:
                await self.database.update_conversation_id(user_id, response.conversation_id)
                logger.info(f"Updated conversation_id for user {user_id}: {response.conversation_id}")
            
            # Create message in database
            await self.database.create_message(
                conversation_id=response.conversation_id,
                message_id=response.message_id,
                user_id=user_id
            )
            
            logger.info(f"Response sent to user {user_id} (message_id: {response.message_id})")
            
        except Exception as e:
            logger.error(f"Error getting response: {e}", exc_info=True)
            raise
    
    async def set_webhook(self):
        """Set up webhook for the bot"""
        try:
            await self.application.bot.set_webhook(
                url=f"{self.webhook_url}",
                allowed_updates=["message", "edited_message"]
            )
            logger.info(f"Webhook set to: {self.webhook_url}")
        except Exception as e:
            logger.error(f"Error setting webhook: {e}")
            raise
    
    async def delete_webhook(self):
        """Delete webhook"""
        try:
            await self.application.bot.delete_webhook()
            logger.info("Webhook deleted")
        except Exception as e:
            logger.error(f"Error deleting webhook: {e}")
    
    def get_application(self) -> Application:
        """Get the application instance"""
        return self.application

