"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        # 1. 检查是否有重复的 keys
        if len(keys) != len(set(keys)):
            raise ValueError("重复申请相同的资源键")

        # 2. 检查资源是否被其他呼叫占用
        for k in keys:
            if k in self.owners and self.owners[k] != call_id:
                return False

        # 3. 原子性写入（由于前面的检查，这里必定成功）
        for k in keys:
            self.owners[k] = call_id
        return True

    def release(self, call_id):
        # 找出该呼叫占用的所有资源
        to_release = [k for k, v in self.owners.items() if v == call_id]
        # 删除并返回数量
        for k in to_release:
            del self.owners[k]
        return len(to_release)