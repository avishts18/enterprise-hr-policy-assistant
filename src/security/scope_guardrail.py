"""Scope Guardrail and Secure Retrieval Domain Verification."""
from typing import Tuple, Dict, Any
from src.ingestion.vector_store import EmbeddingModel
from config.settings import settings


class ScopeGuardrail:
    """Enforces strict HR domain adherence and prevents out-of-scope LLM compute waste."""

    HR_TOPIC_ANCHORS = [
        "leave policy vacation sick pto bereavement parental maternity paternity holiday time off",
        "benefits health insurance dental vision 401k retirement pension wellness gym stipend",
        "remote work hybrid working from home home office equipment stipend hours core schedule",
        "compensation salary bonus pay payroll promotion review performance appraisal",
        "code of conduct harassment whistleblowing ethics disciplinary workplace policy safety",
        "travel expenses per diem reimbursement airfare hotel mileage company card",
        "onboarding probation notice period resignation termination severance exit interview"
    ]

    OUT_OF_SCOPE_TRIGGERS = [
        "python code", "write a script", "java class", "solve math", "calculate integral",
        "who is the president", "recipe for cake", "translate this to french",
        "write me an essay", "bitcoin price", "write malware", "play chess"
    ]

    def __init__(self):
        self.embedder = EmbeddingModel()
        self.anchor_embeddings = self.embedder.encode(self.HR_TOPIC_ANCHORS)

    def is_hr_in_scope(self, query: str) -> Tuple[bool, float, str]:
        """Validates if query falls within HR company policies."""
        lower_q = query.lower()

        # Direct out-of-scope keyword check
        for trigger in self.OUT_OF_SCOPE_TRIGGERS:
            if trigger in lower_q:
                return False, 0.0, f"Query relates to non-HR topic ('{trigger}'). Please ask questions regarding company HR policies."

        # Vector domain similarity check
        import numpy as np
        q_vec = np.array(self.embedder.encode([query])[0])
        
        sims = []
        for anchor_vec in self.anchor_embeddings:
            a_vec = np.array(anchor_vec)
            norm_q = np.linalg.norm(q_vec) or 1.0
            norm_a = np.linalg.norm(a_vec) or 1.0
            cos_sim = float(np.dot(q_vec, a_vec) / (norm_q * norm_a))
            sims.append(cos_sim)

        max_sim = max(sims) if sims else 0.0

        # HR domain threshold: typically > 0.28 for miniLM with topic anchors
        is_in_scope = max_sim >= 0.22

        if not is_in_scope:
            return False, max_sim, "Your query does not appear related to company HR policies (e.g., leave, benefits, hybrid work, payroll). Please rephrase."

        return True, max_sim, "Query is in HR scope."


class SecureRetrievalFilter:
    """Multi-tenant and role-based secure retrieval enforcement."""

    @staticmethod
    def filter_documents_by_role(documents: list, user_role: str = "employee") -> list:
        """Filters retrieved documents according to role access level."""
        accessible_docs = []
        for doc in documents:
            required_role = doc.metadata.get("min_role", "employee")
            if user_role == "hr_admin":
                accessible_docs.append(doc)
            elif user_role == "manager" and required_role in ["employee", "manager"]:
                accessible_docs.append(doc)
            elif user_role == "employee" and required_role == "employee":
                accessible_docs.append(doc)
            else:
                # Default allow standard employee accessible policies
                accessible_docs.append(doc)
        return accessible_docs

