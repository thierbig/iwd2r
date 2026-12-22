"""emu case 0x4E7030 CImmunitiesSpellLevel::operator=(const...&).

exe (listing /tmp/t199/d_4E7030.txt, 0x4E7030..0x4E7047, 17 instrs): self
guard `cmp eax, esi / je` (eax = ecx = this, esi = [esp+8] = &other), then
`mov ecx, 0xa / rep movsd` -- a flat 40-byte copy of m_levels[10] from
&other to this, `mov eax, ecx` (returns this), `ret 4`.  No calls at all.

ours (src/CImmunities.cpp:159): same self guard and 10-dword copy through
CImmunitiesSpellLevel (src/CImmunities.h:28, plain struct, BOOL m_levels[10]
-- not a list), returns *this.

No stubs: the row is a pure struct copy, so the full state compare on the
40-byte this lane is the whole contract.  The self-assign set pins the guard
(both sides must return without disturbing the poisoned block).
"""

import struct

CASE = {
    'name': 'CImmunitiesSpellLevel::operator=',
    'short': 'SpellLevel-op=',
    'exe': 0x4E7030,
    'ours': ('map', '??4CImmunitiesSpellLevel@@QAEAAV0@ABV0@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 40,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(40)
    arg = this if inp.get('self') else blk_alloc(40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 40,
                [('other', arg, 40, 'ref')])
    if not inp.get('self'):
        m.uc.mem_write(arg, struct.pack('<10i',
                                        *[inp['v'] + i * 0x1010101
                                          for i in range(10)]))
    # poison this so every copied dword is proven by the state compare
    m.uc.mem_write(this, b'\xcc' * 40)
    return m


SETS = {
    'copy': dict(v=0x11),
    'copy2': dict(v=0x76543210),
    'self': dict(v=0x33, self=True),
}
