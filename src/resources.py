"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""


class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """先全检再一次性写入；任一键被其他呼叫占用则整体失败。"""
        keys = list(keys)
        if len(set(keys)) != len(keys):
            raise ValueError('同一个资源键不能重复申请')
        for key in keys:
            owner = self.owners.get(key)
            if owner is not None and owner != call_id:
                return False
        for key in keys:
            self.owners[key] = call_id
        return True

    def release(self, call_id):
        """只删除本呼叫的资源，返回删除数量；重复释放返回 0。"""
        owned = [key for key, owner in self.owners.items() if owner == call_id]
        for key in owned:
            del self.owners[key]
        return len(owned)
