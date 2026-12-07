"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """先校验全部资源，再一次性占用；接受一次性迭代器。"""
        keys = list(keys)
        if len(keys) != len(set(keys)):
            raise ValueError('资源键不得重复')
        if any(key in self.owners and self.owners[key] != call_id for key in keys):
            return False
        self.owners.update(dict.fromkeys(keys, call_id))
        return True

    def release(self, call_id):
        """只释放指定呼叫的归属，重复释放返回零。"""
        keys = [key for key, owner in self.owners.items() if owner == call_id]
        for key in keys:
            del self.owners[key]
        return len(keys)
