"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""


class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """原子申请：先检查所有键空闲，再一次性写入；失败字典保持原状。

        相同呼叫重复申请可成功（幂等）；keys 重复抛 ValueError。
        """
        if len(keys) != len(set(keys)):
            raise ValueError('duplicate keys')
        for k in keys:
            if k in self.owners and self.owners[k] != call_id:
                return False
        for k in keys:
            self.owners[k] = call_id
        return True

    def release(self, call_id):
        """只删除本呼叫占用的资源，返回删除数量；重复释放返回 0。"""
        removed = [k for k, v in self.owners.items() if v == call_id]
        for k in removed:
            del self.owners[k]
        return len(removed)
