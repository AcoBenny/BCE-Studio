"""Non-native custody checks only. No job identity, model, deletion or runtime authority."""
import ast
import hashlib
import io
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

import g21_rc_custody as c
import g21_rc_owner as owner
import g21_rc_session as session
from g21_rc_protocol import Channel


class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.objects = {".":(1,1),"bundle":(1,2),"bundle/item":(1,3,7,8,9),"sample":(1,4,1,3,4)}
        self.ops = [(k,"EMPTY_DIR" if len(v)==2 else "FILE",v,"REMOVED_AND_ABSENT")
                    for k,v in sorted(self.objects.items(),key=lambda x:(-len(Path(x[0]).parts),x[0]))]
        self.receipt = dict(challenge="secret",operations=self.ops,no_other_operations=True)

    def test_owner_binding(self):
        token = c.seal(self.objects,"n",False)
        for key,second in (("x",False),("n",True)):
            self.assertNotEqual(token,c.seal(self.objects,key,second))
        self.assertNotEqual(token,c.seal(dict(self.objects,sample=(1,5,1,3,4)),"n",False))

    def test_invalid_prior_to_loading(self):
        with self.assertRaises(ValueError):
            c.primitives({c.delivery.delta.D+"portable_manifest.py":b"invalid"})

    def test_budget(self):
        start = time.monotonic()
        for value in (0,-1,True,31,30.5):
            with self.assertRaises(ValueError):
                c.Budget(start,value)
        b = c.Budget(start,30)
        b.check(650)
        with patch.object(c.time,"monotonic",return_value=start+1500):
            with self.assertRaises(ValueError):
                b.check(420)
        with self.assertRaises(ValueError):
            c.Budget(float("nan"),30)

    def test_nonjob(self):
        with self.assertRaises((KeyError,ValueError)):
            c.job({},"head",self.root)
        with self.assertRaises(TypeError):
            c.Custody()

    def test_disposal_sequence(self):
        c.verify_operations(self.receipt,"secret",self.objects)
        for ops in ([], self.ops[:-1], self.ops[::-1], self.ops+[self.ops[0]],
                    [self.ops[1],*self.ops[1:]], [("foreign",*self.ops[0][1:]),*self.ops[1:]]):
            with self.assertRaises(ValueError):
                c.verify_operations(dict(self.receipt,operations=ops),"secret",self.objects)

    def test_receipt_must_be_exact(self):
        for row in (True,lambda _:True,dict(self.receipt,challenge="old"),dict(self.receipt,raw="private"),
                    dict(self.receipt,no_other_operations=1)):
            with self.assertRaises(ValueError):
                c.verify_operations(row,"secret",self.objects)

    def test_disposal_object_and_kind(self):
        k,kind,v,status = self.ops[0]
        for op in ((k,kind,v,"PENDING"),(k,"EMPTY_DIR",v,status),(k,kind,(True,*v[1:]),status),
                   (k,kind,(1,55,*v[2:]),status)):
            with self.assertRaises(ValueError):
                c.verify_operations(dict(self.receipt,operations=[op,*self.ops[1:]]),"secret",self.objects)

    def test_absence_and_single_use(self):
        case = object.__new__(c.Custody)
        case.state,case.root,case.objects = "AWAIT_EVIDENCE",self.root,self.objects
        case.budget,case.challenge,case.parents = Mock(),"secret",c.delivery.old.parents(self.root)
        case.repo,case.binding = None,("fixture",)
        with patch.object(c,"job",return_value=case.binding):
            with self.assertRaisesRegex(ValueError,"HOLD_PRESENT"):
                case.confirm(self.receipt)
            with self.assertRaises(ValueError):
                case.confirm(self.receipt)
        self.assertTrue(self.root.is_dir())

    def test_transition_rejects_reuse(self):
        case = object.__new__(c.Custody)
        case.state,case.root,case.binding,case.pin = "STAGED",self.root,("head",),"pin"
        case.check = Mock(return_value=1)
        args = ("STAGED","FIRST",1,self.root/"bundle",self.root/c.MODEL,"head","pin")
        case.transition(*args)
        with self.assertRaises(ValueError):
            case.transition(*args)

    def test_user_file_unreachable(self):
        case = object.__new__(c.Custody)
        case.state,case.root,case.binding,case.pin = "STAGED",self.root,("head",),"pin"
        with self.assertRaises(ValueError):
            case.transition("STAGED","FIRST",1,self.root/"bundle",self.root.parent/c.MODEL,"head","pin")
        self.assertEqual(case.state,"HOLD")

    def test_materialize_exclusive(self):
        files = {"dir/file":b"fixture","manifest.json":b"{}"}
        rows = c.materialize(self.root,files)
        self.assertEqual(len(rows),4)
        with self.assertRaises(FileExistsError):
            c.materialize(self.root,files)
        self.assertEqual((self.root/"bundle/dir/file").read_bytes(),b"fixture")

    def test_traversal(self):
        with self.assertRaises(ValueError):
            c.materialize(self.root,{"../outside":b"none"})

    def test_unrelated_entry_preserved(self):
        p = self.root/"foreign"
        p.touch()
        with self.assertRaises(ValueError):
            c.children(self.root,set())
        self.assertTrue(p.exists())

    def test_byte_budget(self):
        value = b"fixture"
        with patch.object(c,"SIZE",len(value)),patch.object(c.probe,"MODEL_SHA",hashlib.sha256(value).hexdigest()):
            out = io.BytesIO()
            c.stream_bytes(io.BytesIO(value),out,Mock())
            self.assertEqual(out.getvalue(),value)
            for data in (b"",value+b"x",b"unknown"):
                with self.assertRaises(ValueError):
                    c.stream_bytes(io.BytesIO(data),io.BytesIO(),Mock())

    def test_lost_channel(self):
        channel = Channel(io.BytesIO(),"private")
        channel.reader.join(1)
        with self.assertRaises(ValueError):
            channel.live()

    def test_owner_uses_existing_shutdown_once(self):
        for signal,stopping,expected in ((b"",False,1),(b"",True,0),(b"S",False,0)):
            server = Mock(stopping=stopping)
            with patch.object(os,"read",return_value=signal),patch.object(session,"shutdown",side_effect=TimeoutError) as stop:
                owner.parent_watch(server,Mock(is_set=lambda:False),1)
                self.assertEqual(stop.call_count,expected)

    def test_no_destructive_calls(self):
        tree = ast.parse(Path(c.__file__).read_bytes())
        calls = {node.func.attr for node in ast.walk(tree)
                 if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute)}
        self.assertFalse(calls & {"rmdir","unlink","rmtree","remove","rename","replace","chmod","kill","terminate"})

    @unittest.skipUnless(os.environ.get("BCE_TEST_G169R_ZIP"),"verified original archive required")
    def test_exact_published_map_and_substitution(self):
        payload = c.delivery.prepare(Path(os.environ["BCE_TEST_G169R_ZIP"]))
        rows = c.materialize(self.root,payload)
        self.assertEqual(c.delivery.verify(self.root/"bundle")["payloads"],901)
        case = object.__new__(c.Custody)
        case.root,case.parents,case.budget = self.root,c.delivery.old.parents(self.root),Mock()
        case.repo,case.binding,case.acl = None,("fixture",),Mock()
        sample = self.root/"fixture"
        sample.write_bytes(b"fixture")
        case.objects = dict(rows,fixture=c.delivery.identity(sample.lstat()))
        case.objects["."] = c.directory(self.root)
        with patch.object(c,"job",return_value=case.binding),patch.object(c,"MODEL","fixture"), \
             patch.object(c.probe,"MODEL_SHA",hashlib.sha256(sample.read_bytes()).hexdigest()):
            case.check()
            path = self.root/"bundle/README.md"
            old = Path(self.enterContext(tempfile.TemporaryDirectory()))/"before"
            path.rename(old)
            path.write_bytes(old.read_bytes())
            with self.assertRaises(ValueError):
                case.check()
            self.assertTrue(old.exists())
