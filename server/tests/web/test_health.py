# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from tests.adhoc import run_test  # noqa: E402

# %%
client = TestClient(app)


# %%
def test_health_returns_ok():
    print("test_health.py: This test checks that GET /health returns ok")
    print("test_health.py: Sending GET /health")
    response = client.get("/health")
    print(f"test_health.py: Got {response.status_code} {response.json()}")

    print(f"test_health.py: Asserting if `response.status_code`: {response.status_code!r} equals 200")
    assert response.status_code == 200

    print(f'test_health.py: Asserting if `response.json()`: {response.json()!r} equals {{"status": "ok"}}')
    assert response.json() == {"status": "ok"}


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_health.py", "test_health_returns_ok")
