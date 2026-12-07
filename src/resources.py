"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """按README中的接口约定与验收场景实现。"""
        if len(keys) != len(set(keys)):
            raise ValueError("keys 中存在重复的资源键")

        for key in keys:
            if key in self.owners and self.owners[key] != call_id:
                return False

        for key in keys:
            self.owners[key] = call_id
            
        return True

    def release(self, call_id):
        """按README中的接口约定与验收场景实现。"""
        to_remove = [k for k, v in self.owners.items() if v == call_id]
        for key in to_remove:
            del self.owners[key]
        return len(to_remove)