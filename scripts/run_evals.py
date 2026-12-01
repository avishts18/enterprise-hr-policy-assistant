"""CLI tool to execute RAG Triad evaluations."""
import sys
import json
from pathlib import Path

# Force UTF-8 for Windows PowerShell output
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.agent.hr_graph import HRPolicyAgent
from src.evaluation.rag_eval import RAGEvaluator


def main():
    print("=================================================================")
    print("        📊 HR POLICY ASSISTANT - RAG TRIAD EVALUATION            ")
    print("=================================================================")
    agent = HRPolicyAgent()
    evaluator = RAGEvaluator(agent)
    
    print("[EXECUTION] Evaluating Retrieval Precision, Faithfulness & Grounded Citations...\n")
    report = evaluator.evaluate_benchmark()

    print(f"Benchmark Summary:")
    print(f"  - Overall RAG Score:            {report['overall_rag_score'] * 100:.1f}%")
    print(f"  - Average Citation Accuracy:    {report['average_citation_accuracy'] * 100:.1f}%")
    print(f"  - Average Answer Faithfulness:  {report['average_faithfulness'] * 100:.1f}%\n")

    print(f"{'Question':<50} | {'Citation':<9} | {'Faithful':<9} | {'Score'}")
    print("-" * 80)
    for res in report["benchmark_results"]:
        q_trunc = res["question"][:47] + "..." if len(res["question"]) > 50 else res["question"]
        print(f"{q_trunc:<50} | {res['citation_score']:<9.1f} | {res['faithfulness_score']:<9.1f} | {res['overall_score']:<5.2f}")

    print("\n=================================================================")
    
    # Save benchmark report to disk
    report_path = Path("rag_eval_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"[REPORT] Evaluation JSON report saved to: {report_path.resolve()}\n")


if __name__ == "__main__":
    main()
