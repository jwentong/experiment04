"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""


class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """校验全部资源后一次登记，允许呼叫重新申请自身资源。"""
        keys = tuple(keys)
        if len(set(keys)) != len(keys):
            raise ValueError("同一申请中不能重复列出资源")
        if any(key in self.owners and self.owners[key] != call_id for key in keys):
            return False
        self.owners.update(dict.fromkeys(keys, call_id))
        return True

    def release(self, call_id):
        """释放指定呼叫当前持有的资源，返回实际释放数。"""
        owned = [key for key, owner in self.owners.items() if owner == call_id]
        for key in owned:
            del self.owners[key]
        return len(owned)
