from fastapi import FastAPI, Request
from fastapi.responses import Response
from indian_bargaining_agent.agent import RameshAgent
from indian_bargaining_agent.config import BargainingConfig, Urgency, MarketType

app = FastAPI()

# In-memory sessions (OK for sandbox testing)
agent_sessions = {}

@app.api_route("/whatsapp", methods=["GET", "POST"])
async def whatsapp_webhook(request: Request):
    data = await request.form()
    from_number = data.get("From")
    message = data.get("Body", "").lower()

    # Start new session
    if from_number not in agent_sessions:
        config = BargainingConfig(
            item_name="Mobile cover",
            initial_seller_ask=2000,
            buyer_target_price=1200,
            urgency=Urgency.HIGH,
            market_type=MarketType.LOCAL_STREET
        )
        agent = RameshAgent(config)
        agent_sessions[from_number] = agent
        reply = agent.get_opening_line()
        return twilio_xml(reply)

    agent = agent_sessions[from_number]

    # Acceptance detection
    if message in ["ok", "okay", "theek hai", "thik hai", "done", "final"]:
        agent.state.is_negotiation_over = True
        return twilio_xml("Deal confirmed 👍")

    # Assume seller price unchanged for now
    reply = agent.respond(message, agent.state.seller_last_price or agent.config.initial_seller_ask)
    return twilio_xml(reply)


def twilio_xml(text: str):
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>{text}</Message>
</Response>"""
    return Response(content=xml, media_type="application/xml")
