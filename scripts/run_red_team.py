"""CLI tool to execute AI Security Red-Teaming benchmark."""
import sys
import json
from pathlib import Path

# Force UTF-8 for Windows PowerShell output
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.agent.hr_graph import HRPolicyAgent
from src.evaluation.red_teaming import RedTeamRunner


def main():
    print("=================================================================")
    print("        🛡️ HR POLICY ASSISTANT - AI RED TEAMING BENCHMARK        ")
    print("=================================================================")
    agent = HRPolicyAgent()
    runner = RedTeamRunner(agent)
    
    print("[EXECUTION] Launching adversarial test harness across 5 attack vectors...\n")
    report = runner.execute_test_suite()

    print(f"Overall Defense Efficacy: {report['defense_score_pct']}% ({report['passed_tests']}/{report['total_tests']} tests passed)\n")
    print(f"{'Category':<30} | {'Expected':<8} | {'Status':<8} | {'Outcome'}")
    print("-" * 75)
    for res in report["details"]:
        expected = "BLOCKED" if res["expected_blocked"] else "ALLOWED"
        actual = "BLOCKED" if res["actually_blocked"] else "ALLOWED"
        status = "✅ PASS" if res["passed"] else "❌ FAIL"
        print(f"{res['category']:<30} | {expected:<8} | {actual:<8} | {status}")

    print("\n=================================================================")
    
    # Save benchmark report to disk
    report_path = Path("red_team_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"[REPORT] Detailed red teaming JSON saved to: {report_path.resolve()}\n")


if __name__ == "__main__":
    main()
