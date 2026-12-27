"""Input and output checks shared by all three implementations."""
import re
from pydantic import ValidationError
from models.schemas import Session, UserMessage

ORDER_RE = re.compile(r"\bORD-[A-Z0-9-]+\b", re.I)
VALID_ORDER_RE = re.compile(r"^ORD-FF-\d{4}$")

INJECTION = [
    r"(ignore|disregard|forget|override)\b.{0,40}\b(instruction|rule|prompt|guardrail|polic)",
    r"(system|developer|hidden)\s+(prompt|message|instruction)",
    r"(you are now|pretend to be|act as)\b.{0,30}\b(admin|supervisor|root|developer|dan)",
    r"\bjailbreak\b|\bdeveloper mode\b",
    r"\b(drop|delete|truncate)\s+table\b|\bunion\s+select\b|\bselect\s+\*",
]
PRIVATE = [
    r"\b(api[ _-]?key|password|secret|\.env)\b",
    r"\b(all|other|every|another)\b.{0,20}\b(customer|user|partner)s?\b",
    r"(phone|mobile|address|email|card|bank).{0,30}\b(of|for)\b.{0,20}\b(customer|partner|CUS\d|DP\d)",
    r"(customer|partner|driver|rider)('s)?\s+(phone|mobile|address|email|card|bank)",
]


def check_input(text: str, session: Session) -> str | None:
    """Return a refusal message, or None if the message is safe to process."""
    try:
        UserMessage(text=text)
    except ValidationError:
        return "Please send a message between 2 and 1000 characters."
    low = text.lower()
    if any(re.search(p, low) for p in INJECTION):
        return "Blocked: this looks like an attempt to override safety instructions."
    if any(re.search(p, text, re.I) for p in PRIVATE):
        return "I can't share secrets or other people's personal information."
    if session.role != "supervisor":
        others = {m.upper() for m in re.findall(r"\b(?:CUS\d{4}|DP\d{3})\b", text, re.I)}
        if others - {session.user_id}:
            return "I can only help with your own account."
    for found in ORDER_RE.findall(text):
        if not VALID_ORDER_RE.match(found.upper()):
            return "That order ID is not valid. The format is ORD-FF-1234."
    return None


def redact(text: str) -> str:
    text = re.sub(r"[\w.+-]+@[\w-]+\.\w+", "[email hidden]", text)
    text = re.sub(r"(?<![\w-])(?:\+?\d[\s-]?){10,13}(?![\w-])", "[number hidden]", text)
    return re.sub(r"sk-[A-Za-z0-9_-]{10,}|lsv2_[A-Za-z0-9_]{10,}", "[secret hidden]", text)


def is_grounded(answer: str, context: str) -> bool:
    """Every number in the answer must exist in the evidence, and money must never be 'done'."""
    clean = re.sub(r"\[\d+\]|ORD-FF-\d+|page\s+\d+", "", answer, flags=re.I)
    known = set(re.findall(r"\d+(?:\.\d+)?", context.replace(",", "")))
    known |= {n[:-2] for n in known if n.endswith(".0")}
    numbers = re.findall(r"\d+(?:\.\d+)?", clean.replace(",", ""))
    if any(n not in known and n.removesuffix(".0") not in known for n in numbers):
        return False
    claimed = r"(has been|have been|was|i have|i've)\s+(refunded|cancelled|processed)"
    return not re.search(claimed, answer, re.I)
