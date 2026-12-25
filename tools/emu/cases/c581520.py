"""0x581520 CProjectile8515DC::Render (item 00RING23's beam): the original's
body is the Scorcher's Render 0x57B780 once more (its assert says line 3167), so
this drives it with the fixture of c57b780."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('c57b780_for_581520', Path(__file__).with_name('c57b780.py'))
_scorcher = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_scorcher)

CASE = _scorcher.CASE
CASE.update({
    'name': 'CProjectile8515DC::Render',
    'short': '8515DC::Render',
    'exe': 0x581520,
    'ours': ('map', '?Render@CProjectile8515DC@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z'),
    'this_class': 'CProjectile8515DC',
    'this_size': 0x2B6,
})
build = _scorcher.build
SETS = _scorcher.SETS
