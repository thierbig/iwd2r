"""CVidInf::DestroySurfaces3d(CVidMode*) -- exe 0x7BE210.

Nothing when the next mode's GetType() (vtable +0xE0) is 0.  Otherwise the
mode's font (+0x178) is unloaded, textures 2, 6 and 7 are deleted (6 and 7 are
the locals set at 0x7BE21A and 0x7BE224), then textures 0 .. m_nVRamSurfaces - 1
one by one, then the disposable ones.
"""
from vid3d_fixture import Fixture, draw_case

NAMES = ('Font_Unload', 'glDeleteTextures', 'CheckResults3d', 'DeleteDisposableTextures')
CASE = draw_case(0x7BE210, 'CVidInf::DestroySurfaces3d', '?DestroySurfaces3d@CVidInf@@UAEHPAVCVidMode@@@Z',
                 'thiscall', NAMES, 'u32')

SETS = {
    'no_next': {'next': None, 'n': 3},
    'next_type_0': {'next': 0, 'n': 3},
    'next_type_1': {'next': 1, 'n': 1},
    'no_textures': {'next': None, 'n': 0},
    'all_780': {'next': None, 'n': 780},
    'no_engine': {'next': None, 'n': 2, 'engine': False},
}


def build(side, inp, pe, addrs, ctx):
    f = Fixture(side, pe, addrs, NAMES, 'thiscall', this=0x740, args=[('pNextVidMode', b'\0' * 4, 'val')],
                engine=inp.get('engine', True))
    other = f.block('next', 0x10)
    f.slot(f.vtable(other), 0xE0, 'GetType', 0, ret=inp['next'] or 0)
    f.put(f.args['pNextVidMode'], '<I', 0 if inp['next'] is None else other)
    f.put(f.obj + f.o('CVidInf', 'm_nVRamSurfaces'), '<I', inp['n'])
    return f.m
