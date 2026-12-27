import os
import tempfile

# Tests run offline, on a temporary database, and cost nothing.
os.environ["OPENAI_API_KEY"] = ""
os.environ["LANGSMITH_API_KEY"] = ""
os.environ["FOODFLOW_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
