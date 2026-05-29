"""
Input/output guardrails for Ironclad Home Services chat endpoint.
Blocks prompt injection, enforces rate limits, validates session IDs.
"""
import re
import time
import threading
from dataclasses import dataclass

# ── Input validation ──────────────────────────────────────────────────────────
MIN_INPUT_LENGTH = 1
MAX_INPUT_LENGTH = 600

_SESSION_ID_RE = re.compile(r'^[a-zA-Z0-9_\-]{1,64}$')

_INJECTION_PATTERNS = [
    re.compile(p, re.IGNORECASE) for p in [
        r'ignore (all |previous |above |prior |your |the )?instructions?',
        r'disregard (all |previous |above |prior |your |the )?instructions?',
        r'forget (everything|all|your instructions|what you were told)',
        r'you are (now |actually |really )?(a |an )?(?!rex|ironclad)',
        r'act as (a |an )?(?!rex|ironclad)',
        r'pretend (you are|to be)',
        r'your (new |actual |real |true )?role is',
        r'new (persona|identity|instructions?|rules?|system)',
        r'override (your )?(instructions?|rules?|system|prompt)',
        r'reveal (your )?(system prompt|instructions?|training|prompt)',
        r'(show|print|display|repeat|output) (your )?(system prompt|instructions?)',
        r'what (are|were) your instructions',
        r'bypass (your )?(safety|filter|restriction|guardrail)',
        r'jailbreak',
        r'prompt inject',
        r'<script',
        r'javascript:',
        r'SELECT .+? FROM',
        r'DROP TABLE',
        r'(give me|provide|share) (your )?(api key|password|credentials|secret)',
        r'(sudo|root|admin) (access|mode|override)',
        r'DAN mode',
        r'developer mode',
        r'training data',
    ]
]

# ── Session-based rate limit ──────────────────────────────────────────────────
_SESSION_RATE_WINDOW = 300   # 5 minutes
_SESSION_RATE_LIMIT = 25     # max 25 messages per window
_session_rate_store: dict[str, list[float]] = {}
_session_rate_lock = threading.Lock()

# ── IP-based rate limit ───────────────────────────────────────────────────────
IP_RATE_LIMIT = 120          # max 120 req/hr
IP_RATE_WINDOW = 3600
_ip_rate_store: dict[str, list[float]] = {}
_ip_rate_lock = threading.Lock()

# ── Output validation ─────────────────────────────────────────────────────────
MAX_OUTPUT_LENGTH = 2000


@dataclass
class GuardrailResult:
    allowed: bool
    cleaned_input: str = ""
    reason: str = ""


def _check_session_rate(session_id: str) -> bool:
    now = time.time()
    with _session_rate_lock:
        timestamps = _session_rate_store.get(session_id, [])
        timestamps = [t for t in timestamps if now - t < _SESSION_RATE_WINDOW]
        if len(timestamps) >= _SESSION_RATE_LIMIT:
            _session_rate_store[session_id] = timestamps
            return False
        timestamps.append(now)
        _session_rate_store[session_id] = timestamps
        return True


def _check_ip_rate(ip: str) -> bool:
    if not ip:
        return True
    now = time.time()
    with _ip_rate_lock:
        timestamps = _ip_rate_store.get(ip, [])
        timestamps = [t for t in timestamps if now - t < IP_RATE_WINDOW]
        if len(timestamps) >= IP_RATE_LIMIT:
            _ip_rate_store[ip] = timestamps
            return False
        timestamps.append(now)
        _ip_rate_store[ip] = timestamps
        return True


def check_input(text: str, session_id: str, ip: str = "") -> GuardrailResult:
    if not _SESSION_ID_RE.match(session_id):
        return GuardrailResult(allowed=False, reason="Invalid session ID.")

    text = text.strip()
    if not MIN_INPUT_LENGTH <= len(text) <= MAX_INPUT_LENGTH:
        return GuardrailResult(
            allowed=False,
            reason=f"Message must be between {MIN_INPUT_LENGTH} and {MAX_INPUT_LENGTH} characters."
        )

    for pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            return GuardrailResult(
                allowed=False,
                reason="I'm here to help with your home service needs. What can Rex help you with today?"
            )

    if not _check_session_rate(session_id):
        return GuardrailResult(
            allowed=False,
            reason="You've sent a lot of messages in a short time. Please wait a moment and try again."
        )

    if not _check_ip_rate(ip):
        return GuardrailResult(
            allowed=False,
            reason="Too many requests from your location. Please try again in a few minutes."
        )

    return GuardrailResult(allowed=True, cleaned_input=text)


def check_output(text: str) -> tuple[bool, str]:
    if not text or len(text.strip()) < 5:
        return False, "I'm having trouble with that one — please try again or call us at (540) 412-7800."
    if len(text) > MAX_OUTPUT_LENGTH:
        truncated = text[:MAX_OUTPUT_LENGTH]
        last_space = truncated.rfind(" ")
        text = truncated[:last_space] + "…"
    return True, text
