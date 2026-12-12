import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest


@pytest.fixture(autouse=True)
def _reset_outage_memo():
    from dg import delta_client
    delta_client._DOWN.clear()
    yield
    delta_client._DOWN.clear()
