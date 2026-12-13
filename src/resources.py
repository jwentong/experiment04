# -*- coding: utf-8 -*-
"""资源池：资源键 -> call_id 的归属管理（实验四，15 分）。"""

USER_PREFIX = "user:"
TRUNK_PREFIX = "trunk:"


def user_key(number):
    return USER_PREFIX + str(number)


def trunk_key(trunk):
    return TRUNK_PREFIX + str(trunk)


class ResourcePool(object):
    def __init__(self):
        self.owners = {}

    # ---------- 查询 ----------
    def owner_of(self, key):
        return self.owners.get(key)

    def is_free(self, key):
        return key not in self.owners

    def keys_of(self, call_id):
        return [k for k, v in self.owners.items() if v == call_id]

    # ---------- 申请 / 释放 ----------
    def acquire(self, call_id, keys):
        keys = list(keys)
        if len(set(keys)) != len(keys):
            raise ValueError("keys 中存在重复资源键: %r" % (keys,))

        # 先检查全部键，任一被其他呼叫占用即整体失败
        for key in keys:
            holder = self.owners.get(key)
            if holder is not None and holder != call_id:
                return False

        # 再一次性写入
        for key in keys:
            self.owners[key] = call_id
        return True

    def release(self, call_id):
        mine = self.keys_of(call_id)
        for key in mine:
            del self.owners[key]
        return len(mine)

    def __len__(self):
        return len(self.owners)

    def __contains__(self, key):
        return key in self.owners