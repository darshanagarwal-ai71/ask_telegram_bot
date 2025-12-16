# Telegram ASK71 Bot

A Python Telegram bot that integrates with the ASK71 API to provide AI-powered conversational responses. Features include user whitelisting, conversation continuity, Alembic database migrations, and PostgreSQL state management.

## Features

- 🤖 **AI-Powered Responses**: Integrates with ASK71 API for intelligent conversations
- 🔐 **User Whitelisting**: Control access with user registration and approval system
- 💾 **Conversation Continuity**: Maintains conversation context across messages
- 📊 **Admin API**: RESTful API for managing users and whitelists
- 🔗 **Webhook Support**: Production-ready webhook integration
- 🗄️ **PostgreSQL Storage**: Persistent user state and conversation management with SQLAlchemy ORM
- 🔄 **Database Migrations**: Alembic-powered schema versioning and migrations with autogenerate
- ⚡ **Modern Build System**: Uses `uv` package manager for fast, reliable dependency management
- 🎯 **Type-Safe Database**: SQLAlchemy 2.0 with type hints for robust data handling

## Architecture

```
┌─────────────┐
│   Telegram  │
│    Users    │
└──────┬──────┘
       │
       ▼
┌─────────────┐      ┌──────────────┐
│   Webhook   │◄────►│  FastAPI     │
│   Endpoint  │      │  Server      │
└─────────────┘      └──────┬───────┘
                            │
       ┌────────────────────┼────────────────────┐
       ▼                    ▼                    ▼
┌─────────────┐      ┌──────────────┐    ┌──────────────┐
│  Telegram   │      │   ASK71      │    │  PostgreSQL  │
│  Bot Logic  │─────►│  API Client  │    │   Database   │
└─────────────┘      └──────────────┘    └──────────────┘
```

## Prerequisites

- Python 3.9 or higher
- PostgreSQL database
- Telegram Bot Token (from [@BotFather](https://t.me/botfather))
- ASK71 API Key and Agent ID
- Public URL for webhook (domain with HTTPS)

## Installation

### Quick Setup (Recommended)

Use the automated setup script:

```bash
chmod +x setup.sh
./setup.sh
```

This will:
- Install `uv` package manager if not present
- Create a virtual environment
- Install all dependencies from `pyproject.toml`
- Create a `.env` file from template

### Manual Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd ask_telegram_bot
```

### 2. Install uv Package Manager

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 3. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 4. Install Dependencies

```bash
uv sync
```

### 5. Setup PostgreSQL Database

First, create an empty database, then run Alembic migrations:

```bash
# Create database (if not exists)
createdb telegram_bot

# Run migrations
alembic upgrade head
```

### 5. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

Edit `.env` with your actual credentials:

```env
# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz

# ASK71 API Configuration
ASK71_API_KEY=your_ask71_api_key
ASK71_AGENT_ID=agent_abc123def456
ASK71_API_URL=https://api.ask.dev.ai71services.ai/v1/conversations/

# Webhook Configuration
WEBHOOK_URL=https://yourdomain.com/webhook
PORT=8443

# Database Configuration
DATABASE_URL=postgresql://user:password@localhost:5432/telegram_bot

# Admin API Configuration (optional)
ADMIN_API_KEY=your_secure_random_string_here
```

## Getting Your Credentials

### Telegram Bot Token

1. Open Telegram and search for [@BotFather](https://t.me/botfather)
2. Send `/newbot` command
3. Follow the instructions to create your bot
4. Copy the token provided

### ASK71 API Key and Agent ID

1. Visit [ASK71 Dashboard](https://ask.dev.ai71.ai/)
2. Go to Settings → API Keys
3. Create a new API key
4. Navigate to Agents section
5. Create or select an agent and copy its ID

For more details, see: [ASK71 Getting Started Guide](https://ask.dev.ai71.ai/docs/guides/getting-started/)

## Usage

### Running the Bot

**Development:**

```bash
python main.py
```

**Production (with Uvicorn):**

```bash
uvicorn main:app --host 0.0.0.0 --port 8443
```

**Production (with systemd):**

Create a systemd service file `/etc/systemd/system/telegram-bot.service`:

```ini
[Unit]
Description=Telegram ASK71 Bot
After=network.target postgresql.service

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/telegram_ask_bot
Environment="PATH=/path/to/telegram_ask_bot/venv/bin"
ExecStart=/path/to/telegram_ask_bot/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl enable telegram-bot
sudo systemctl start telegram-bot
sudo systemctl status telegram-bot
```

### Bot Commands

- `/start` - Register with the bot (creates database entry)
- `/new` - Start a new conversation (clears previous context)
- `/help` - Show help information

### User Workflow

1. **Registration**: User sends `/start` to the bot
2. **Approval**: Admin whitelists the user via database or Admin API
3. **Usage**: User can now send messages and receive AI responses
4. **New Conversation**: User can use `/new` to start fresh

## Admin API

The bot includes an optional Admin API for managing users and whitelists.

### Authentication

All admin endpoints require the `x-admin-key` header:

```bash
curl -H "x-admin-key: your_admin_api_key" http://localhost:8443/admin/users
```

### Endpoints

#### Get All Users

```bash
GET /admin/users?whitelisted_only=false
```

**Response:**

```json
[
  {
    "user_id": 123456789,
    "username": "johndoe",
    "conversation_id": "conv_abc123",
    "is_whitelisted": true,
    "created_at": "2025-11-03T10:30:00",
    "updated_at": "2025-11-03T11:45:00"
  }
]
```

#### Get User by ID

```bash
GET /admin/users/123456789
```

#### Whitelist User

```bash
POST /admin/whitelist
Content-Type: application/json

{
  "user_id": 123456789
}
```

**Response:**

```json
{
  "success": true,
  "message": "User 123456789 has been whitelisted",
  "user_id": 123456789
}
```

### Manual Database Whitelisting

You can also whitelist users directly via SQL:

```sql
-- View all registered users
SELECT user_id, username, is_whitelisted, created_at FROM users;

-- Whitelist a user
UPDATE users SET is_whitelisted = TRUE WHERE user_id = 123456789;

-- Remove whitelist
UPDATE users SET is_whitelisted = FALSE WHERE user_id = 123456789;
```

## Project Structure

```
telegram_ask_bot/
├── main.py              # FastAPI application and entry point
├── bot.py               # Telegram bot logic and handlers
├── ask71_client.py      # ASK71 API client (non-streaming)
├── models.py            # SQLAlchemy database models
├── database.py          # SQLAlchemy database operations
├── admin_api.py         # Admin API endpoints
├── pyproject.toml       # Project dependencies and configuration
├── alembic.ini          # Alembic configuration
├── alembic/             # Database migrations
│   ├── env.py           # Alembic environment setup with SQLAlchemy
│   ├── script.py.mako   # Migration template
│   └── versions/        # Migration files
├── db_schema.sql        # Legacy schema (for reference)
├── .env.example         # Environment variables template
├── .env                 # Your actual environment variables (git-ignored)
├── .gitignore          # Git ignore rules
├── setup.sh            # Automated setup script
├── QUICKSTART.md       # Quick start guide
├── MIGRATION_GUIDE.md  # Migration guide
└── README.md           # This file
```

## Deployment

### Using Docker (Recommended)

Create a `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8443

CMD ["python", "main.py"]
```

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  bot:
    build: .
    ports:
      - "8443:8443"
    environment:
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
      - ASK71_API_KEY=${ASK71_API_KEY}
      - ASK71_AGENT_ID=${ASK71_AGENT_ID}
      - WEBHOOK_URL=${WEBHOOK_URL}
      - DATABASE_URL=postgresql://postgres:password@db:5432/telegram_bot
      - ADMIN_API_KEY=${ADMIN_API_KEY}
    depends_on:
      - db
    restart: unless-stopped

  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=telegram_bot
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./db_schema.sql:/docker-entrypoint-initdb.d/db_schema.sql
    restart: unless-stopped

volumes:
  postgres_data:
```

Run with Docker Compose:

```bash
docker-compose up -d
```

### Cloud Deployment

The bot can be deployed to any cloud platform that supports webhooks:

- **AWS EC2/ECS**: Use the Docker setup
- **Google Cloud Run**: Build and deploy container
- **DigitalOean App Platform**: Connect your git repository
- **Heroku**: Use Procfile with `web: python main.py`

**Important**: Your webhook URL must be HTTPS with a valid SSL certificate.

## Database Migrations

The project uses Alembic for database schema versioning and migrations.

### Common Migration Commands

```bash
# Apply all pending migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# Rollback to a specific revision
alembic downgrade <revision_id>

# Create a new migration
alembic revision -m "description of changes"

# Auto-generate migration from model changes
alembic revision --autogenerate -m "description"

# View migration history
alembic history

# Show current revision
alembic current
```

### Creating a New Migration

The project uses SQLAlchemy models, so you can auto-generate migrations:

1. Make changes to your models in `models.py`:

```python
# Add a new column to the User model
class User(Base):
    # ... existing fields ...
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
```

2. Auto-generate a migration file:

```bash
alembic revision --autogenerate -m "add email column to users"
```

3. Review the generated file in `alembic/versions/` - Alembic will have detected your changes:

```python
def upgrade() -> None:
    op.add_column('users', sa.Column('email', sa.String(255), nullable=True))

def downgrade() -> None:
    op.drop_column('users', 'email')
```

4. Apply the migration:

```bash
alembic upgrade head
```

**Manual Migrations**: You can also create manual migrations without autogenerate:

```bash
alembic revision -m "add custom index"
```

### Migration Best Practices

- Always test migrations on a development database first
- Write both `upgrade()` and `downgrade()` functions
- Use descriptive migration messages
- Review auto-generated migrations before applying
- Keep migrations small and focused
- Back up your database before running migrations in production

## Logging

The application uses Python's built-in logging module. Logs include:

- User registrations and whitelist checks
- Message processing and API calls
- Database operations
- Errors and exceptions

View logs:

```bash
# If running directly
python main.py

# If using systemd
sudo journalctl -u telegram-bot -f

# If using Docker
docker-compose logs -f bot
```

## Troubleshooting

### Bot not responding

1. Check webhook status:
   ```bash
   curl https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getWebhookInfo
   ```

2. Verify webhook URL is accessible:
   ```bash
   curl https://yourdomain.com/health
   ```

3. Check logs for errors

### Database connection issues

1. Verify PostgreSQL is running
2. Check DATABASE_URL format
3. Ensure database and table exist
4. Test connection: `psql $DATABASE_URL`

### "Access denied" messages

1. Check if user is registered: `/start`
2. Verify user is whitelisted in database
3. Check admin API or manually whitelist

### ASK71 API errors

1. Verify API key is valid
2. Check agent ID is correct
3. Ensure agent exists in ASK71 dashboard
4. Review ASK71 API logs

## API Rate Limits

- **Telegram**: 30 messages per second per bot
- **ASK71**: Check your plan's rate limits
- **Bot Implementation**: 1-second delay between message updates

## Security Considerations

- Never commit `.env` file to version control
- Use strong, random ADMIN_API_KEY
- Keep dependencies updated: `pip install -U -r requirements.txt`
- Use HTTPS for webhook URL
- Restrict admin API access (firewall/VPN)
- Regularly backup PostgreSQL database

## License

MIT License - See LICENSE file for details

## Support

- **ASK71 Documentation**: https://ask.dev.ai71.ai/docs
- **Telegram Bot API**: https://core.telegram.org/bots/api
- **python-telegram-bot**: https://docs.python-telegram-bot.org

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## Changelog

### v1.0.0 (2025-11-03)

- Initial release
- Telegram bot with webhook support
- ASK71 API integration with streaming
- PostgreSQL user management
- User whitelisting system
- Admin API for user management
- Conversation continuity support

