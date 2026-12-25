"""0x7B1770 CVidTile::SetRes

Stores the tile resource at +0xA0 and nothing else (0x7b1774).
"""

from vid_small import object_case, small

CASE = small('CVidTile::SetRes', 0x7B1770,
             '?SetRes@CVidTile@@QAEXPAVCResTile@@@Z',
             'CVidTile', 0xA8, 'void')

build = object_case(0xA8, args=('n',))

SETS = {
    'null': dict(n=0),
    'pointer': dict(n=0x12345678),  # lint: ok (never dereferenced)
}
