"""CResSpell::CResSpell (exe 0x4019E0) - thiscall(), returns this.

Runs CRes's constructor (0x77E250, stubbed), clears m_bParsed, m_pAbilities,
m_pEffects and m_pHeader and stores the class's vtable.  The block is filled
with 0xA5 first, so a member that one side leaves alone shows.
"""
CASE = {
    'name': 'CResSpell::CResSpell', 'short': 'CResSpell::CResSpell',
    'exe': 0x4019E0, 'ours': ('map', '??0CResSpell@@QAE@XZ'),
    'convention': 'thiscall', 'this_class': 'CResSpell', 'this_size': 0x60,
    'members': ('m_pAbilities', 'm_pEffects', 'm_pHeader', 'm_bParsed'),
    'field_mapped': False, 'vptr_norm': True, 'returns': 'ptr',
    'extra': {'base_orig': 0x77E250, 'base_ours': ('map', '??0CRes@@QAE@XZ')},
}


def build(side, inp, pe, addrs, ctx):
    import spell_model
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    if side == 'ours':
        spell_model.ours_offsets(ctx['pdb'])
    this = blk_alloc(0x60)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x60, [])
    m.uc.mem_write(this, bytes([inp['fill']]) * 0x60)
    m.add_stub({'name': 'CRes::CRes', 'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'action': lambda _m, a: (a[0], ['this'])})
    m.at_end.append(lambda: ['members', [bytes(m.uc.mem_read(this + 4, 0x5C)).hex()]])
    return m


SETS = {'dirty': dict(fill=0xA5), 'zero': dict(fill=0)}
