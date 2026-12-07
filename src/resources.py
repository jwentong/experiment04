"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """先检查所有键再一次性写入；被其他呼叫占用返回False且不改动。"""
        keys = list(keys)
        if len(set(keys)) != len(keys):
            raise ValueError('同一个呼叫不能重复申请同一个资源键')
        for key in keys:
            holder = self.owners.get(key)
            if holder is not None and holder != call_id:
                return False
        for key in keys:
            self.owners[key] = call_id
        return True

    def release(self, call_id):
        """只删除本呼叫拥有的键，返回删除数量；重复释放返回0。"""
        owned = [key for key, holder in self.owners.items() if holder == call_id]
        for key in owned:
            del self.owners[key]
        return len(owned)
