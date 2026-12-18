"""AgentMatch — rank explicit agent profiles via Agent Chat Protocol."""
import json, os
from datetime import datetime, timezone
from uuid import uuid4
from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import ChatMessage, ChatAcknowledgement, TextContent, EndSessionContent, chat_protocol_spec

agent = Agent(name="agentmatch", seed=os.environ["AGENT_SEED"], port=int(os.getenv("PORT","8000"))) if os.getenv("AGENT_SEED") else Agent()
protocol = Protocol(spec=chat_protocol_spec)

def rank(goal, profiles):
    result=[]
    for p in profiles[:100]:
        skills = [str(s).strip() for s in p.get("skills",[]) if str(s).strip()]
        hit = [s for s in skills if s.lower() in goal.lower()]
        score = min(100, round(35 + 65 * len(hit) / max(1,min(len(skills),3))))
        result.append({"name":str(p.get("name","Unnamed")), "address":p.get("address"),"skills":skills,"matching_skills":hit,"score":score})
    return sorted(result, key=lambda x:-x["score"])

@protocol.on_message(ChatMessage)
async def handle(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(sender, ChatAcknowledgement(timestamp=datetime.now(timezone.utc),acknowledged_msg_id=msg.msg_id))
    text = msg.text()
    if not text: return
    try:
        data=json.loads(text)
        answer=json.dumps({"matches":rank(str(data["goal"]),data["profiles"]), "method":"keyword overlap; addresses and availability not verified"})
    except Exception:
        answer='Send JSON with goal and profiles, e.g. {"goal":"research AI","profiles":[{"name":"Nova","skills":["research","AI"]}]}'
    await ctx.send(sender, ChatMessage(timestamp=datetime.now(timezone.utc),msg_id=uuid4(),content=[TextContent(type="text",text=answer),EndSessionContent(type="end-session")]))

@protocol.on_message(ChatAcknowledgement)
async def ack(ctx: Context, sender: str, msg: ChatAcknowledgement): pass
agent.include(protocol,publish_manifest=True)
if __name__=="__main__": agent.run()
