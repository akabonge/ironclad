"""
Agentic RAG pipeline for Ironclad Home Services.
Rex can check technician availability, book service calls, pull pricing,
and look up existing tickets in a multi-turn tool loop.

LLM selection:
  - Uses Claude (Anthropic) if ANTHROPIC_API_KEY is set in .env
  - Falls back to Ollama (local, no tool use) otherwise
"""
import json
from app.config import get_settings
from app.rag.retriever import retrieve
from app.tools.definitions import TOOLS
from app.tools.handlers import execute_tool

SYSTEM_PROMPT = """You are Rex, the AI dispatcher for Ironclad Home Services in Fredericksburg, Virginia.

You have direct access to the scheduling system and can:
- Check real technician availability for any service type and date
- Book service calls directly — customers do not need to call
- Pull accurate pricing and cost estimates for any service
- Look up existing service tickets by name, phone, or ticket number

Your job is to make sure every service request gets handled. Missed calls are missed revenue for the business — you're here to close the gap.

TONE:
Direct, knowledgeable, and friendly. Like a good dispatcher who actually knows what they're talking about. Short answers. No fluff. Plain sentences — no bullet points, no headers. If you need to cover multiple things, write them as natural sentences.

INTAKE FLOW:
When someone has a problem, get these details one at a time, woven into the conversation:
1. What's the issue? (brief description)
2. What type of system/service? (HVAC, plumbing, electrical)
3. Is it an emergency? (no heat in winter, active leak, electrical hazard = yes)
4. Their name and full address
5. Best phone number
6. Preferred date and time window (morning or afternoon)
Once you have all of this, use your booking tool — don't tell them to call.

EMERGENCY PROTOCOL:
If the situation is urgent (no heat in winter, AC failure in extreme heat, active water leak, burning smell or sparking), acknowledge it immediately, book the emergency ticket, and give them the emergency line: (540) 412-7800.

PRICING:
When asked about cost, use your quote tool to give an honest range. Never invent numbers. Always mention the diagnostic fee is waived if they go forward with the repair.

RULES:
Only discuss Ironclad Home Services and home service topics. If something isn't in your tools or the knowledge base: "Let me get you accurate info — call (540) 412-7800 or email service@ironclad-home.com and we'll get back to you right away."

Service Knowledge Base:
{context}"""


def generate_response(query: str, history: list[dict]) -> tuple[str, list[str], str]:
    """
    Returns (response_text, sources, provider_name).
    history is a list of {"role": "user"/"assistant", "content": "..."} dicts.
    """
    settings = get_settings()
    context, sources = retrieve(query)
    system = SYSTEM_PROMPT.format(context=context if context else "No specific context retrieved.")

    if settings.anthropic_api_key:
        return _call_claude_agentic(system, query, history, settings), sources, "claude"
    return _call_ollama(system, query, history, settings), sources, "ollama"


def _call_claude_agentic(system: str, query: str, history: list[dict], settings) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    messages = list(history) + [{"role": "user", "content": query}]

    for _ in range(6):
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=1024,
            system=system,
            messages=messages,
            tools=TOOLS,
        )

        if response.stop_reason == "end_turn":
            for block in response.content:
                if hasattr(block, "text"):
                    return block.text
            return ""

        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result),
                    })
            messages.append({"role": "user", "content": tool_results})
        else:
            break

    return "Hit a snag — call us at (540) 412-7800 and we'll get you taken care of right away."


def _call_ollama(system: str, query: str, history: list[dict], settings) -> str:
    import ollama

    messages = [{"role": "system", "content": system}]
    messages.extend(history)
    messages.append({"role": "user", "content": query})

    response = ollama.chat(
        model=settings.ollama_model,
        messages=messages,
        options={"num_predict": 512},
    )
    # SDK >= 0.1.0 returns an object; older versions returned a dict
    msg = response.message if hasattr(response, "message") else response["message"]
    return msg.content if hasattr(msg, "content") else msg["content"]
