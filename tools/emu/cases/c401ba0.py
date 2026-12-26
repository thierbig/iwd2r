"""CResSpell::Release (exe 0x401BA0) - thiscall(), returns CRes::Release's result.

CRes::Release (0x77E5F0) first; when no demand is left (0x401BB4: jg 0) the
parsed flag and the three pointers are cleared.  The stub counts the demand
down, so the test sees the new count.  Ours holds the resource's lock around
the test (DEVIATION, docs/evidence/401BA0.md).
"""
import struct

CASE = {
    'name': 'CResSpell::Release', 'short': 'CResSpell::Release',
    'exe': 0x401BA0, 'ours': ('map', '?Release@CResSpell@@QAEHXZ'),
    'convention': 'thiscall', 'this_class': 'CResSpell', 'this_size': 0x60,
    'members': ('m_pAbilities', 'm_pEffects', 'm_pHeader', 'm_bParsed'),
    'field_mapped': False, 'returns': 'u32',
    'extra': {'release_orig': 0x77E5F0, 'release_ours': ('map', '?Release@CRes@@QAEHXZ')},
}


def build(side, inp, pe, addrs, ctx):
    import spell_model
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x60)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x60, [])
    spell_model.plant(m, side, ctx, this, inp.get('parsed', 1), inp['demands'])

    def release(_m, a):
        m.uc.mem_write(this + spell_model.DEMANDS, struct.pack('<i', inp['demands'] - 1))
        return inp['ret'], ['this' if a[0] == this else hex(a[0])]
    m.add_stub({'name': 'CRes::Release', 'kind': 'code', 'addr': addrs['release_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'action': release})
    return m


SETS = {
    'last': dict(demands=1, ret=0),
    'last-other-result': dict(demands=1, ret=7),
    'two-left': dict(demands=3, ret=2),
    'one-left': dict(demands=2, ret=1),
    'too-many': dict(demands=0, ret=-1),
    'not-parsed': dict(demands=1, ret=0, parsed=0),
}
