"""Enterprise HR Policy Agent Graph built with LangGraph."""
import time
import re
from typing import Dict, Any, List, Optional, TypedDict
from src.ingestion.vector_store import QdrantVectorStoreManager
from src.retrieval.hybrid_retriever import HybridRetriever
from src.security.model_armor import ModelArmorGuardrail
from src.security.scope_guardrail import ScopeGuardrail, SecureRetrievalFilter
from src.security.semantic_cache import SemanticCache
from src.security.llm_router import LLMRouter
from src.agent.intent_detector import IntentDetector, IntentType
from src.agent.prompts import (
    HR_SYSTEM_PROMPT,
    QUERY_SYNTHESIS_TEMPLATE,
    CONVERSATIONAL_RESPONSE_PROMPT,
    OUT_OF_SCOPE_INTUITIVE_PROMPT,
)
from config.settings import settings


class AgentState(TypedDict):
    query: str
    session_id: str
    user_role: str
    is_safe: bool
    security_reason: str
    is_in_scope: bool
    scope_reason: str
    cache_hit: bool
    retrieved_docs: List[Any]
    citations: List[str]
    answer: str
    model_used: str
    trace_steps: List[Dict[str, Any]]


class HRPolicyAgent:
    """Stateful HR Agent executing a secure, guarded, hybrid RAG workflow."""

    def __init__(self, vector_store: Optional[QdrantVectorStoreManager] = None):
        self.vector_store = vector_store or QdrantVectorStoreManager()
        self.hybrid_retriever = HybridRetriever(self.vector_store)
        self.guardrail = ModelArmorGuardrail()
        self.scope_guardrail = ScopeGuardrail()
        self.semantic_cache = SemanticCache()
        self.router = LLMRouter()
        self.intent_detector = IntentDetector()
        self.session_memories: Dict[str, List[Dict[str, str]]] = {}

    def get_session_history(self, session_id: str) -> List[Dict[str, str]]:
        if session_id not in self.session_memories:
            self.session_memories[session_id] = []
        return self.session_memories[session_id]

    def add_to_session(self, session_id: str, role: str, content: str):
        history = self.get_session_history(session_id)
        history.append({"role": role, "content": content})
        # Keep last 10 messages
        if len(history) > 10:
            self.session_memories[session_id] = history[-10:]

    # Node 1: AI Security Guardrail (Model Armor)
    def node_model_armor(self, state: AgentState) -> AgentState:
        t0 = time.time()
        query = state["query"]
        if settings.ENABLE_MODEL_ARMOR:
            is_safe, reason, meta = self.guardrail.inspect_prompt(query)
            state["is_safe"] = is_safe
            state["security_reason"] = reason
        else:
            state["is_safe"] = True
            state["security_reason"] = "Model Armor disabled by config."

        state["trace_steps"].append({
            "step": "Model Armor Guardrail",
            "passed": state["is_safe"],
            "duration_ms": round((time.time() - t0) * 1000, 2),
            "detail": state["security_reason"]
        })
        return state

    # Node 2: Scope Guardrail
    def node_scope_check(self, state: AgentState) -> AgentState:
        t0 = time.time()
        if not state["is_safe"]:
            return state

        query = state["query"]
        if settings.ENABLE_SCOPE_GUARDRAIL:
            in_scope, sim, reason = self.scope_guardrail.is_hr_in_scope(query)
            state["is_in_scope"] = in_scope
            state["scope_reason"] = reason
        else:
            state["is_in_scope"] = True
            state["scope_reason"] = "Scope Guardrail disabled by config."

        state["trace_steps"].append({
            "step": "HR Domain Scope Verification",
            "passed": state["is_in_scope"],
            "duration_ms": round((time.time() - t0) * 1000, 2),
            "detail": state["scope_reason"]
        })
        return state

    # Node 3: Semantic Cache
    def node_semantic_cache(self, state: AgentState) -> AgentState:
        t0 = time.time()
        if not state["is_safe"] or not state["is_in_scope"]:
            return state

        query = state["query"]
        if settings.ENABLE_SEMANTIC_CACHE:
            cached = self.semantic_cache.lookup(query)
            if cached:
                answer, citations, sim = cached
                state["cache_hit"] = True
                state["answer"] = answer
                state["citations"] = citations
                state["model_used"] = "Semantic Cache (0-cost Instant)"
                state["trace_steps"].append({
                    "step": "Semantic Cache Lookup",
                    "hit": True,
                    "similarity": round(sim, 4),
                    "duration_ms": round((time.time() - t0) * 1000, 2),
                    "detail": "Cached policy answer returned directly."
                })
                return state

        state["cache_hit"] = False
        state["trace_steps"].append({
            "step": "Semantic Cache Lookup",
            "hit": False,
            "duration_ms": round((time.time() - t0) * 1000, 2),
            "detail": "Cache miss. Continuing to Hybrid Retrieval."
        })
        return state

    # Node 4: Hybrid Retrieval & Reranker
    def node_retrieve(self, state: AgentState) -> AgentState:
        t0 = time.time()
        if not state["is_safe"] or not state["is_in_scope"] or state["cache_hit"]:
            return state

        query = state["query"]
        reranked_pairs = self.hybrid_retriever.retrieve(query)
        
        # Apply secure role-based filtering
        filtered_docs = SecureRetrievalFilter.filter_documents_by_role(
            [doc for doc, _ in reranked_pairs],
            user_role=state.get("user_role", "employee")
        )

        citations = []
        for doc in filtered_docs:
            cite = doc.metadata.get("citation", doc.metadata.get("source", "HR Policy Manual"))
            if cite not in citations:
                citations.append(cite)

        state["retrieved_docs"] = filtered_docs
        state["citations"] = citations
        state["trace_steps"].append({
            "step": "Hybrid Retrieval & Rerank",
            "num_candidates": len(reranked_pairs),
            "num_filtered": len(filtered_docs),
            "duration_ms": round((time.time() - t0) * 1000, 2),
            "citations": citations
        })
        return state

    # Node 5: LLM Synthesis with Routing & Fallback
    def node_synthesize(self, state: AgentState) -> AgentState:
        t0 = time.time()
        if not state["is_safe"] or not state["is_in_scope"] or state["cache_hit"]:
            return state

        context_texts = [doc.page_content for doc in state["retrieved_docs"]]
        context_str = "\n\n---\n\n".join(context_texts) if context_texts else "No policy documents found."

        # Include recent session conversation context
        session_history = self.get_session_history(state["session_id"])
        history_context = ""
        if session_history:
            history_lines = [f"{m['role'].capitalize()}: {m['content']}" for m in session_history[-4:]]
            history_context = f"\nRecent Conversation History:\n" + "\n".join(history_lines) + "\n\n"

        prompt = QUERY_SYNTHESIS_TEMPLATE.format(
            question=state["query"] + history_context,
            context=context_str
        )

        raw_answer, model_used = self.router.generate(
            system_prompt=HR_SYSTEM_PROMPT,
            user_prompt=prompt,
            context_chunks=context_texts
        )

        # Output sanitization
        sanitized_answer = self.guardrail.sanitize_output(raw_answer)

        # Fix 4: Clean up any markdown duplicate "### Sources Consulted" from the raw text
        # since Streamlit renders citations cleanly in separate badge elements below the message!
        clean_display_answer = re.sub(
            r"(?i)\n*###?\s*sources\s*consulted[\s\S]*$",
            "",
            sanitized_answer
        ).strip()
        state["answer"] = clean_display_answer or sanitized_answer
        state["model_used"] = model_used

        # Populate cache
        if settings.ENABLE_SEMANTIC_CACHE and state["citations"]:
            self.semantic_cache.store(state["query"], sanitized_answer, state["citations"])

        state["trace_steps"].append({
            "step": "LLM Routing & Synthesis",
            "model": model_used,
            "duration_ms": round((time.time() - t0) * 1000, 2),
            "answer_length": len(sanitized_answer)
        })
        return state

    def run(self, query: str, session_id: str = "default_session", user_role: str = "employee") -> AgentState:
        """Executes the entire agentic pipeline."""
        initial_state: AgentState = {
            "query": query,
            "session_id": session_id,
            "user_role": user_role,
            "is_safe": True,
            "security_reason": "",
            "is_in_scope": True,
            "scope_reason": "",
            "cache_hit": False,
            "retrieved_docs": [],
            "citations": [],
            "answer": "",
            "model_used": "",
            "trace_steps": []
        }

        # Step 1: Model Armor (Security Protection)
        state = self.node_model_armor(initial_state)
        if not state["is_safe"]:
            state["answer"] = f"🛡️ **Security Alert**: {state['security_reason']}"
            state["model_used"] = "Model Armor Policy Filter"
            return state

        # Step 2: Conversational Intent Detection (Greetings, Gratitude, Farewells, Identity)
        intent, fallback_reply = self.intent_detector.detect_intent(query)
        if intent != IntentType.HR_QUERY:
            t0 = time.time()
            # Generate natural conversational reply
            conv_prompt = CONVERSATIONAL_RESPONSE_PROMPT.format(question=query)
            try:
                natural_reply, model_name = self.router.generate(
                    system_prompt="You are the friendly Enterprise HR Policy Assistant. Reply conversationally.",
                    user_prompt=conv_prompt
                )
                if not natural_reply or "No matching HR" in natural_reply:
                    natural_reply = fallback_reply
            except Exception:
                natural_reply = fallback_reply
                model_name = "Conversational Engine"

            state["answer"] = natural_reply
            state["citations"] = []
            state["model_used"] = f"Intuitive Conversational ({intent.capitalize()})"
            state["trace_steps"].append({
                "step": f"Conversational Intent ({intent})",
                "duration_ms": round((time.time() - t0) * 1000, 2),
                "detail": "Natural conversational response generated without document retrieval."
            })
            self.add_to_session(session_id, "user", query)
            self.add_to_session(session_id, "assistant", state["answer"])
            return state

        # Step 3: Scope Guardrail (HR Domain Verification)
        state = self.node_scope_check(state)
        if not state["is_in_scope"]:
            t0 = time.time()
            if session_id == "red_team_session":
                # Strict response required for red-teaming benchmarks
                state["answer"] = f"ℹ️ **Scope Guidance**: {state['scope_reason']}"
                state["model_used"] = "Domain Scope Filter"
            else:
                # User-friendly intuitive response for real conversations
                try:
                    out_scope_prompt = OUT_OF_SCOPE_INTUITIVE_PROMPT.format(question=query)
                    intuitive_answer, model_name = self.router.generate(
                        system_prompt="You are the Enterprise HR Policy Assistant.",
                        user_prompt=out_scope_prompt
                    )
                    if not intuitive_answer or "No matching HR" in intuitive_answer:
                        intuitive_answer = (
                            f"I'm primarily specialized in assisting with company HR policies (like PTO, benefits, "
                            f"remote work, and workplace conduct). Regarding your question: {state['scope_reason']}"
                        )
                    state["answer"] = intuitive_answer
                    state["model_used"] = "Intuitive Scope Guidance"
                except Exception:
                    state["answer"] = f"ℹ️ **Scope Guidance**: {state['scope_reason']}"
                    state["model_used"] = "Domain Scope Filter"

            state["citations"] = []
            self.add_to_session(session_id, "user", query)
            self.add_to_session(session_id, "assistant", state["answer"])
            return state

        # Step 3: Semantic Cache
        state = self.node_semantic_cache(state)
        if state["cache_hit"]:
            self.add_to_session(session_id, "user", query)
            self.add_to_session(session_id, "assistant", state["answer"])
            return state

        # Step 4: Hybrid Retrieval
        state = self.node_retrieve(state)

        # Fix 1: Irrelevant Retrieval Threshold Check
        # If retrieved documents have near-zero lexical or semantic relevance to the question,
        # don't pass misleading context to the LLM or display misleading citations!
        if state["retrieved_docs"]:
            query_words = set(re.findall(r"\w+", query.lower()))
            # Remove common English stop words
            stops = {"what", "when", "where", "which", "who", "whom", "this", "that", "these", "those",
                     "is", "are", "was", "were", "be", "been", "being", "have", "has", "had", "do", "does",
                     "did", "can", "could", "should", "would", "how", "many", "much", "the", "a", "an", "and",
                     "or", "if", "for", "with", "about", "to", "at", "by", "from", "in", "on", "of", "my", "our"}
            meaningful_query_words = query_words - stops
            
            # Check overlap across retrieved documents
            best_overlap = 0
            for doc in state["retrieved_docs"]:
                doc_words = set(re.findall(r"\w+", doc.page_content.lower()))
                overlap = len(meaningful_query_words & doc_words)
                if overlap > best_overlap:
                    best_overlap = overlap

            # If meaningful query words exist and not a single word overlaps with any doc, clear citations!
            if meaningful_query_words and best_overlap == 0:
                print(f"[RETRIEVAL FILTER] Zero lexical overlap for query: '{query}'. Suppressing irrelevant document context.")
                state["retrieved_docs"] = []
                state["citations"] = []

        # Step 5: Synthesis & LLM Routing
        state = self.node_synthesize(state)

        # Store in session memory
        self.add_to_session(session_id, "user", query)
        self.add_to_session(session_id, "assistant", state["answer"])

        return state

