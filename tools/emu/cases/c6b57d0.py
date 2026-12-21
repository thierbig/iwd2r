"""0x6B57D0 CGameAnimationTypeMonsterMulti::CalculateFxRectMax.

Exe 0x6B57D0-0x6B57E6 (23 B): loads the vtable pointer from this (+0), pushes
the three arguments (posZ, ptReference, rFx) and calls virtual slot +4
(CalculateFxRect).  Ours src/CGameAnimationTypeMonsterMulti.cpp:268 is the
same delegation `CalculateFxRect(rFx, ptReference, posZ);`; the base class's
constant-store body (0x6A1F20) is NOT used by Multi.  Fixture: this block
with a fake vtable whose +4 slot points at the CalculateFxRect target, which
is stubbed on both sides (exe 0x6B5B80, ours map symbol) to record receiver
and the three forwarded args; arguments/poisoned output blocks pin the
forwarding and prove nothing is written by this 23-byte body.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterMulti::CalculateFxRectMax',
    'short': 'Multi::CalculateFxRectMax',
    'exe': 0x6B57D0,
    'ours': '?CalculateFxRectMax@CGameAnimationTypeMonsterMulti@@UAEXAAVCRect@@AAVCPoint@@H@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 16,
    'members': (),
    'field_mapped': False,
    'extra': {
        'target_orig': 0x6B5B80,
        'target_ours': ('map', '?CalculateFxRect@CGameAnimationTypeMonsterMulti@@UAEXAAVCRect@@AAVCPoint@@H@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(16)
    vt = blk_alloc(8)
    rfx = blk_alloc(16)
    ptref = blk_alloc(8)
    pz = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 16,
                [('rFx', rfx, 16, 'ref'), ('ptReference', ptref, 8, 'ref'),
                 ('posZ', pz, 4, 'val')])
    m.set_arg('rFx', 0, struct.pack('<iiii', *inp['rfx']))
    m.set_arg('ptReference', 0, struct.pack('<ii', *inp['pt']))
    m.set_arg('posZ', 0, struct.pack('<i', inp['posz']))
    m.uc.mem_write(this, struct.pack('<I', vt))
    m.uc.mem_write(vt, struct.pack('<II', 0, addrs['target_' + side]))
    m.add_stub({'name': 'CalculateFxRect', 'kind': 'code',
                'addr': addrs['target_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    return m


SETS = {
    's01-typical': dict(rfx=(0, 0, 64, 48), pt=(10, 20), posz=0),
    's02-negatives': dict(rfx=(-1, -2, -64, -48), pt=(-10, -20), posz=-7),
    's03-edge': dict(rfx=(0x7FFFFFFF, -0x7FFFFFFF, 1, -1),
                     pt=(0x7FFFFFFF, -0x7FFFFFFF), posz=0x7FFFFFFF),
}
