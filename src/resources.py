"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """先检查全部键，再一次性写入；冲突返回 False 且不改动 owners。"""
        keys = list(keys)
        if len(set(keys)) != len(keys):
            raise ValueError("一次申请中的资源键不能重复")
        for k in keys:
            owner = self.owners.get(k)
            if owner is not None and owner != call_id:
                return False
        for k in keys:
            self.owners[k] = call_id
        return True

    def release(self, call_id):
        """删除本呼叫占用的全部资源，返回删除数量。"""
        removed = [k for k, v in self.owners.items() if v == call_id]
        for k in removed:
            del self.owners[k]
        return len(removed)
