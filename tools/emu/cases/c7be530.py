"""CVidInf::DoTextOut3d(UINT, const CString&, int, int, COLORREF) -- exe 0x7BE530.

Text in the mode's own font (+0x178): SetColor(color, 0, 0), then TextOut3d at
(x, y + 16) clipped to the whole screen.  nSurface is not used.
"""
import struct

from vid3d_fixture import Fixture, draw_case

NAMES = ('Font_SetColor', 'Font_TextOut3d')
CASE = draw_case(0x7BE530, 'CVidInf::DoTextOut3d', '?DoTextOut3d@CVidInf@@QAEXIABVCString@@HHI@Z', 'thiscall',
                 NAMES, data=('gchitin', 'scrw', 'scrh'))

SETS = {
    'plain': {'x': 10, 'y': 20, 'color': 0x00FFFFFF, 'screen': (800, 600)},
    'negative': {'x': -10, 'y': -17, 'color': 0x12345678, 'screen': (1920, 1080)},
}


def build(side, inp, pe, addrs, ctx):
    f = Fixture(side, pe, addrs, NAMES, 'thiscall', this=0x740,
                args=[('nSurface', struct.pack('<I', 3), 'val'), ('sText', b'\0' * 4, 'ref'),
                      ('x', struct.pack('<i', inp['x']), 'val'), ('y', struct.pack('<i', inp['y']), 'val'),
                      ('color', struct.pack('<I', inp['color']), 'val')])
    f.put(f.cell('scrw'), '<H', inp['screen'][0])
    f.put(f.cell('scrh'), '<H', inp['screen'][1])
    return f.m
