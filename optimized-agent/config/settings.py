"""
Central configuration — loads all env vars from .env.
Part of the optimized_agent package.
"""
import os
from dotenv import load_dotenv

load_dotenv()

RETELL_API_KEY = os.getenv("RETELL_API_KEY")
RETELL_AGENT_ID = os.getenv("RETELL_AGENT_ID", "")
RETELL_CONVERSATION_FLOW_ID = os.getenv("RETELL_CONVERSATION_FLOW_ID", "")
N8N_API_KEY = os.getenv("N8N_KEY")
N8N_BASE_URL = os.getenv("N8N_BASE_URL", "")
WEBHOOK_BASE_URL = os.getenv("WEBHOOK_BASE_URL", "")
WEBHOOK_API_KEY = os.getenv("WEBHOOK_API_KEY", "")
PORT = int(os.getenv("PORT", "8080"))

RESTAURANT_NAME = os.getenv("RESTAURANT_NAME", "The Golden Fork")
RESTAURANT_PHONE = os.getenv("RESTAURANT_PHONE", "+15551234567")
