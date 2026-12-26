"""0x55D190 CGameAnimationType::GetAttackFrameType(this, BYTE numAttacks,
BYTE speedFactor, BYTE combatFrame)

Exe 0x55D190-0x55D1E2 (ret 0xC): `numAttacks > 5 || speedFactor > 10`
(unsigned BYTE compares) -> AL=0, no calls; `combatFrame > 100` (unsigned)
-> AL=15, no calls; otherwise calls CVidBitmap::GetPixelValue 0x7B30C0
with this = &m_combatRounds[numAttacks-1] computed as
`this + numAttacks*186 - 120` (m_combatRounds at +0x42, stride 0xBA;
numAttacks 0 reads the first bitmap at this-0x78) and stack args
(combatFrame, speedFactor, FALSE) zero-extended to bytes via movzbl.

Ours (src/CGameAnimationType.cpp:390) is the same body; the compiled
function calls the same map symbol ?GetPixelValue@CVidBitmap@@QAEEHHE@Z
through an ILT thunk.  The stub is stubbed on both sides and records this +
the three stack args; arg_masks [None, 0xFF, 0xFF, 0xFF] compare the
receiver address in full (proves the table index) and the args at their
declared byte width.  Sets sweep both gates, the frame gate, every table
index 1..5, the numAttacks==0 negative-offset arm and byte-max values.
Returns 'u8' (AL; the branch arms leave upper EAX residue).
"""

import struct

CASE = {
    'name': 'CGameAnimationType::GetAttackFrameType',
    'short': 'AnimType::GetAttackFrameType',
    'exe': 0x55D190,
    'ours': 'CGameAnimationType::GetAttackFrameType',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'extra': {
        'pix_orig': 0x7B30C0,
        'pix_ours': ('map', '?GetPixelValue@CVidBitmap@@QAEEHHE@Z'),
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    na = blk_alloc(4)
    sf = blk_alloc(4)
    cf = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('numAttacks', na, 4, 'val'),
                 ('speedFactor', sf, 4, 'val'),
                 ('combatFrame', cf, 4, 'val')])
    m.set_arg('numAttacks', 0, struct.pack('<I', inp['na'] & 0xFFFFFFFF))
    m.set_arg('speedFactor', 0, struct.pack('<I', inp['sf'] & 0xFFFFFFFF))
    m.set_arg('combatFrame', 0, struct.pack('<I', inp['cf'] & 0xFFFFFFFF))
    m.add_stub({'name': 'CVidBitmap::GetPixelValue', 'kind': 'code',
                'addr': addrs['pix_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 0xC,
                'arg_masks': [None, 0xFF, 0xFF, 0xFF],
                'default': {'ret': inp.get('pix', 0)}})
    return m


SETS = {
    'gate-na-6':      dict(na=6, sf=0, cf=0),
    'gate-na-ff':     dict(na=0xFF, sf=0, cf=0),
    'gate-sf-11':     dict(na=1, sf=11, cf=0),
    'gate-sf-ff':     dict(na=1, sf=0xFF, cf=0),
    'frame-101':      dict(na=1, sf=0, cf=101),
    'frame-ff':       dict(na=1, sf=0, cf=0xFF),
    'idx-0':          dict(na=0, sf=0, cf=0, pix=0x42),
    'idx-1':          dict(na=1, sf=0, cf=0, pix=0x11),
    'idx-2':          dict(na=2, sf=3, cf=10, pix=0x22),
    'idx-3':          dict(na=3, sf=10, cf=100, pix=0x33),
    'idx-4':          dict(na=4, sf=5, cf=50, pix=0x44),
    'idx-5':          dict(na=5, sf=10, cf=100, pix=0xFE),
}
