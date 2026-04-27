import tempfile
import unittest

from real.strategy_locks import acquire_instance_lock, release_instance_lock


class TestStrategyLocksV1038(unittest.TestCase):
    def test_double_acquire_fails_until_release(self):
        with tempfile.TemporaryDirectory() as td:
            lock_path = acquire_instance_lock(
                runtime_root=td,
                instance_id="inst-1",
                purpose="reconcile",
            )

            with self.assertRaises(FileExistsError):
                acquire_instance_lock(
                    runtime_root=td,
                    instance_id="inst-1",
                    purpose="reconcile",
                )

            release_instance_lock(lock_path)

            lock_path2 = acquire_instance_lock(
                runtime_root=td,
                instance_id="inst-1",
                purpose="reconcile",
            )
            release_instance_lock(lock_path2)