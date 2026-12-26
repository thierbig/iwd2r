"""0x7B16E0 CVidTile::CVidTile

Runs the CVidImage constructor (0x7b16e3), then clears pRes at +0xA0 and
m_dwFlags at +0xA4; returns `this`.  The base constructor has its own case
(c7aca60) and is stubbed.
"""

from vid_small import object_case, side_addr, small

CASE = small('CVidTile::CVidTile', 0x7B16E0,
             '??0CVidTile@@QAE@XZ',
             'CVidTile', 0xA8, 'ptr', extra={
    'base': 0x7ACA60, 'base_ours': ('map', '??0CVidImage@@QAE@XZ')})


def fixture(m, side, inp, addrs, this, alloc):
    m.add_stub({'name': 'CVidImage::CVidImage', 'kind': 'code',
                'addr': side_addr(addrs, side, 'base'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None], 'ret': 'ecx'})


build = object_case(0xA8, args=(), fixture=fixture)

SETS = {
    'construct': dict(),
}
