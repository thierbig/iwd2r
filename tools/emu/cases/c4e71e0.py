"""emu case 0x4E71E0 CImmunitiesWeapon::OnList(const CWeaponIdentification&).

exe (listing /tmp/t199/d_4E71E0.txt, 20 instrs): identical walk to
0x4E6FB0 ([ecx+4] head, nodes advance at [esi], data pointer at node+8),
but the per-node call is `push <wi*> / mov ecx, <other> / call 0x4E70A0`
-- CWeaponIdentification::OfType(this=other, wi), one stack arg; first
TRUE short-circuits; empty list -> 0; `ret 4`.

ours (src/CImmunities.cpp:354): same shape over the CImmunitiesWeapon
list, calling ?OfType@CWeaponIdentification@@QBEHABV1@@Z.  Records here
are CWI blobs (14 bytes; src/CImmunities.h:52 static_asserts the size).

Same fixture/stub contract as c4e6fb0; only the record size and the
stub arity differ.
"""

import struct

CASE = {
    'name': 'CImmunitiesWeapon::OnList',
    'short': 'Weapon-OnList',
    'exe': 0x4E71E0,
    'ours': ('map', '?OnList@CImmunitiesWeapon@@QAEHABVCWeaponIdentification@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'oft': 0x4E70A0,
        'oft_ours': ('map', '?OfType@CWeaponIdentification@@QBEHABV1@@Z'),
    },
}

REC = 0xE  # sizeof CWeaponIdentification (static_asserted ours-side)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    other = blk_alloc(REC)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('other', other, REC, 'ref')])
    m.uc.mem_write(other, struct.pack('<IHHI', inp['cmp'], 0, 0, 0))

    chain = [blk_alloc(0xC) for _ in inp['vals']]
    recs = [blk_alloc(REC) for _ in inp['vals']]
    for rec, v in zip(recs, inp['vals']):
        m.uc.mem_write(rec, struct.pack('<IHHI', v, 0, 0, 0))
    for i, node in enumerate(chain):
        nxt = chain[i + 1] if i + 1 < len(chain) else 0
        prv = chain[i - 1] if i else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, prv, recs[i]))
    m.uc.mem_write(this, struct.pack('<IIII', 0, chain[0] if chain else 0,
                                     chain[-1] if chain else 0, len(chain)))
    m.add_stub({'name': 'CWeaponIdentification::OfType', 'kind': 'code',
                'addr': a('oft'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None], 'default': {'ret': inp['cmp']},
                'inline_ok': True})
    return m


SETS = {
    'empty0': dict(cmp=0, vals=[]),
    'first1': dict(cmp=1, vals=[5]),
    'second1': dict(cmp=0, vals=[5, 8]),
    'none': dict(cmp=0, vals=[1, 2]),
    'three2': dict(cmp=1, vals=[9, 9, 9]),
}
