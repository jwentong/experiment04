"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""


class ResourcePool:
    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """原子申请资源。

        - keys 中若有重复，抛 ValueError；
        - 任一键被其他 call_id 占用，返回 False，且 owners 不变；
        - 同一 call_id 重复申请已占用的键可成功；
        - 全部检查通过后一次性写入。
        """
        if keys is None:
            key_list = []
        elif isinstance(keys, str):
            key_list = [keys]
        else:
            key_list = list(keys)

        # 重复 key 直接拒绝，且不修改 owners
        if len(key_list) != len(set(key_list)):
            raise ValueError("duplicate resource keys")

        # 先检查全部键，不能边检查边写入
        for key in key_list:
            if key in self.owners and self.owners[key] != call_id:
                return False

        # 一次性写入
        for key in key_list:
            self.owners[key] = call_id

        return True

    def release(self, call_id):
        """只释放属于该 call_id 的资源，返回删除数量。"""
        to_delete = [
            key for key, owner in self.owners.items()
            if owner == call_id
        ]
        for key in to_delete:
            del self.owners[key]
        return len(to_delete)