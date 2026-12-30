"""Validate source packages, build reproducible ZIPs and sign the registry."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

PUBLIC_KEY = "bwH2DyYF5zpwePlp9WDOIDdEKPICRuBGz/ipdK2+7zI="
PERMISSIONS = set("""script.read script.write script.create script.select script.navigate
project.extractSavedBundle ui.statusBar ui.decorations ui.dialog ui.automatic ui.notifications
ui.window ui.panel ui.popover ui.picker ui.commands""".split())
NUMBER = r"(?:0|[1-9][0-9]*)"
PRE = rf"(?:{NUMBER}|[0-9]*[a-zA-Z-][a-zA-Z0-9-]*)"
VERSION = rf"{NUMBER}\.{NUMBER}\.{NUMBER}(?:-{PRE}(?:\.{PRE})*)?(?:\+[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)*)?"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def identifier(value):
    return len(value) <= 96 and re.fullmatch(r"[a-z][a-z0-9-]*(?:\.[a-z][a-z0-9-]*)*", value)


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "duplicate JSON property")
    return dict(pairs)


def validate(m, source):
    require(set(m) <= set("id name description version api minActOneVersion scope permissions commands settings assets".split()), "unknown manifest key")
    require(identifier(m["id"]) and (m["id"].startswith("actone.") == (source == "Official")), "invalid or reserved id")
    require(m["name"].strip() and len(m["name"].encode()) <= 120 and len(m.get("description", "").encode()) <= 512, "invalid name or description")
    for key in ("version", "minActOneVersion"):
        require(re.fullmatch(VERSION, m[key]), f"invalid {key}")
    require(type(m["api"]) is int and m["api"] == 1 and m["scope"] in ("script", "project"), "unsupported API or scope")
    permissions = m["permissions"]
    require(isinstance(permissions, list) and set(permissions) <= PERMISSIONS and len(permissions) == len(set(permissions)), "unknown or duplicate permission")
    commands = m.get("commands", [])
    require(isinstance(commands, list) and len(commands) <= 32 and (commands or m["scope"] == "script"), "invalid command list")
    seen = set()
    for c in commands:
        require(set(c) <= set("id title hidden when category keywords shortcut".split()), "unknown command key")
        require(identifier(c["id"]) and c["id"] not in seen and c["title"].strip() and len(c["title"].encode()) <= 120, "invalid or duplicate command")
        require(type(c.get("hidden", False)) is bool and all(isinstance(c.get(k, ""), str) for k in ("when", "category")), "invalid command options")
        require(isinstance(c.get("keywords", []), list) and all(isinstance(k,str) for k in c.get("keywords", [])), "invalid keywords")
        if "shortcut" in c:
            require(m["scope"] == "script" and re.fullmatch(r"Ctrl\+Alt\+Shift\+[A-Z]", c["shortcut"]), "invalid shortcut")
        seen.add(c["id"])
    fields = m.get("settings", [])
    require(isinstance(fields, list), "invalid settings")
    queue, seen = fields.copy(), set()
    while queue:
        field = queue.pop()
        kind = field["type"]
        if kind == "group":
            queue.extend(field["fields"])
        elif kind not in ("divider", "label"):
            require(kind in "text number checkbox boolean switch select multiselect radio slider date time color textarea search".split(), "invalid setting type")
            name = field["id"]
            require(re.fullmatch("[a-zA-Z0-9_-]+",name) and name not in seen | {"prototype","constructor","__proto__"} and len(seen)<64, "invalid setting id")
            seen.add(name)


def package(folder, out):
    source = folder.parent.name
    entries = list(folder.glob("*.actPlugin"))
    require(len(entries) == 1, "expected one top-level .actPlugin")
    entry = entries[0]
    require(entry.stat().st_size <= 262144, "entry exceeds 256 KiB")
    raw = entry.read_bytes()
    header, end, _ = raw[:8192].partition(b"*/")
    require(header.startswith(b"/* actone") and end, "missing or oversized header")
    m = json.loads(header[9:].decode(), object_pairs_hook=unique)
    validate(m, source)
    subprocess.run(["node", "--check"], input=raw.decode(), text=True, check=True)
    names = [entry.name, *m.get("assets", [])]
    require(len(names) <= 128 and len(set(n.lower() for n in names)) == len(names), "duplicate or excessive assets")
    actual = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
    require(actual - set(names) <= {"README.md", "LICENSE", "AUTHOR"} and set(names) <= actual, "missing or undeclared asset")
    author = "ActOne" if source == "Official" else (folder / "AUTHOR").read_text().strip()
    require(0 < len(author) <= 100, "invalid author")
    if source == "Community":
        require((folder / "LICENSE").is_file(), "community license required")
    digest = hashlib.sha256()
    archive = io.BytesIO()
    size = 0
    with zipfile.ZipFile(archive, "w") as z:
        for name in sorted(names):
            require(len(name.encode()) <= 512 and not any(c in name for c in ("\\",":","\0")) and all(part not in ("",".","..") for part in name.split("/")), "invalid path")
            require(name == entry.name or not name.lower().endswith(".actplugin"), "multiple entry files")
            path = folder / name
            size += path.stat().st_size
            require(size <= 8388608, "package exceeds 8 MiB")
            data = path.read_bytes()
            digest.update(name.encode() + b"\0" + len(data).to_bytes(8, "little") + data)
            z.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    data = archive.getvalue()
    sha = hashlib.sha256(data).hexdigest()
    (out / "Packages" / (sha + ".zip")).write_bytes(data)
    return dict(manifest=m, source=source, author=author, digest=digest.hexdigest(), sha256=sha)


def build(root, out):
    require(not root.is_symlink() and not any(p.is_symlink() for p in root.rglob("*")), "symlinks forbidden")
    (out / "Packages").mkdir(parents=True, exist_ok=True)
    items = []
    ids = set()
    for folder in sorted(root.glob("*/*")):
        require(folder.parent.name in ("Community", "Official"), "unknown plugin group")
        if folder.name == ".gitkeep":
            continue
        print("Validating", folder)
        item = package(folder, out)
        name = item["manifest"]["id"]
        require(name not in ids, "duplicate plugin id")
        ids.add(name)
        items.append(item)
    require(items, "empty catalog")
    return items


def sign(payload, pem, public_key):
    with tempfile.TemporaryDirectory() as tmp:
        key = Path(tmp) / "private.pem"
        key.write_text(pem)
        message = Path(tmp) / "payload"
        message.write_bytes(payload)
        public = subprocess.check_output(["openssl", "pkey", "-in", key, "-pubout", "-outform", "DER"])
        require(public[-32:] == base64.b64decode(public_key), "signing key does not match ActOne")
        sig = subprocess.check_output(["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", key, "-in", message])
        return base64.b64encode(sig).decode()


if __name__ == "__main__":
    secret = os.environ.pop("PLUGIN_SIGNING_KEY", "")
    out = Path(sys.argv[1])
    items = build(Path("Plugins"), out)
    payload = json.dumps(dict(schema=1, serial=int(os.getenv("GITHUB_RUN_NUMBER","0")), plugins=items), separators=(",",":"))
    if "--sign" in sys.argv:
        signature = sign(payload.encode(), secret, PUBLIC_KEY)
        envelope = json.dumps(dict(payload=payload, signature=signature), separators=(",",":"))
        require(len(envelope) <= 2097152, "catalog exceeds 2 MiB")
        (out / "registry.json").write_text(envelope)
