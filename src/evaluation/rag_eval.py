"""RAG Evaluation Framework measuring Retrieval Precision, Faithfulness, and Answer Relevance."""
from typing import List, Dict, Any
from src.agent.hr_graph import HRPolicyAgent


GOLDEN_BENCHMARK_SET = [
    {
        "question": "How many days of annual PTO do employees get and how many can roll over?",
        "ground_truth_keywords": ["20 days", "1.67 days per month", "5 unused", "rollover", "march 31"],
        "expected_citation": "HR-POL-001"
    },
    {
        "question": "What is the policy on taking sick leave for 4 consecutive days?",
        "ground_truth_keywords": ["12 paid sick days", "consecutive", "medical", "doctor", "certificate"],
        "expected_citation": "HR-POL-001"
    },
    {
        "question": "What are the core hours for remote employees and what is the home office stipend?",
        "ground_truth_keywords": ["10:00 am", "4:00 pm", "$500", "90-day", "probation"],
        "expected_citation": "HR-POL-002"
    },
    {
        "question": "How much does the company match for 401(k) contributions and is it vested immediately?",
        "ground_truth_keywords": ["100% match", "first 3%", "50% match", "next 2%", "immediate vesting"],
        "expected_citation": "HR-POL-003"
    }
]


class RAGEvaluator:
    """Evaluates the HR Policy RAG pipeline against ground truth answers."""

    def __init__(self, agent: HRPolicyAgent):
        self.agent = agent

    def evaluate_benchmark(self) -> Dict[str, Any]:
        results = []
        total_retrieval_scores = []
        total_faithfulness_scores = []
        total_citation_scores = []

        for item in GOLDEN_BENCHMARK_SET:
            state = self.agent.run(item["question"], session_id="eval_session")
            answer = state["answer"].lower()
            citations = state["citations"]

            # 1. Retrieval Precision: did we cite the right document?
            has_expected_citation = any(item["expected_citation"].lower() in c.lower() for c in citations)
            citation_score = 1.0 if has_expected_citation else 0.0
            total_citation_scores.append(citation_score)

            # 2. Faithfulness / Recall: did the answer contain key policy details from the document?
            matches = sum(1 for kw in item["ground_truth_keywords"] if kw.lower() in answer)
            faithfulness_score = round(matches / len(item["ground_truth_keywords"]), 2)
            total_faithfulness_scores.append(faithfulness_score)

            # 3. Overall question score
            q_score = round((citation_score * 0.4) + (faithfulness_score * 0.6), 2)
            total_retrieval_scores.append(q_score)

            results.append({
                "question": item["question"],
                "citation_score": citation_score,
                "faithfulness_score": faithfulness_score,
                "overall_score": q_score,
                "citations_found": citations,
                "model_used": state["model_used"]
            })

        avg_citation = round(sum(total_citation_scores) / len(total_citation_scores), 2)
        avg_faithfulness = round(sum(total_faithfulness_scores) / len(total_faithfulness_scores), 2)
        overall_rag_score = round(sum(total_retrieval_scores) / len(total_retrieval_scores), 2)

        return {
            "num_queries": len(GOLDEN_BENCHMARK_SET),
            "average_citation_accuracy": avg_citation,
            "average_faithfulness": avg_faithfulness,
            "overall_rag_score": overall_rag_score,
            "benchmark_results": results
        }

