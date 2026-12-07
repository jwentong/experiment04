"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """按README中的接口约定与验收场景实现。"""
        requested = list(keys)
        if len(set(requested)) != len(requested):
            raise ValueError("资源键不能重复")
        if any(key in self.owners and self.owners[key] != call_id for key in requested):
            return False
        for key in requested:
            self.owners[key] = call_id
        return True

    def release(self, call_id):
        """按README中的接口约定与验收场景实现。"""
        owned = [key for key, owner in self.owners.items() if owner == call_id]
        for key in owned:
            del self.owners[key]
        return len(owned)
