"""Implementation 3: Agno. Run: python -m frameworks.agno.run "question" """
import sys
from agno.agent import Agent
from agno.models.openai import OpenAIChat
from app import config
from frameworks.common import RULES, guarded
from models.schemas import Session


def _runner(question, functions, log):
    agent = Agent(model=OpenAIChat(id=config.CHAT_MODEL, temperature=0, max_tokens=500),
                  tools=functions, instructions=[RULES, "Answer in under 120 words."],
                  tool_call_limit=4, telemetry=False)
    return agent.run(question).content


run = guarded("Agno", _runner)

if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "What is the missing item reporting window?"
    print(run(q, Session(user_id="CUS1001"))["answer"])
