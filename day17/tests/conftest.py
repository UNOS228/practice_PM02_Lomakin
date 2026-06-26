import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from src.inventory import InventoryManager


@pytest.fixture
def manager():
    return InventoryManager()


@pytest.fixture
def sample_rooms(manager):
    manager.add_room("standard", 2, 100.0)
    manager.add_room("suite", 4, 200.0)
    manager.add_room("family", 6, 300.0)
    return manager