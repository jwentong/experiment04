"""Acquire resources as a batch and release them by call ID."""


class ResourcePool:
    def __init__(self):
        self.owners = {}

    def acquire(self, call_id, keys):
        keys = tuple(keys)
        if len(set(keys)) != len(keys):
            raise ValueError("Duplicate resource keys")
        if any(key in self.owners and self.owners[key] != call_id for key in keys):
            return False
        self.owners.update(dict.fromkeys(keys, call_id))
        return True

    def release(self, call_id):
        owned = [key for key, owner in self.owners.items() if owner == call_id]
        for key in owned:
            del self.owners[key]
        return len(owned)
