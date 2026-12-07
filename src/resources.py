"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        keys = list(keys)
        if len(set(keys)) != len(keys):
            raise ValueError('同一呼叫不能重复申请同一资源')
        # 先整体检查：任一键被其他呼叫占用，直接失败且字典保持原状。
        for key in keys:
            owner = self.owners.get(key)
            if owner is not None and owner != call_id:
                return False
        # 全部可用后一次性写入，使占用不可分割；同呼叫重复申请视为成功。
        for key in keys:
            self.owners[key] = call_id
        return True

    def release(self, call_id):
        # 只删除本呼叫拥有的键，返回实际释放数量；重复释放自然得到 0。
        keys = [k for k, owner in self.owners.items() if owner == call_id]
        for key in keys:
            del self.owners[key]
        return len(keys)
