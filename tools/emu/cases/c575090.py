"""0x575090 CProjectileArea850384::CProjectileArea850384: an area projectile with a
set of its own; the base constructor 0x56EDD0 runs for real.  See area_ctor.py."""
import area_ctor

CASE = area_ctor.case(0x575090, 'CProjectileArea850384', '??0CProjectileArea850384@@QAE@XZ')
build = area_ctor.build('CProjectileArea850384', (), {0x65E: 'm_struckTargets'})

SETS = {'plain': {}}
