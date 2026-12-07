"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """原子申请资源：任一键被其他呼叫占用则整体失败，字典保持原状。"""
        keys = list(keys)
        if len(set(keys)) != len(keys):
            raise ValueError('同一次申请中资源键不得重复')
        for key in keys:
            holder = self.owners.get(key)
            if holder is not None and holder != call_id:
                return False
        for key in keys:
            self.owners[key] = call_id
        return True

    def release(self, call_id):
        """只释放本呼叫持有的资源，返回删除数量；重复释放返回 0。"""
        owned = [key for key, holder in self.owners.items() if holder == call_id]
        for key in owned:
            del self.owners[key]
        return len(owned)
