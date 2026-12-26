"""CResSpell::GetAbilityEffectNo (exe 0x401B20) - thiscall(int nAbility), ret 4.

Returns that ability's effect count, the WORD at +0x1E (0x401B46), or
0 when the file is not parsed or nAbility is negative or not below
the header's ability count (WORD +0x68, unsigned).
"""
import struct

CASE = {
    'name': 'CResSpell::GetAbilityEffectNo', 'short': 'CResSpell::GetAbilityEffectNo',
    'exe': 0x401B20, 'ours': ('map', '?GetAbilityEffectNo@CResSpell@@QAEHH@Z'),
    'convention': 'thiscall', 'this_class': 'CResSpell', 'this_size': 0x60,
    'members': ('m_pAbilities', 'm_pHeader', 'm_bParsed'),
    'field_mapped': False, 'returns': 'u32', 'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    import spell_model
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, arg = blk_alloc(0x60), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x60, [('nAbility', arg, 4, 'val')])
    m.uc.mem_write(arg, struct.pack('<i', inp['n']))
    file = spell_model.plant(m, side, ctx, this, inp.get('parsed', 1),
                             data=spell_model.spl(((0, 3), (3, 0xFFFE), (5, 1))))
    if 'count' in inp:
        m.uc.mem_write(file + 0x68, struct.pack('<H', inp['count']))
    return m


SETS = {
    'first': dict(n=0), 'second': dict(n=1), 'last': dict(n=2), 'past-end': dict(n=3),
    'negative': dict(n=-1), 'min': dict(n=-0x80000000), 'max': dict(n=0x7FFFFFFF),
    'not-parsed': dict(n=0, parsed=0), 'none': dict(n=0, count=0),
    'count-unsigned': dict(n=2, count=0x8000),
}
