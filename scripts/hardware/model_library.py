# SPDX-License-Identifier: MIT
"""Resolve the project-local, footprint-relative STEP set, also for scratch rebuilds."""
import hashlib
import json
import shutil
from pathlib import Path

HOME = (Path(__file__).resolve().parents[2] / "hardware") / "studio" / "3dmodels"
PREFIX = "${KIPRJMOD}/../3dmodels/"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(folder, footprint):
    # A staged project may have corrected models still under review. Compare
    # them with the manifest beside its boards until the set is published.
    local = folder.parent / "3dmodels" / "index.json"
    manifest = local if local.is_file() else HOME/"index.json"
    catalog = json.loads(manifest.read_text(encoding="utf8"))
    info = catalog[footprint]
    filename = info["file"]
    assert Path(filename).name == filename and filename.endswith(".step")
    return info,folder.parent/"3dmodels"/filename


def attach(k, folder, fp):
    info, path = resolve(folder,fp.GetFPIDAsString())
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        shutil.copyfile(HOME/path.name,path)
    assert digest(path)==info["sha256"], path
    if path.parent.resolve()!=HOME.resolve():
        for sidecar in ("index.json","README.md"):
            source = HOME/sidecar
            if source.is_file() and not (path.parent/sidecar).exists():
                shutil.copyfile(source,path.parent/sidecar)
    part=k.FP_3DMODEL()
    part.m_Filename=PREFIX+path.name
    fp.Models().clear()
    fp.Models().push_back(part)


def verify(folder, fp):
    info, path = resolve(folder,fp.GetFPIDAsString())
    model, = fp.Models()
    assert model.m_Filename == PREFIX+path.name and model.m_Show,fp.GetReference()
    assert digest(path)==info["sha256"],path
    for name,expected in (("m_Offset",0),("m_Rotation",0),("m_Scale",1)):
        v=getattr(model,name)
        assert (v.x,v.y,v.z)==(expected,)*3, (fp.GetReference(),name)
