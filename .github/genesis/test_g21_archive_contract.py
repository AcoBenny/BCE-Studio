"""Synthetic generation and envelope inputs. No runtime, persistence or promotion claims."""
from dataclasses import replace
import json
import unittest
import g21_archive_contract as a


class Contract(unittest.TestCase):
    def setUp(self):
        self.one = a.Generation(1,a.GENESIS,b"u"*32,b"a"*32,b"b"*32,b"c"*32,32,a.MANIFEST)
        self.two = a.Generation(2,self.one.tip(),b"u"*32,b"d"*32,b"e"*32,b"f"*32,1,a.MANIFEST)

    def test_external_lineage(self):
        a.lineage((),a.GENESIS,self.one)
        a.lineage((self.one,),self.one.tip(),self.two)
        with self.assertRaises(ValueError):
            a.lineage((),self.one.tip(),self.one)

    def test_reuse_or_gap(self):
        for delta in (dict(number=1),dict(number=3),dict(previous=a.GENESIS),dict(owner=b"x"*32),
                      dict(store=self.one.store),dict(seal=self.one.seal),dict(copy=self.one.copy),
                      dict(manifest="old"),dict(reports=True)):
            with self.assertRaises(ValueError):
                a.lineage((self.one,),self.one.tip(),replace(self.two,**delta))

    def test_unfinished_predecessor(self):
        partial = replace(self.one,reports=31)
        with self.assertRaises(ValueError):
            a.lineage((partial,),partial.tip(),replace(self.two,previous=partial.tip()))

    def test_full_limits(self):
        for n in (31,32):
            a.budgets([262144]*n,[16384]*(2+n),1)
        a.budgets([], [1],0)
        a.budgets([], [1,1],1)

    def test_excess_and_truncation(self):
        for args in (([1]*33,[1]*35,1),([262145],[1]*3,1),([1],[1,1,16385],1),
                     ([1],[1,1],1),([1],[1,1],0),([],[True],0),([],[1],False)):
            with self.assertRaises(ValueError):
                a.budgets(*args)

    def test_no_retroactive_revision(self):
        final = dict(lock=[1,2,1],reports={"a":[1],"b":[2],"c":[3]})
        for reports in ({"b":[2],"c":[3]},{"a":[9],"b":[2]},{"a":[True],"b":[2]}):
            with self.assertRaises(ValueError):
                a.transition(3,{"a":[1]},dict(final,reports=reports),final)

    def test_lock_order(self):
        final = dict(lock=[1,2,1],reports={})
        for index,lock in ((0,[1,2,1]),(1,[1,2,0]),(1,[1,9,1]),(1,[1,2,True])):
            with self.assertRaises(ValueError):
                a.transition(index,{},dict(final,lock=lock),final)

    def test_duplicate_envelope(self):
        with self.assertRaises(ValueError):
            a.report(b'{"report":{},"report":{},"sha256":"invalid"}',"v","r")
