"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""


class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """按README中的接口约定与验收场景实现。"""
        keys = list(keys)
        if len(set(keys)) != len(keys):
            raise ValueError('同一次申请里的资源键不能重复')

        # 先全部检查，任何一个被别的呼叫占用就整体失败
        for key in keys:
            owner = self.owners.get(key)
            if owner is not None and owner != call_id:
                return False

        # 相同呼叫重复申请同一资源是幂等的
        for key in keys:
            self.owners[key] = call_id
        return True

    def release(self, call_id):
        """按README中的接口约定与验收场景实现。"""
        mine = [key for key, owner in self.owners.items() if owner == call_id]
        for key in mine:
            del self.owners[key]
        return len(mine)
