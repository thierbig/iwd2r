"""CVidMode::DisableScissoring (0x7BC1C0): glDisable(GL_SCISSOR_TEST) and the result
check, only with a 3D-accelerated video ([g_pChitin+0x91C]).  Fixture: gl_fixture.
"""
import gl_fixture as gf

CASE = {
    'name': 'CVidMode::DisableScissoring',
    'short': 'CVidMode::DisableScissoring',
    'exe': 0x7BC1C0,
    'ours': ('map', '?DisableScissoring@CVidMode@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': gf.gl_extra('glDisable'),
    'returns': 'void',
}

SETS = {
    'on': {'is3d': 1, 'engine': True},
    'software': {'is3d': 0, 'engine': True},
    'noengine': {'is3d': 1, 'engine': False},
}


def build(side, inp, pe, addrs, ctx):
    r = gf.Rig(side, pe, addrs, ctx, 'thiscall', 0x10, [])
    r.chitin(inp['engine'], inp['is3d'])
    r.gl('glDisable')
    return r.m
