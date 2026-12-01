"""Intuitive Conversational Intent Detection for HR Policy Assistant."""
import re
from typing import Tuple, Optional


class IntentType:
    GREETING = "GREETING"
    FAREWELL = "FAREWELL"
    GRATITUDE = "GRATITUDE"
    IDENTITY = "IDENTITY"
    ACKNOWLEDGMENT = "ACKNOWLEDGMENT"
    HR_QUERY = "HR_QUERY"
    OUT_OF_SCOPE = "OUT_OF_SCOPE"


class IntentDetector:
    """Robust conversational intent detector for greetings, pleasantries, identity, and farewells."""

    HR_KEYWORDS = [
        "policy", "policies", "leave", "pto", "vacation", "sick", "holiday",
        "benefit", "benefits", "insurance", "401k", "401(k)", "stipend", "reimburse",
        "reimbursement", "remote", "hybrid", "office", "abroad", "expense", "expenses",
        "per diem", "allowance", "conduct", "harassment", "travel", "flight", "hotel",
        "salary", "pay", "payroll", "bonus", "parental", "maternity", "paternity",
        "bereavement", "doctor", "medical", "probation", "core hours", "schedule"
    ]

    GREETINGS_PATTERN = r"\b(hi|hello|hey|hiya|howdy|good\s+(morning|afternoon|evening|day)|greetings|how\s+are\s+you|what('s|\s+is)\s+up)\b"
    FAREWELLS_PATTERN = r"\b(bye|goodbye|see\s+ya|see\s+you|take\s+care|exit|quit|signing\s+off|logging\s+off|done\s+for\s+today|have\s+a\s+(good|great|nice)\s+(day|night|weekend))\b"
    GRATITUDE_PATTERN = r"\b(thank\s+you|thanks|thx|appreciate\s+it|many\s+thanks|grateful)\b"
    IDENTITY_PATTERN = r"\b(who\s+are\s+you|what\s+is\s+your\s+name|what\s+can\s+you\s+do|what\s+are\s+your\s+capabilities|how\s+can\s+you\s+help)\b"
    ACKS_PATTERN = r"^(ok|okay|k|alright|got\s+it|understood|cool|sure|great|perfect|awesome|sounds\s+good|makes\s+sense|noted)[\s!.]*$"

    def __init__(self):
        self.re_greeting = re.compile(self.GREETINGS_PATTERN, re.IGNORECASE)
        self.re_farewell = re.compile(self.FAREWELLS_PATTERN, re.IGNORECASE)
        self.re_gratitude = re.compile(self.GRATITUDE_PATTERN, re.IGNORECASE)
        self.re_identity = re.compile(self.IDENTITY_PATTERN, re.IGNORECASE)
        self.re_acks = re.compile(self.ACKS_PATTERN, re.IGNORECASE)

    def _has_hr_question(self, text: str) -> bool:
        lower = text.lower()
        has_keyword = any(kw in lower for kw in self.HR_KEYWORDS)
        # If it has an HR keyword and is longer than a simple greeting/phrase, treat as HR query
        if has_keyword and len(lower.split()) >= 3:
            return True
        return False

    def detect_intent(self, text: str) -> Tuple[str, Optional[str]]:
        """Classifies input into a conversational intent or general query.
        
        Returns:
            intent_type: One of IntentType constants
            natural_reply: Pre-computed natural reply if conversational, else None
        """
        clean = text.strip()

        # If it contains substantive HR policy questions, ALWAYS prioritize HR_QUERY!
        if self._has_hr_question(clean):
            return IntentType.HR_QUERY, None

        # 1. Identity / Capability check
        if self.re_identity.search(clean):
            return (
                IntentType.IDENTITY,
                "Hello! I'm your Enterprise HR Policy Assistant. I'm here to provide accurate, "
                "source-cited answers to your questions about company policies — including "
                "PTO, sick leave, hybrid & remote work, health benefits, 401(k), travel expenses, "
                "and our code of conduct. How can I assist you today?"
            )

        # 2. Farewell / Exit check
        if self.re_farewell.search(clean):
            return (
                IntentType.FAREWELL,
                "You're very welcome! Have a wonderful rest of your day. "
                "Feel free to reach out anytime you have questions about company policies. Goodbye!"
            )

        # 3. Gratitude check
        if self.re_gratitude.search(clean):
            return (
                IntentType.GRATITUDE,
                "You're welcome! I'm glad I could help. Let me know if you need anything else regarding company policies!"
            )

        # 4. Greeting check (e.g. "hi", "hello assistant!", "good morning", "hey there")
        if self.re_greeting.search(clean):
            return (
                IntentType.GREETING,
                "Hello! How can I assist you with your company HR policies and benefits today?"
            )

        # 5. Acknowledgment check (e.g. "ok", "got it", "sounds good")
        if self.re_acks.search(clean):
            return (
                IntentType.ACKNOWLEDGMENT,
                "Glad that helped! Feel free to ask if you have any more questions."
            )

        return IntentType.HR_QUERY, None
