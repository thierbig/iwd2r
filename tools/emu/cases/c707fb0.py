"""0x707FB0 CGameSprite::SetTargetFly(BYTE circleType, BYTE facing,
LONG radius) -- the start of a bird's or bat's flight arc.

Clears the path state, stores radius and side, copies m_pos to m_posOld and
sets the walk sequence; FLY_0 (0) is a straight arc of radius / move scale
steps, the others a part of a circle whose centre lies beside the creature.
The side is a signed byte (0x70815E, 0x7081F9), and the direction that picks
the centre is 4 * ((dir + 2) / 4) MODULO 16 (0x708126 and eax,8000000Fh), so
14 and 15 are south like 0 and 1: the 'dir-14' and 'dir-15' sets.

DropSearchRequest and SetSequence are stubbed on both sides, the animation's
GetMoveScale answers through a planted vtable (slot +40h on both sides).  The
floating-point fields are computed for real on both sides.  m_pPath is NULL.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameSprite::SetTargetFly',
    'short': 'SetTargetFly',
    'exe': 0x707FB0,
    'ours': 'CGameSprite::SetTargetFly',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x5800,
    'members': ('m_pos', 'm_posOld', 'm_radius', 'm_circleFacing',
                'm_fCircleChange', 'm_fCurrCircleChange', 'm_nDirection',
                'm_fDirectionOffset', 'm_pPath', 'm_pathSearchInvalidDest',
                'm_turningAbout', 'm_walkBackwards', 'm_animation'),
    'field_mapped': True,
    'vptr_norm': True,
    'strings': [],
    'extra': {
        'seq_orig': 0x707230,
        'seq_ours': ('map', '?SetSequence@CGameSprite@@QAEXF@Z'),
        'drop_orig': 0x6FF320,
        'drop_ours': ('map', '?DropSearchRequest@CGameSprite@@QAEXXZ'),
    },
    'returns': 'void',
}

EXE_ANIM = 0x50F0       # m_animation.m_animation, the type object
V_MOVESCALE = 0x40


def _off(v):
    return v[0] if isinstance(v, tuple) else v


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']     # every member used lies below it
    this = blk_alloc(size)
    anim = blk_alloc(0x10)
    vtable = blk_alloc(0x100)
    values = (inp['circle'], inp['facing'], inp['radius'] & 0xFFFFFFFF)
    args = [(name, blk_alloc(4), 4, 'val') for name in ('circleType', 'facing', 'radius')]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, args)
    for (name, *_), value in zip(args, values):
        m.set_arg(name, 0, struct.pack('<I', value))
    off = {k: _off(v) for k, v in ctx['off'][side].items()}
    if side == 'orig':
        panim = EXE_ANIM
    else:
        import layout
        panim = layout.nested_offset(Path(pe.path).with_suffix('.pdb'),
                                     'CGameSprite',
                                     ('m_animation', 'm_animation'))
    m.set_this(off['m_pos'], struct.pack('<ii', 1000, 900))
    m.set_this(off['m_nDirection'], struct.pack('<h', inp['dir']))
    m.set_this(off['m_fCurrCircleChange'], struct.pack('<d', 5.0))
    m.set_this(off['m_fDirectionOffset'], struct.pack('<d', 0.25))
    m.set_this(off['m_pathSearchInvalidDest'], struct.pack('<I', 1))
    m.set_this(off['m_turningAbout'], struct.pack('<I', 1))
    m.set_this(off['m_walkBackwards'], struct.pack('<I', 1))
    m.set_this(panim, struct.pack('<I', anim))
    m.uc.mem_write(anim, struct.pack('<I', vtable))
    m.uc.mem_write(vtable + V_MOVESCALE, struct.pack('<I', STUB_PAGE + V_MOVESCALE))
    m.add_stub({'name': 'CGameAnimationType::GetMoveScale', 'kind': 'code',
                'addr': STUB_PAGE + V_MOVESCALE, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['scale']}})
    m.add_stub({'name': 'CGameSprite::DropSearchRequest', 'kind': 'code',
                'addr': addrs['drop_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::SetSequence', 'kind': 'code',
                'addr': addrs['seq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                'default': {'ret': 0}})
    return m


LEFT, RIGHT = 1, 0xFF
W = dict(circle=1, facing=LEFT, radius=90, dir=0, scale=9)

SETS = {
    'straight': dict(W, circle=0, facing=RIGHT, dir=4),
    'straight-truncates': dict(W, circle=0, radius=95, scale=10),
    **{'left-dir-%d' % d: dict(W, dir=d) for d in range(16)},
    **{'right-dir-%d' % d: dict(W, dir=d, facing=RIGHT)
       for d in (0, 3, 6, 9, 12, 14, 15)},
    'long-arc': dict(W, circle=4, radius=333, dir=8, scale=7),
    'radius-truncates': dict(W, radius=0x10010, dir=4),
    'negative-radius': dict(W, radius=-50, dir=12, facing=RIGHT),
}
