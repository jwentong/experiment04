"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """按README中的接口约定与验收场景实现。"""
        keys = list(keys)
        if len(keys) != len(set(keys)):
            raise ValueError('资源键不能重复')
        if any(k in self.owners and self.owners[k] != call_id for k in keys):
            return False
        self.owners.update(dict.fromkeys(keys, call_id))
        return True

    def release(self, call_id):
        """按README中的接口约定与验收场景实现。"""
        keys = [k for k, owner in self.owners.items() if owner == call_id]
        for key in keys:
            del self.owners[key]
        return len(keys)
