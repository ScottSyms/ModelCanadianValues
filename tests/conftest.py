import pytest

from helpers import make_item


@pytest.fixture
def item_factory():
    return make_item
