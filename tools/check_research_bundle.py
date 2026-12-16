import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec=importlib.util.spec_from_file_location("pack",Path(__file__).with_name("pack_research_session.py"))
pack=importlib.util.module_from_spec(spec)
spec.loader.exec_module(pack)

def fixture():
    def msg(sender,text,i):
        return {"session":"contact-demo","sender_wxid":sender,"time_str":"2026-01-01 12:00:00",
                "text":text,"local_id":i,"shard":0,"type_name":"文本"}
    return {"session":"contact-demo","wxid":"self-demo","count":3,
            "messages":[msg("self-demo","測試",1),msg("contact-demo","</script><img src=x>",2),msg("","系統",3)]}

class BundleTest(unittest.TestCase):
    def test_scope_and_directions(self):
        p=pack.prepare(fixture(),"contact-demo")
        self.assertEqual([m["direction"] for m in p["messages"]],["self","other","unknown"])
        self.assertNotIn("self-demo",json.dumps(p))
        with self.assertRaises(ValueError):pack.prepare(fixture(),"wrong")
        bad=fixture();bad["messages"][1]["session"]="another"
        with self.assertRaises(ValueError):pack.prepare(bad,"contact-demo")
        bad=fixture();bad["count"]=4
        with self.assertRaises(ValueError):pack.prepare(bad,"contact-demo")
    def test_package(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); src=p/"source.json"
            src.write_text(json.dumps(fixture()),encoding="utf-8")
            m=pack.bundle(src,"contact-demo",p/"out")
            self.assertEqual(m["count"],3)
            self.assertEqual(len(m["files"]),3)
            html=(p/"out/conversation.html").read_text(encoding="utf-8")
            self.assertIn("\\u003c/script\\u003e",html)
            self.assertNotIn("</script><img src=x>",html)
            self.assertIn('id="embedded-data"',html)
            with self.assertRaises(FileExistsError):pack.bundle(src,"contact-demo",p/"out")

if __name__=="__main__":unittest.main()
