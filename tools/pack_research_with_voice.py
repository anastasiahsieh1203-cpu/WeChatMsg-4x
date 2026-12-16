"""Add original voice messages to a single-session research bundle.
Requires an authorized, already-readable local database snapshot and its
single-session JSON export. Never accesses live process memory or the network.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import pack_research_session as pack

def collect_voices(source, session, output, lookup):
    clean = pack.prepare(source, session)
    out = Path(output)
    folder = out / "voice"
    folder.mkdir(exist_ok=False)
    entries = []
    for number, (original, record) in enumerate(zip(source["messages"], clean["messages"]), 1):
        if original.get("type") != 34 and original.get("kind") != "voice":
            continue
        item = {k: record[k] for k in ("direction","time_str","server_id","local_id","shard")}
        item.update({"message_number":number,"transcript":None,"status":"missing","file":None})
        duration = (original.get("extra") or {}).get("voice_length")
        item["duration_ms"] = int(duration) if str(duration).isdigit() else None
        sid = item["server_id"]
        if sid and sid.lstrip("-").isdigit() and int(sid) != 0:
            try:
                blob = lookup(session, int(sid))
                if blob:
                    blob = bytes(blob)
                    name = "voice/%06d.silk" % number
                    (out / name).write_bytes(blob)
                    item.update({"status":"exported","file":name,
                                 "bytes":len(blob),"sha256":hashlib.sha256(blob).hexdigest()})
            except (OSError, ValueError, TypeError):
                item["status"] = "read_error"
        entries.append(item)
    index = {"schema_version":1,"expected_voice_messages":len(entries),
             "exported_voice_messages":sum(e["status"]=="exported" for e in entries),
             "messages":entries,"transcription_performed":False,
             "note":"Only original voice blobs; missing files and uncertain directions are not inferred."}
    (out / "voice_index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    return index

def bundle_with_voice(source, session, output, decrypted_dir):
    source, output = Path(source).resolve(), Path(output).resolve()
    raw = source.read_bytes()
    data = json.loads(raw.decode("utf-8-sig"))
    pack.prepare(data, session)
    # Import only the reader for already-readable snapshots.
    sys.path.insert(0, str(pack.ROOT))
    from wx4.reader import open_data
    db = open_data(str(Path(decrypted_dir).resolve()), data["wxid"])
    try:
        if not db.has_messages(session):
            raise ValueError("Target session is absent in the supplied snapshot.")
        # Require all source voice message IDs to occur in the selected session
        # in this snapshot before writing any audio.
        actual = {(str(m.get("server_id") or ""), m.get("local_id"), m.get("shard"),
                   m.get("sender_wxid"), m.get("create_time"))
                  for m in db.messages(session) if m.get("type") == 34}
        for m in data["messages"]:
            if m.get("type") == 34 or m.get("kind") == "voice":
                key = (str(m.get("server_id") or ""), m.get("local_id"),m.get("shard"),
                       m.get("sender_wxid"),m.get("create_time"))
                if key not in actual:
                    raise ValueError("Voice message does not match selected snapshot.")
        manifest = pack.bundle(source, session, output)
        if manifest["source_sha256"] != hashlib.sha256(raw).hexdigest():
            raise ValueError("Source changed during packaging; do not use this incomplete bundle.")
        index = collect_voices(data, session, output, db.voice_blob)
        manifest["scope"] = "single direct conversation; text, message markers and original voice files when available"
        manifest["voice"] = {k:index[k] for k in ("expected_voice_messages","exported_voice_messages","transcription_performed")}
        manifest["files"] = {p.relative_to(output).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in sorted(output.rglob("*")) if p.is_file() and p.name!="manifest.json"}
        (output/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
        print("Voice files: %d/%d; original SILK, transcription not performed." %
              (index["exported_voice_messages"],index["expected_voice_messages"]))
        return manifest
    finally:
        db.close()

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True)
    p.add_argument("--session",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--decrypted-dir",required=True)
    a=p.parse_args()
    bundle_with_voice(a.input,a.session,a.output,a.decrypted_dir)
