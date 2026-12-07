"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""


class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """为一个呼叫原子申请全部资源。"""
        keys = list(keys)

        # 同一次申请中不能出现重复资源键。
        if len(keys) != len(set(keys)):
            raise ValueError("资源键不能重复")

        # 第一遍只检查，不修改资源表。
        for key in keys:
            if key in self.owners and self.owners[key] != call_id:
                return False

        # 全部检查通过后，再一次性写入。
        for key in keys:
            self.owners[key] = call_id

        return True

    def release(self, call_id):
        """只释放属于指定呼叫的资源，并返回释放数量。"""
        owned_keys = [
            key
            for key, owner in self.owners.items()
            if owner == call_id
        ]

        for key in owned_keys:
            del self.owners[key]

        return len(owned_keys)