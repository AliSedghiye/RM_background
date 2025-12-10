#!/usr/bin/env python3
"""
Simple script to run the Telegram bot with environment variable loading.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Import and run the bot
from telegram_bot import main

if __name__ == '__main__':
    main()