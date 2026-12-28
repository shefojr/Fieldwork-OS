"""Run once after extracting into app/frontend/static/audio."""
import ast
from pathlib import Path
from shutil import copy2

folder = Path(__file__).resolve().parent
dashboard = folder.parents[1] / "dashboard.py"
if folder.parts[-3:] != ("frontend","static","audio") or not dashboard.is_file():
    raise SystemExit("Extract the files directly into app/frontend/static/audio first.")
for name in ("fieldwork_audio.py","player.js","library.mp3","rain.mp3","wind.mp3","key.mp3","mouse.mp3","on.mp3","off.mp3"):
    if not (folder/name).is_file():
        raise SystemExit("Missing file " + name)
source = dashboard.read_bytes().decode("utf-8")
if "_fw_audio" in source:
    raise SystemExit("Audio is already installed.")
tree = ast.parse(source.lstrip("\ufeff"))
lines = source.splitlines(keepends=True)
nl = "\r\n" if "\r\n" in source else "\n"
def locate(name):
    hits = [n for n in ast.walk(tree) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call)
            and isinstance(n.value.func,ast.Name) and n.value.func.id == name]
    if len(hits)!=1:
        raise SystemExit("Expected one call to "+name+"(). No edits made.")
    node = hits[0]
    indent = lines[node.lineno-1][:node.col_offset]
    if indent.strip() or (name=="render_environment" and indent):
        raise SystemExit("Unexpected layout. No edits made.")
    return node.end_lineno,indent
start,_=locate("render_environment")
control,indent=locate("environment_controls")
if control <= start:
    raise SystemExit("Unexpected control order. No edits made.")
lines[control-1]+=nl+indent+'_fw_audio["controls"]()'+nl
lines[start-1]+=nl+'import runpy'+nl+'_fw_audio = runpy.run_path(str(FRONTEND_DIR / "static" / "audio" / "fieldwork_audio.py"))'+nl
modified="".join(lines)+nl+'_fw_audio["render"]()'+nl
compile(modified.encode("utf-8"),str(dashboard),"exec")
backup=dashboard.with_suffix(".py.before-audio")
if backup.exists():
    raise SystemExit("Backup exists. No edits made.")
copy2(dashboard,backup)
temp=dashboard.with_suffix(".py.audio-new")
with temp.open("xb") as out:
    out.write(modified.encode("utf-8"))
temp.replace(dashboard)
print("Audio installed. Backup saved as dashboard.py.before-audio")
