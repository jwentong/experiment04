"""一个呼叫一次性申请所需资源，失败不得留下部分占用。"""

class ResourcePool:
    def __init__(self):
        self.owners = {}  # key: 资源名, value: 所有者ID

    def acquire(self, owner, resources):
        """原子申请一组资源：全部空闲则占用并返回True，否则不占用返回False
        资源列表含重复键、同一所有者申请不同资源时抛出ValueError
        """
        # 校验：资源列表不能有重复键
        if len(resources) != len(set(resources)):
            raise ValueError("资源列表包含重复项")

        # 检查是否已有该所有者的资源
        existing = [res for res, own in self.owners.items() if own == owner]
        if existing:
            if set(existing) == set(resources):
                return True  # 幂等：相同资源重复申请
            raise ValueError("同一所有者不能重复申请不同资源")

        # 全量检查空闲性
        for res in resources:
            if res in self.owners:
                return False

        # 统一占用
        for res in resources:
            self.owners[res] = owner
        return True

    def release(self, owner):
        """释放指定所有者的所有资源，幂等，返回释放数量"""
        to_release = [res for res, own in self.owners.items() if own == owner]
        for res in to_release:
            del self.owners[res]
        return len(to_release)
