"""Run only in an isolated Max Batch process; never in a user's open scene."""
import json
import sys
import traceback
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from pymxs import runtime as rt
from inu_max import settings
from inu_max.adapter import scene_read as SR, selection as S

settings._save = lambda: None
result = {}
try:
    rt.resetMaxFile(rt.Name('noPrompt'))
    a, b = rt.Box(name='bulk_a'), rt.Box(name='bulk_b')
    rt.select(rt.Array(a, b))
    handles = lambda: [int(rt.getHandleByAnim(n)) for n in rt.selection]
    before = handles()
    mode = str(rt.getCommandPanelTaskMode())
    fast = SR.mesh_data(a, read_normals=False)
    assert fast.faces and not fast.normals
    assert handles() == before and str(rt.getCommandPanelTaskMode()) == mode
    assert len(a.modifiers) == 0
    full = SR.mesh_data(a)
    assert fast.faces == full.faces and fast.verts == full.verts
    assert len(full.normals) == len(full.faces)
    assert handles() == before and len(a.modifiers) == 0
    S.set_prop([a], 'ide_flags', 8)
    S.set_prop([b], 'ide_flags', 32)
    S.edit_ide_flags(a, True, bit=4)
    assert [S.get_prop(n, 'ide_flags', 0) for n in (a, b)] == [12, 36]
    S.put_field(S.ide_edit_targets(a), 'txd_name', 'shared_wall')
    assert all(S.get_field(n, 'txd_name', '') == 'shared_wall' for n in (a, b))
    assert handles() == before
    result.update(success=True, faces=len(fast.faces))
except Exception:
    result.update(success=False, traceback=traceback.format_exc())
    raise
finally:
    out = ROOT / 'dev/tests/e2e/.tmp-tests'
    out.mkdir(exist_ok=True)
    (out / 'bulk_export_runtime_result.json').write_text(
        json.dumps(result, indent=2), encoding='utf-8')
