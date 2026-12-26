"""0x56EDD0 CProjectileArea::CProjectileArea(radius), see area_ctor.py."""
import area_ctor

CASE = area_ctor.case(0x56EDD0, 'CProjectileArea', '??0CProjectileArea@@QAE@G@Z')
build = area_ctor.build('CProjectileArea', ('radius',), {})

SETS = {'plain': {'radius': 256}, 'upper half': {'radius': 0xCCCC0000 | 200}, 'none': {'radius': 0}, 'large': {'radius': 0xFFFF}}
