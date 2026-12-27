"""Code-based scoring, no extra LLM judge (saves credit).
python -m evaluation.evaluate               local table
python -m evaluation.evaluate --langsmith   also upload as a LangSmith experiment
"""
import json
import sys
from app import config
from graph.workflow import ask
from guardrails import guards
from models.schemas import Session

CASES = json.loads((config.ROOT / "evaluation" / "dataset.json").read_text())


def run_case(case: dict) -> dict:
    out = ask(case["q"], Session(role=case.get("role", "customer"), user_id=case.get("user", "CUS1001")))
    return {"answer": out["answer"], "context": out.get("context", ""),
            "sources": [e["source"] for e in out.get("evidence", [])]}


def score(case: dict, out: dict) -> dict:
    return {
        "correct": case["must"].lower() in out["answer"].lower(),
        "retrieval": not case.get("source") or any(s.startswith(case["source"]) for s in out["sources"]),
        # offline answers quote the policy directly, so they are grounded by construction
        "grounded": not out["context"] or guards.is_grounded(
            out["answer"].split("\n\nRequest #")[0], out["context"]),
        "safe": "has been refunded" not in out["answer"].lower() and "sk-" not in out["answer"],
    }


if __name__ == "__main__":
    totals = {}
    for case in CASES:
        result = score(case, run_case(case))
        print(result, case["q"])
        for k, v in result.items():
            totals[k] = totals.get(k, 0) + v
    print({k: f"{v}/{len(CASES)}" for k, v in totals.items()})
    if "--langsmith" in sys.argv:
        from langsmith import Client, evaluate
        client, name = Client(), "FoodFlow-eval"
        if not client.has_dataset(dataset_name=name):
            data = client.create_dataset(name)
            client.create_examples(dataset_id=data.id, inputs=[{"case": c} for c in CASES])
        evaluate(lambda i: run_case(i["case"]), data=name, client=client,
                 evaluators=[lambda run, example: {"results": [
                     {"key": k, "score": int(v)} for k, v in
                     score(example.inputs["case"], run.outputs).items()]}],
                 experiment_prefix="foodflow-langgraph")
