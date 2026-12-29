"""Contract checks for the G16.3 diagnostic only; live child is separate."""
import unittest
import neural_memory_blocker_probe as p


class BlockerProbeTests(unittest.TestCase):
    def test_exact_kernel_modes(self):
        self.assertEqual([p.kernel_mode(str(i)) for i in range(3)],
                         ['HEURISTIC','ALWAYS_OVERCOMMIT','STRICT_ACCOUNTING'])
        for x in ('3','01','unknown','1 2'):
            with self.assertRaises(ValueError):p.kernel_mode(x)

    def test_os_counter_units(self):
        self.assertEqual(p.parse_counters('MemTotal: 7 kB\nMemAvailable: 4 kB',
                           ('MemTotal','MemAvailable'),'kB'),{'MemTotal':7168,'MemAvailable':4096})

    def test_bad_counter_format_refused(self):
        for raw in ('rchar: -1','rchar: 2 bytes','rchar: 3\nrchar: 3','other: 1','rchar: ١'):
            with self.assertRaises(ValueError):p.parse_counters(raw,('rchar',))

    def test_counter_delta_exact(self):
        a=dict(rchar=10,syscr=1,read_bytes=0);b=dict(rchar=40,syscr=3,read_bytes=0)
        self.assertEqual(p.delta(a,b,p.IO_KEYS),dict(rchar=30,syscr=2,read_bytes=0))

    def test_counter_revision_and_unknown_refused(self):
        for a,b in (({'read_bytes':5},{'read_bytes':4}),({'read_bytes':0},{}),
                    ({'read_bytes':True},{'read_bytes':5})):
            with self.assertRaises(ValueError):p.delta(a,b,('read_bytes',))

    def test_known_fixture_and_cap(self):
        self.assertEqual(p.CAP,256*1024**2)
        self.assertEqual(p.TINY.stat().st_size,66547)
        self.assertEqual(len(p.SHA),64);self.assertEqual(len(p.OUTPUT),64)


if __name__=='__main__':unittest.main(verbosity=2)
