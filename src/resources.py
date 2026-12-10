"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:
    def __init__(self):
        # owners 字典用于记录资源的归属：资源键（如 'user:1001'） -> call_id
        self.owners = {}

    def acquire(self, call_id, keys):
        """按README中的接口约定与验收场景实现。"""
        # 1. 检查传入的 keys 是否有重复，有则抛出 ValueError
        if len(keys) != len(set(keys)):
            raise ValueError("Keys cannot contain duplicates")
            
        # 2. 检查所有键是否可用（空闲，或者已经被当前 call_id 占用）
        for k in keys:
            if k in self.owners and self.owners[k] != call_id:
                return False
                
        # 3. 如果全部可用，则一次性写入（原子操作）
        for k in keys:
            self.owners[k] = call_id
            
        return True

    def release(self, call_id):
        """按README中的接口约定与验收场景实现。"""
        # 找出所有属于该 call_id 的资源键
        keys_to_release = [k for k, v in self.owners.items() if v == call_id]
        
        # 逐个删除
        for k in keys_to_release:
            del self.owners[k]
            
        # 返回删除的数量（如果是重复释放，列表为空，自然返回 0）
        return len(keys_to_release)