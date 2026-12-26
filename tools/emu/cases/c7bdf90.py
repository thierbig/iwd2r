"""CVidInf::CreateSurfaces3d() -- exe 0x7BDF90.

Sets the 32-bit pixel layout of the mode, the desktop size on CChitin, 780
textures, and the OpenGL state: texture 0 bound, texturing on, decal
environment, then texture 2 (CVideo +0x13E) as a 512x512 RGBA image with
nearest filtering; last the NORMAL font of the mode (+0x178).
"""
from vid3d_fixture import Fixture, draw_case

NAMES = ('GetSystemMetrics', 'glBindTexture', 'glEnable', 'glTexEnvf', 'glTexParameterf', 'glPixelStorei',
         'glTexImage2D', 'CheckResults3d', 'Font_SetResRef', 'Font_SetColor', 'Font_Register')
CASE = draw_case(0x7BDF90, 'CVidInf::CreateSurfaces3d', '?CreateSurfaces3d@CVidInf@@UAEHXZ', 'thiscall',
                 NAMES, 'u32', data=('gchitin', 'teximage'))

SETS = {
    'normal': {'double': 0},
    'double_size': {'double': 1},
    'no_engine': {'double': 0, 'engine': False},
}


def build(side, inp, pe, addrs, ctx):
    f = Fixture(side, pe, addrs, NAMES, 'thiscall', this=0x740, engine=inp.get('engine', True))
    f.stub('GetSystemMetrics', action=lambda _f, a: ({0: 1920, 1: 1080}[a[0]], [a[0]]))
    f.slot(f.vtable(f.chitin), 0xD8, 'SetRenderCount', 1, action=lambda _f, a: (0, [f.who(a[0]), a[1] & 0xFF]))
    f.m.uc.mem_write(f.obj + 8, b'\xCD' * 0x738)
    f.put(f.ch('field_2EC'), '<I', inp['double'])
    f.put(f.ch('cVideo.field_13E'), '<I', 77)
    return f.m
