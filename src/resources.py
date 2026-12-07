"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """按README中的接口约定与验收场景实现。"""
        keys=list(keys)
        if len(set(keys))!=len(keys):
            raise ValueError('资源键不得重复')
        # 先全量检查：任一资源被其他呼叫占用则整体失败，不写入任何键
        for key in keys:
            owner=self.owners.get(key)
            if owner is not None and owner!=call_id:
                return False
        # 相同呼叫重复申请允许成功，写入是幂等的
        for key in keys:
            self.owners[key]=call_id
        return True

    def release(self, call_id):
        """按README中的接口约定与验收场景实现。"""
        owned=[key for key,owner in self.owners.items() if owner==call_id]
        for key in owned:
            del self.owners[key]
        return len(owned)
