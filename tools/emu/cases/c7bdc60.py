"""CVidInf::ActivateVideoMode3d(CVidMode*, HWND, BOOLEAN) -- exe 0x7BDC60.

Switching from a mode whose GetType() (vtable +0xE0) is 0 does nothing and
returns TRUE.  Otherwise: SetBitsPerPixels(32, FALSE) on the CVideo,
rgbTempPal filled with 0xFF, CreateSurfaces3d (vtable +0x120; FALSE ends the
call with FALSE), the mode stored as CVideo::m_pCurrentVidMode, PreLoadFonts
(CChitin vtable +0xC4).
"""
import struct

import lib_model
from vid3d_fixture import Fixture, draw_case

NAMES = ('SetBitsPerPixels',)
CASE = draw_case(0x7BDC60, 'CVidInf::ActivateVideoMode3d',
                 '?ActivateVideoMode3d@CVidInf@@UAEHPAVCVidMode@@PAUHWND__@@E@Z', 'thiscall', NAMES, 'u32',
                 extra={**lib_model.extra('mem_ours', without=('c_memcpy',)),
                        'pal_orig': 0x9064F8, 'pal_ours': ('map', '?rgbTempPal@CVidImage@@2PAIA')},
                 image=[{'name': 'rgbTempPal', 'orig': 0x9064F8,
                         'ours': ('map', '?rgbTempPal@CVidImage@@2PAIA'), 'size': 0x400}])

SETS = {
    'no_previous': {'prev': None, 'create': 1},
    'previous_type_0': {'prev': 0, 'create': 1},
    'previous_type_1': {'prev': 1, 'create': 1},
    'create_fails': {'prev': None, 'create': 0},
}


def build(side, inp, pe, addrs, ctx):
    prev = inp['prev']
    f = Fixture(side, pe, addrs, NAMES, 'thiscall', this=0x740,
                args=[('pPrevVidMode', b'\0' * 4, 'val'), ('hWnd', struct.pack('<I', 0x1234), 'val'),
                      ('bFullscreen', struct.pack('<I', 1), 'val')])
    other = f.block('previous', 0x10)
    f.slot(f.vtable(other), 0xE0, 'GetType', 0, ret=prev or 0)
    f.slot(f.vtable(f.obj), 0x120, 'CreateSurfaces3d', 0, ret=inp['create'])
    f.slot(f.vtable(f.chitin), 0xC4, 'PreLoadFonts', 0)
    f.put(f.args['pPrevVidMode'], '<I', 0 if prev is None else other)
    f.m.uc.mem_write(f.cell('pal'), bytes(range(256)) * 4)
    if side == 'ours':
        def memset(m, a):
            m.uc.mem_write(a[0], bytes([a[1] & 0xFF]) * a[2])
            return a[0], None
        f.m.add_stub({'name': 'memset', 'kind': 'iat', 'addr': addrs['c_memset_ours'], 'conv': 'cdecl',
                      'nargs': 3, 'pop': 0, 'action': memset})
    return f.m
