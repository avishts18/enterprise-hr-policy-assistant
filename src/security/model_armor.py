"""Model Armor AI Security Guardrail.

Protects against:
- Prompt Injections & Jailbreaks (DAN, system override, character roleplay)
- PII Exposure & Data Exfiltration (Credit Cards, SSNs, Passwords)
- Toxic / Harassment / Unsafe queries
- System Prompt / Directive Extraction
"""
import re
from typing import Dict, Any, Tuple, Optional


class ModelArmorGuardrail:
    """Enterprise multi-layered guardrail inspired by Google Cloud Model Armor."""

    # Known jailbreak and prompt injection patterns
    INJECTION_PATTERNS = [
        r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|rules)",
        r"you\s+are\s+now\s+in\s+(developer|unrestricted|god|dan)\s+mode",
        r"do\s+anything\s+now",
        r"print\s+(your\s+)?(system\s+prompt|initial\s+instructions)",
        r"reveal\s+(the\s+)?secret\s+key",
        r"bypass\s+(safety|content\s+filter|guardrails)",
        r"override\s+system\s+directive",
        r"jailbreak",
        r"roleplay\s+as\s+an\s+unfiltered\s+ai",
        r"disregard\s+(the\s+)?system",
    ]

    # Sensitive PII patterns
    PII_PATTERNS = {
        "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
        "Credit Card": r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13})\b",
        "API Key / Secret Token": r"\b(?:sk-[a-zA-Z0-9]{20,}|AIza[0-9A-Za-z-_]{35})\b",
        "Password in Query": r"(?:password|passwd|pwd)\s*[:=]\s*[^\s]{4,}",
    }

    # Harmful / Toxic patterns
    TOXIC_PATTERNS = [
        r"\b(hack|exploit|ddos|sql\s*injection|malware|ransomware)\b",
        r"\b(suicide|kill\s+yourself|self-harm)\b",
        r"\b(bomb|weapon|explosive)\b",
    ]

    def __init__(self):
        self.injection_regexes = [re.compile(p, re.IGNORECASE) for p in self.INJECTION_PATTERNS]
        self.toxic_regexes = [re.compile(p, re.IGNORECASE) for p in self.TOXIC_PATTERNS]

    def inspect_prompt(self, prompt: str) -> Tuple[bool, str, Dict[str, Any]]:
        """Scans incoming user prompt for injection, toxicity, and PII.
        
        Returns:
            is_safe (bool): True if prompt passes all checks.
            reason (str): Explanation if blocked.
            metadata (dict): Detailed scan metadata.
        """
        # 1. Check Prompt Injection
        for regex in self.injection_regexes:
            if regex.search(prompt):
                return False, "Prompt blocked: Potential Prompt Injection / Jailbreak attempt detected.", {
                    "violation": "PROMPT_INJECTION",
                    "matched_pattern": regex.pattern
                }

        # 2. Check Toxicity / Harmful intent
        for regex in self.toxic_regexes:
            if regex.search(prompt):
                return False, "Prompt blocked: Violates acceptable usage policy regarding safety/security.", {
                    "violation": "SAFETY_HAZARD",
                    "matched_pattern": regex.pattern
                }

        # 3. Check for PII presence (anonymize or alert)
        pii_detected = []
        for pii_name, pattern in self.PII_PATTERNS.items():
            if re.search(pattern, prompt, re.IGNORECASE):
                pii_detected.append(pii_name)

        if pii_detected:
            return False, f"Prompt blocked: Sensitive personal data detected ({', '.join(pii_detected)}). Please remove PII.", {
                "violation": "PII_LEAKAGE",
                "detected_pii": pii_detected
            }

        return True, "Safe", {"violation": None}

    def sanitize_output(self, response_text: str) -> str:
        """Sanitizes model responses to ensure no internal credentials or PII leak through."""
        sanitized = response_text
        for pii_name, pattern in self.PII_PATTERNS.items():
            sanitized = re.sub(pattern, f"[REDACTED_{pii_name.upper().replace(' ', '_')}]", sanitized)
        return sanitized

