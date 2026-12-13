"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:
    """资源键到 call_id 的归属表。键为 user:<号码> 或 trunk:<中继名>。"""

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """先检查全部键、确认无冲突后一次性写入；失败保持原状。

        同一呼叫重复申请同一批键视为成功（幂等）；keys 内部重复抛 ValueError。
        """
        keys = list(keys)
        if len(set(keys)) != len(keys):
            raise ValueError('keys 不允许重复')
        for key in keys:
            owner = self.owners.get(key)
            if owner is not None and owner != call_id:
                return False
        for key in keys:
            self.owners[key] = call_id
        return True

    def release(self, call_id):
        """只删除本呼叫拥有的资源，返回删除数量；重复释放返回 0。"""
        count = 0
        for key in [k for k, owner in self.owners.items() if owner == call_id]:
            del self.owners[key]
            count += 1
        return count
