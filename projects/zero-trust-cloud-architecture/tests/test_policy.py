import pytest

from app.policy import Principal, Resource, can_read


@pytest.mark.parametrize(
    ("principal", "resource", "expected"),
    [
        (Principal("alice", "Finance", frozenset({"reader"})), Resource("F1", "Finance", "internal"), True),
        (Principal("alice", "Finance", frozenset({"reader"})), Resource("F2", "Finance", "confidential"), False),
        (Principal("alice", "Finance", frozenset({"confidential_reader"})), Resource("F2", "Finance", "confidential"), True),
        (Principal("alice", "Finance", frozenset({"confidential_reader"})), Resource("H1", "Human Resources", "confidential"), False),
        (Principal("", "Finance", frozenset({"confidential_reader"})), Resource("F2", "Finance", "confidential"), False),
        (Principal("alice", "Finance", frozenset({"admin"})), Resource("F1", "Finance", "internal"), False),
        (Principal("alice", "Finance", frozenset({"reader"})), Resource("F3", "Finance", "restricted"), False),
    ],
)
def test_read_policy(principal, resource, expected):
    assert can_read(principal, resource) is expected
