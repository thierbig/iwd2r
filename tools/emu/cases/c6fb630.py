"""0x6FB630 CGameSprite::AIUpdateFly() -- one step of a bird's or bat's
flight, the straight arcs (m_circleFacing == 0).

The step at 0x6FB8DA moves the creature by radius * step / length along the
direction (0, 4, 8 or 12), stores the new counter (0x6FB9DE-0x6FBA06) and asks
for SEQ_READY when the counter PLUS ONE has reached the length (0x6FB9FA adds
the second 1.0, 0x6FBA0C compares): the sets around the end of the arc check
that second 1.0.  SetSequence is stubbed on both sides and its argument is
compared.  Both sides do the arithmetic for real.

Not driven here: the circling arm (m_circleFacing != 0: cos, sin and
SetDirection), which ends in the same instructions.
"""

import struct

CASE = {
    'name': 'CGameSprite::AIUpdateFly',
    'short': 'AIUpdateFly',
    'exe': 0x6FB630,
    'ours': 'CGameSprite::AIUpdateFly',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x5800,
    'members': ('m_pos', 'm_posOld', 'm_radius', 'm_circleFacing',
                'm_fCircleChange', 'm_fCurrCircleChange', 'm_nDirection',
                'm_nNewDirection'),
    'field_mapped': True,
    'vptr_norm': True,
    'strings': [],
    'extra': {
        'seq_orig': 0x707230,
        'seq_ours': ('map', '?SetSequence@CGameSprite@@QAEXF@Z'),
    },
    'returns': 'void',
}


def _off(v):
    return v[0] if isinstance(v, tuple) else v


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']     # every member used lies below it
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = {k: _off(v) for k, v in ctx['off'][side].items()}
    m.set_this(off['m_pos'], struct.pack('<ii', 1000, 900))
    m.set_this(off['m_posOld'], struct.pack('<ii', *inp['old']))
    m.set_this(off['m_radius'], struct.pack('<h', inp['radius']))
    m.set_this(off['m_circleFacing'], b'\0')
    m.set_this(off['m_fCircleChange'], struct.pack('<d', inp['length']))
    m.set_this(off['m_fCurrCircleChange'], struct.pack('<d', inp['cur']))
    m.set_this(off['m_nDirection'], struct.pack('<h', inp['dir']))
    m.set_this(off['m_nNewDirection'], struct.pack('<h', inp['dir']))
    m.add_stub({'name': 'CGameSprite::SetSequence', 'kind': 'code',
                'addr': addrs['seq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                'default': {'ret': 0}})
    return m


W = dict(old=(500, 400), radius=90, length=10.0, cur=3.0, dir=0)

SETS = {
    # nothing to do: the arc is over
    'over': dict(W, cur=10.0),
    'past': dict(W, cur=11.0),
    # the four straight directions in the middle of an arc
    'mid-south': dict(W),
    'mid-west': dict(W, dir=4),
    'mid-north': dict(W, dir=8),
    'mid-east': dict(W, dir=12),
    # the counter becomes length - 2: one more step before the end
    'end-minus-2': dict(W, cur=7.0),
    # the counter becomes length - 1: READY already (the second 1.0)
    'end-minus-1': dict(W, cur=8.0),
    'end': dict(W, cur=9.0),
    # the step is cut to the length
    'cut-step': dict(W, cur=9.5, dir=12),
    # an arc of one step
    'one-step': dict(W, length=1.0, cur=0.0, dir=4),
    'two-steps': dict(W, length=2.0, cur=0.0, dir=8),
    'odd-length': dict(W, length=7.0, cur=5.0, radius=-37, dir=12),
}
