"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """校验整批申请后再写入归属，允许原持有者重试。"""
        keys = tuple(keys)
        if len(set(keys)) != len(keys):
            raise ValueError("同一次申请不能重复指定资源")
        if any(self.owners.get(key, call_id) != call_id for key in keys):
            return False
        self.owners.update(dict.fromkeys(keys, call_id))
        return True

    def release(self, call_id):
        """释放指定呼叫的所有资源并返回释放数量。"""
        keys = [key for key, owner in self.owners.items() if owner == call_id]
        for key in keys:
            del self.owners[key]
        return len(keys)
