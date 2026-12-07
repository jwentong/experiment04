"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """原子地申请一组资源；失败时不改变现有归属。"""
        requested = list(keys)
        if len(set(requested)) != len(requested):
            raise ValueError("资源键不能重复")
        if any(
            key in self.owners and self.owners[key] != call_id
            for key in requested
        ):
            return False
        self.owners.update((key, call_id) for key in requested)
        return True

    def release(self, call_id):
        """仅释放归属于指定呼叫的资源。"""
        owned = [key for key, owner in self.owners.items() if owner == call_id]
        for key in owned:
            del self.owners[key]
        return len(owned)
