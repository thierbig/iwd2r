"""CSpell::Demand (exe 0x54A380) - thiscall(), returns BOOL.

Demands the spell file (0x401A30).  FALSE for an empty name (0x54A383, compared
with "") or no resource; otherwise whether the resource pointer is still there
after the call (0x54A3A8 reads it again).
"""
import struct

CASE = {
    'name': 'CSpell::Demand', 'short': 'CSpell::Demand',
    'exe': 0x54A380, 'ours': ('map', '?Demand@CSpell@@QAEHXZ'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0x10, 'members': (),
    'field_mapped': False, 'returns': 'u32',
    'extra': {'demand_orig': 0x401A30, 'demand_ours': ('map', '?Demand@CResSpell@@QAEPAXXZ')},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    if side == 'ours':
        import layout
        off = layout.our_offsets(ctx['pdb'], 'CSpell')
        assert (off['pRes'][0], off['cResRef'][0]) == (4, 8)
    this, res = blk_alloc(0x10), blk_alloc(0x60)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    m.set_this(0, struct.pack('<II8s', 0, res if inp['res'] else 0, inp['name']))

    def call(_m, a):
        if inp.get('lost'):                  # the callee drops the resource
            m.uc.mem_write(this + 4, bytes(4))
        return inp['ret'], ['the resource' if a[0] == res else hex(a[0])]
    m.add_stub({'name': 'CResSpell::Demand', 'kind': 'code', 'addr': addrs['demand_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'action': call})
    return m


SETS = {
    'ok': dict(name=b'SPWI101', res=1, ret=1),
    'callee-zero': dict(name=b'SPWI101', res=1, ret=0),
    'lost': dict(name=b'SPWI101', res=1, ret=1, lost=1),
    'no-name': dict(name=b'', res=1, ret=1),
    'no-res': dict(name=b'SPWI101', res=0, ret=1),
    'nothing': dict(name=b'', res=0, ret=1),
    'full-name': dict(name=b'SPWI1019', res=1, ret=1),
}
