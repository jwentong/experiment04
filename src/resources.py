"""一个呼叫只占用一个资源池中的一个键。"""


class ResourcePool:

    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        """原子占用资源；任意冲突则全部不占用。"""
        if not isinstance(keys, (list, tuple, set)):
            raise ValueError("keys must be a list-like collection")

        unique_keys = list(dict.fromkeys(keys))
        if len(unique_keys) != len(keys):
            raise ValueError("duplicate keys")

        for key in unique_keys:
            if key in self.owners:
                if self.owners[key] == call_id:
                    continue
                return False

        for key in unique_keys:
            if key in self.owners:
                continue
            self.owners[key] = call_id
        return True

    def release(self, call_id):
        """释放 call_id 拥有的全部资源，返回释放数量。"""
        released = 0
        for key, owner in list(self.owners.items()):
            if owner == call_id:
                del self.owners[key]
                released += 1
        return released
