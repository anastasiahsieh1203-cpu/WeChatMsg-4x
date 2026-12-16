import json
from pathlib import Path
import tempfile
import unittest
from pack_research_with_voice import collect_voices

def fixture():
    def msg(sender,typ,i):
        return {"session":"demo-contact","sender_wxid":sender,"type":typ,
                "server_id":100+i,"local_id":i,"shard":0,
                "time_str":"2026-01-01 12:00:00","extra":{"voice_length":"2500"},
                "text":"synthetic"}
    return {"session":"demo-contact","wxid":"demo-self","count":3,
            "messages":[msg("demo-self",34,1),msg("demo-contact",1,2),msg("demo-contact",34,3)]}

class VoiceTest(unittest.TestCase):
    def test_scope_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            calls=[]
            def lookup(s,i):
                calls.append((s,i))
                return b"synthetic audio bytes" if i==101 else None
            result=collect_voices(fixture(),"demo-contact",d,lookup)
            self.assertEqual(calls,[("demo-contact",101),("demo-contact",103)])
            self.assertEqual(result["expected_voice_messages"],2)
            self.assertEqual(result["exported_voice_messages"],1)
            self.assertEqual(result["messages"][0]["direction"],"self")
            self.assertEqual(result["messages"][1]["status"],"missing")
            self.assertEqual(result["messages"][1]["message_number"],3)
            self.assertEqual(result["messages"][0]["duration_ms"],2500)
            self.assertIsNone(result["messages"][0]["transcript"])
            self.assertEqual((Path(d)/"voice/000001.silk").read_bytes(),b"synthetic audio bytes")
    def test_reject_mixed_session(self):
        with tempfile.TemporaryDirectory() as d:
            f=fixture();f["messages"][1]["session"]="different"
            with self.assertRaises(ValueError):
                collect_voices(f,"demo-contact",d,lambda *a: self.fail("Unexpected lookup"))
            self.assertFalse((Path(d)/"voice").exists())

if __name__=="__main__":unittest.main()
