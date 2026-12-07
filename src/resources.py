"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""


class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        # 重复键直接报错
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate keys")
        # 先检查全部：只要有一个被别的呼叫占用就整体失败
        for k in keys:
            if k in self.owners and self.owners[k] != call_id:
                return False
        # 再一次性写入（同 call_id 重复申请是幂等成功）
        for k in keys:
            self.owners[k] = call_id
        return True

    def release(self, call_id):
        to_delete = [k for k, v in self.owners.items() if v == call_id]
        for k in to_delete:
            del self.owners[k]
        return len(to_delete)
