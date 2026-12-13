# -*- coding: utf-8 -*-
import pytest

from src.resources import ResourcePool
from src.routing import resolve

USERS = {"1001": {}, "1002": {}, "1003": {}}
ROUTES = [{"prefix": "9", "length": 4, "group": "OUT"}]


def test_resolve_partial_and_full():
    assert resolve("", "1001", USERS, ROUTES)["kind"] == "INCOMPLETE"
    assert resolve("10", "1001", USERS, ROUTES)["kind"] == "INCOMPLETE"
    assert resolve("1002", "1001", USERS, ROUTES) == {"kind": "LOCAL", "target": "1002"}
    assert resolve("1001", "1001", USERS, ROUTES)["kind"] == "SELF_CALL"
    assert resolve("9001", "1001", USERS, ROUTES)["kind"] == "TRUNK"
    assert resolve("10a", "1001", USERS, ROUTES)["kind"] == "INVALID"
    assert resolve("12345", "1001", USERS, ROUTES)["kind"] == "INVALID"


def test_resolve_not_hardcoded():
    users = {"2001": {}, "2002": {}}
    routes = [{"prefix": "8", "length": 3, "group": "OUT"}]
    assert resolve("2001", "2002", users, routes)["kind"] == "LOCAL"
    assert resolve("801", "2001", users, routes)["kind"] == "TRUNK"


def test_acquire_is_atomic():
    pool = ResourcePool()
    assert pool.acquire("C1", ["user:1001"]) is True
    assert pool.acquire("C2", ["user:1002", "trunk:T1"]) is True
    assert pool.acquire("C3", ["user:1001", "trunk:T2"]) is False
    assert "trunk:T2" not in pool.owners          # 失败不留残留
    assert pool.owners["user:1001"] == "C1"


def test_acquire_duplicate_keys_and_release():
    pool = ResourcePool()
    with pytest.raises(ValueError):
        pool.acquire("C1", ["user:1001", "user:1001"])
    pool.acquire("C1", ["user:1001", "trunk:T1"])
    assert pool.acquire("C1", ["user:1001"]) is True      # 同呼叫可重复申请
    assert pool.release("C1") == 2
    assert pool.release("C1") == 0