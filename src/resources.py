# src/resources.py

class ResourcePool:
    def __init__(self):
        # owners: dict  key->call_id
        self.owners = {}

    def acquire(self, call_id, keys):
        """
        原子申请一批资源keys列表
        规则：
        1. keys内部有重复，抛 ValueError
        2. 全部资源空闲 OR 已经属于本call_id，才允许分配；否则返回False，不修改owners
        3. 原子性：要么全部申请成功，要么完全不改动
        :param call_id: 呼叫唯一标识
        :param keys: list[str]，资源键，如 ["user:1001", "trunk:T1"]
        :return bool True成功 / False失败
        """
        # 检测keys内部重复
        seen = set()
        for k in keys:
            if k in seen:
                raise ValueError("Duplicate resource key in keys")
            seen.add(k)

        # 检查每一个key：要么不在owners，要么归属就是当前call_id
        can_take = True
        for k in keys:
            if k in self.owners and self.owners[k] != call_id:
                can_take = False
                break

        if not can_take:
            return False

        # 全部满足条件，原子写入
        for k in keys:
            self.owners[k] = call_id
        return True

    def release(self, call_id):
        """
        释放所有归属于call_id的资源
        :param call_id: 呼叫id
        :return int: 删除资源的数量；重复释放返回0
        """
        remove_keys = []
        for res_key, cid in self.owners.items():
            if cid == call_id:
                remove_keys.append(res_key)

        for k in remove_keys:
            del self.owners[k]
        return len(remove_keys)
