"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """先整体检查再一次性写入；同呼叫重复申请成功，键重复报错。"""
        keys = list(keys)
        if len(set(keys)) != len(keys):
            raise ValueError('同一呼叫重复申请同一资源键')
        for key in keys:
            holder = self.owners.get(key)
            if holder is not None and holder != call_id:
                return False
        for key in keys:
            self.owners[key] = call_id
        return True

    def release(self, call_id):
        """只删除本呼叫的资源，返回释放数量。"""
        keys = [key for key, holder in self.owners.items() if holder == call_id]
        for key in keys:
            del self.owners[key]
        return len(keys)
