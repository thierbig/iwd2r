"""CResSpell::Demand (exe 0x401A30) - thiscall(), returns the data pointer.

CRes::Demand (0x77E390, stubbed) loads the file; the header is parsed when it
was not yet, or when this is the first demand (0x401A3E, 0x401A49: jg 1).
Parse 0x401BD0 runs for real.  NULL when nothing could be parsed (0x401A5B).
Ours holds the resource's lock around the test and the parse (DEVIATION,
docs/evidence/401A30.md).
"""
CASE = {
    'name': 'CResSpell::Demand', 'short': 'CResSpell::Demand',
    'exe': 0x401A30, 'ours': ('map', '?Demand@CResSpell@@QAEPAXXZ'),
    'convention': 'thiscall', 'this_class': 'CResSpell', 'this_size': 0x60,
    'members': ('m_pAbilities', 'm_pEffects', 'm_pHeader', 'm_bParsed'),
    'field_mapped': False, 'returns': 'ptr',
    'extra': {'demand_orig': 0x77E390, 'demand_ours': ('map', '?Demand@CRes@@QAEPAXXZ')},
}


def build(side, inp, pe, addrs, ctx):
    import spell_model
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x60)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x60, [])
    file = spell_model.plant(m, side, ctx, this, inp['parsed'], inp['demands'])
    if inp['parsed']:                        # pointers of an earlier load
        m.uc.mem_write(this + 0x50, b'\x11' * 12)
    m.add_stub({'name': 'CRes::Demand', 'kind': 'code', 'addr': addrs['demand_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': file if inp['data'] else 0})
    return m


SETS = {f'data{d}-parsed{p}-demands{n}': dict(data=d, parsed=p, demands=n)
        for d in (0, 1) for p in (0, 1) for n in (0, 1, 2)}
