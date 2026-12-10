"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""


class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """原子地占用全部资源键。

        同一呼叫已持有的键视为可重复申请；只要有一个键属于其他呼叫，
        本次申请立即失败，且不写入任何新归属。
        """
        requested = list(keys)
        if len(requested) != len(set(requested)):
            raise ValueError("资源键不得重复")

        for key in requested:
            owner = self.owners.get(key)
            if owner is not None and owner != call_id:
                return False

        for key in requested:
            self.owners[key] = call_id
        return True

    def release(self, call_id):
        """只释放属于指定呼叫的资源，返回本次删除的资源数量。"""
        owned = [key for key, owner in self.owners.items() if owner == call_id]
        for key in owned:
            del self.owners[key]
        return len(owned)
