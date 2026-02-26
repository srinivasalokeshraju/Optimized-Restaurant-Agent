"""
Creates the Retell AI agent linked to the conversation flow.
Run after conversation_flow.py.
"""
import os
from retell import Retell
from dotenv import load_dotenv

load_dotenv()

client = Retell(api_key=os.getenv("RETELL_API_KEY"))
RESTAURANT = os.getenv("RESTAURANT_NAME", "The Golden Fork")
CONVERSATION_FLOW_ID = os.getenv("RETELL_CONVERSATION_FLOW_ID", "")
WEBHOOK_BASE = os.getenv("WEBHOOK_BASE_URL", "")


def create_agent():
    if not CONVERSATION_FLOW_ID:
        print("ERROR: Set RETELL_CONVERSATION_FLOW_ID in .env first.")
        print("Run optimized-agent/retell/conversation_flow.py to get it.")
        return None

    agent = client.agent.create(
        agent_name=f"{RESTAURANT} Phone Agent",
        response_engine={
            "type": "conversation-flow",
            "conversation_flow_id": CONVERSATION_FLOW_ID,
        },
        voice_id="11labs-Adrian",
        language="en-US",
        enable_backchannel=True,
        backchannel_words=["mm-hmm", "got it", "okay"],
        responsiveness=0.8,
        interruption_sensitivity=0.7,
        end_call_after_silence_ms=15000,
        max_call_duration_ms=600000,
        ambient_sound="coffee-shop",
        ambient_sound_volume=0.3,
        webhook_url=f"{WEBHOOK_BASE}/retell-events",
        boosted_keywords=[
            "reservation", "order", "menu", "pickup", "table",
            RESTAURANT,
        ],
    )

    print(f"Agent created!")
    print(f"  ID: {agent.agent_id}")
    print(f"  Name: {agent.agent_name}")
    print(f"  Voice: {agent.voice_id}")
    return agent


if __name__ == "__main__":
    agent = create_agent()
    if agent:
        print(f"\nUpdate your .env:")
        print(f"RETELL_AGENT_ID={agent.agent_id}")
