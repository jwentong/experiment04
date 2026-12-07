"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """先整体检查再一次性写入；失败时不留下部分占用。"""
        keys = list(keys)
        if len(set(keys)) != len(keys):
            raise ValueError('同一呼叫不能重复申请相同资源')
        for key in keys:
            owner = self.owners.get(key)
            if owner is not None and owner != call_id:
                return False
        for key in keys:
            self.owners[key] = call_id
        return True

    def release(self, call_id):
        """只释放属于该呼叫的资源，返回释放数量。"""
        keys = [key for key, owner in list(self.owners.items()) if owner == call_id]
        for key in keys:
            del self.owners[key]
        return len(keys)
