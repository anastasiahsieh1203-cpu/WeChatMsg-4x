"""Build a research bundle from ONE already-exported wx4 JSON conversation.
No process-memory access, decryption, network calls or account-wide export.
Keep the output directory outside the Git repository.
"""
import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
VIEWER = ROOT / "research-viewer" / "index.html"

def prepare(data, expected_session):
    if not isinstance(data, dict) or not expected_session or "@" in expected_session:
        raise ValueError("A specific direct conversation is required.")
    if data.get("session") != expected_session or data.get("wxid") == expected_session:
        raise ValueError("Selected conversation does not match.")
    self_id = data.get("wxid")
    if not isinstance(self_id, str) or not self_id:
        raise ValueError("Own account identity missing; cannot verify directions.")
    messages = data.get("messages")
    if not isinstance(messages, list) or not messages or data.get("count") != len(messages):
        raise ValueError("Missing or inconsistent message count.")
    out = []
    for i, m in enumerate(messages, 1):
        if not isinstance(m, dict) or m.get("session") != expected_session:
            raise ValueError("Unexpected conversation in message %d" % i)
        sender = m.get("sender_wxid")
        direction = "self" if sender == self_id else "other" if sender == expected_session else "unknown"
        out.append({"session": "selected-conversation", "direction": direction,
                    "sender": {"self":"自己","other":"對方","unknown":"未確認／系統"}[direction],
                    "time_str": m.get("time_str") or "",
                    "create_time": m.get("create_time") or 0,
                    "type_name": m.get("type_name") or "",
                    "text": m.get("text") or "",
                    "server_id": str(m.get("server_id") or ""),
                    "local_id": m.get("local_id"), "shard": m.get("shard")})
    return {"schema_version": 1, "session": "selected-conversation",
            "display": "單一會話", "count": len(out), "messages": out}

def bundle(source, session, output):
    source = Path(source).resolve()
    output = Path(output).resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("Output must be outside the code repository.")
    raw = source.read_bytes()
    clean = prepare(json.loads(raw.decode("utf-8-sig")), session)
    output.mkdir(parents=True, exist_ok=False)
    dest = output / "conversation.json"
    dest.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
    with (output / "conversation.txt").open("w", encoding="utf-8") as f:
        f.write("單一會話；依來源檔案範圍保存，未證實完整同步。\n")
        for i, m in enumerate(clean["messages"], 1):
            f.write("[%d] %s | %s | %s | shard=%s local=%s\n%s\n\n" % (
                i, m["time_str"], m["sender"], m["type_name"], m["shard"], m["local_id"], m["text"]))
    # Escape HTML-sensitive characters even in non-executable JSON script.
    embedded = json.dumps(clean, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    view = VIEWER.read_text(encoding="utf-8")
    marker = "</script></body></html>"
    if view.count(marker) != 1:
        raise ValueError("Viewer template mismatch.")
    auto = """</script><script type="application/json" id="embedded-data">""" + embedded + """</script><script>
const embedded = JSON.parse(document.getElementById('embedded-data').textContent);
all=normalize(embedded);title=embedded.display;loaded=true;
document.getElementById('summary').textContent='內嵌單一會話｜'+all.length+' 筆；離線閱讀，請妥善保管。';
refresh();
</script></body></html>"""
    (output / "conversation.html").write_text(view.replace(marker, auto), encoding="utf-8")
    dates = sorted(m["time_str"] for m in clean["messages"] if m["time_str"])
    manifest = {"scope":"single direct conversation; exported text and message markers only",
                "source_sha256":hashlib.sha256(raw).hexdigest(), "count":clean["count"],
                "directions":dict(Counter(m["direction"] for m in clean["messages"])),
                "first":dates[0] if dates else None,"last":dates[-1] if dates else None,
                "complete_wechat_history_verified":False,
                "files":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in output.iterdir()}}
    (output / "manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Exported %d messages. Files remain local." % clean["count"])
    return manifest

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True)
    p.add_argument("--session",required=True,help="Exact ID of the selected conversation, not a display nickname.")
    p.add_argument("--output",required=True,help="New directory outside the code repository.")
    args=p.parse_args()
    bundle(args.input,args.session,args.output)
