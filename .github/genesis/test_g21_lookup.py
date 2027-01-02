"""Cloud regression for the lock comparison only. No NT or inference claim."""
from types import SimpleNamespace
import stat
import unittest
from unittest.mock import Mock

import g21_lookup_delta as recipe
from test_g21_portable_store import storage


class LockViews(unittest.TestCase):
    def setUp(self):
        pm = storage.pilot.pm
        self.fd = 17
        self.os = SimpleNamespace(name="nt", fstat=Mock())
        env = dict(vars(pm), os=self.os)
        exec(recipe.LOCK, env)
        self.check = env["_check_lock"]
        self.path = Mock()
        self.attrs = dict(st_ino=12, st_dev=4, st_size=1, st_nlink=1, st_mtime_ns=12,
                          st_birthtime_ns=10, st_mode=stat.S_IFREG, st_file_attributes=0)

    def verify(self, *, named=None, held=None, change_name=None, change_fd=None):
        def sample(stamp, initial, delta=None):
            data = dict(self.attrs, st_ctime_ns=stamp)
            data.update(initial or {})
            data.update(delta or {})
            return SimpleNamespace(**data)
        self.path.lstat.side_effect = [sample(10,named),sample(10,named,change_name)]
        self.os.fstat.side_effect = [sample(12,held),sample(12,held,change_fd)]
        self.check(self.fd, self.path)

    def test_split_stable_clocks_first_and_repeated_open(self):
        for size in (0,1):
            self.verify(named=dict(st_size=size), held=dict(st_size=size))

    def test_object_substitution_or_modified_bytes(self):
        for field in ("st_ino","st_dev","st_birthtime_ns","st_mtime_ns","st_size"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "HOLD_LOCK_IDENTITY"):
                self.verify(held={field:0 if field=="st_size" else 999})

    def test_each_view_must_stay_stable(self):
        for side in ("change_name","change_fd"):
            with self.subTest(side=side), self.assertRaisesRegex(ValueError, "HOLD_LOCK_CHANGED"):
                self.verify(**{side:dict(st_ctime_ns=13)})

    def test_unsafe_metadata_on_either_view(self):
        for side in ("held","named"):
            for key, value in (("st_nlink",2),("st_file_attributes",1024),("st_mode",stat.S_IFDIR),
                               ("st_ino",0),("st_birthtime_ns",None),("st_size",2)):
                with self.subTest(key=key,side=side), self.assertRaisesRegex(ValueError, "HOLD_LOCK_FILE"):
                    self.verify(**{side:{key:value}})
