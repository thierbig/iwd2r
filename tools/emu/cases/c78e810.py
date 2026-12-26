"""0x78E810 CChitin::UnloadFonts() -> void.

Exe: jmp 0x7a0a40 (CVidFont::UnloadAllFonts).

The callee is stubbed on both sides; the case shows it is called once and
nothing else happens.
"""

CASE = {
    'name': 'CChitin::UnloadFonts',
    'short': 'UnloadFonts',
    'exe': 0x78E810,
    'ours': ('map', '?UnloadFonts@CChitin@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x1B00,
    'members': (),
    'field_mapped': False,
    'extra': {
        'unload_orig': 0x7A0A40,
        'unload_ours': ('map', '?UnloadAllFonts@CVidFont@@SAXXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESP
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    off = ctx['off'][side]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.add_stub({'name': 'CVidFont::UnloadAllFonts', 'kind': 'code',
                'addr': addrs['unload_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0})
    m.at_end.append(lambda: ['stack after return',
                             ESP0 - m.uc.reg_read(UC_X86_REG_ESP)])
    return m


SETS = {
    'one': dict(),
}
