"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:
    """资源键→call_id 的唯一归属表；先全量检查，再一次性写入。"""

    def __init__(self):
        self.owners={}

    def acquire(self,call_id,keys):
        keys=list(keys)
        if len(set(keys))!=len(keys):raise ValueError('同一呼叫不能重复申请同一资源键')
        # 相同呼叫重复申请视为成功（幂等），但不得覆盖他人归属
        for key in keys:
            owner=self.owners.get(key)
            if owner is not None and owner!=call_id:return False
        for key in keys:self.owners[key]=call_id
        return True

    def release(self,call_id):
        owned=[key for key,owner in self.owners.items() if owner==call_id]
        for key in owned:del self.owners[key]
        return len(owned)
