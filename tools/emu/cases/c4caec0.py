"""0x4CAEC0 CGameStatsSprite::CGameStatsSprite() - differential emu case.

Exe shape (objdump 0x4CAEC0-0x4CB05A, 69 instrs):
  SEH frame; esi = this
  construct_array(esi+0x24, 0xE, 4, 0x4CAE30, 0x78E730) and
    construct_array(esi+0x5C, 0xE, 4, 0x4CAE30, 0x78E730):
    the compiler-built construction of m_pSpellStats[4] and
    m_pWeaponStats[4] runs the row-11 elem ctor per element.
    Geometry pins the (ptr, elemsize, count) order: 4 * 0xE = 0x38
    spans +0x24..+0x5C and +0x5C..+0x94 exactly (class is 0x94,
    static_assert'd; arrays step by 0xE per the header comment).
  [esi] = -1 (m_strStrongestKillName); dword stores of 0 at
    +4/+C/+8/+10/+14/+18/+1C/+20 (scrambled order, all zero)
  two loops from edi=esi+0x30 and esi+0x68, ebp=4 iters, stride 0xE:
    push 0x8C5CF8 (empty CString); lea edx,[esp+0x18]; push edx;
    lea ecx,[edi-8]; call 0x78AD40 CResRef::operator=  (SRET-thiscall,
    Task 203 - hidden ret-temp is stack arg 0)
    word [edi] = 0; add edi,0xE; dec ebp; jne
    -> CResRef dests +0x28/+0x36/+0x44/+0x52 and +0x60/+0x6E/+0x7C/+0x8A,
       m_nTimesUsed words +0x30/+0x3E/+0x4C/+0x5A and +0x68/+0x76/+0x84/+0x92
  eax = this; ret (thiscall, no stack args)

Ours (src/CGameStatsSprite.cpp:16) is the same: MSVC constructs the
two arrays via its CRT vector-constructor iterator (prologue, before
the body - same order as the exe's construct_array calls), the body
stores the nine scalars, then the two re-init loops assign
m_cResRef = "" + m_nTimesUsed = 0 per element.

Fixture: no stubs at all - both sides run native end to end
(construct_array / eh vector ctor iterator / elem ctor / exe's
out-of-line operator= reading the empty CString at 0x8C5CF8 in its
own image).  Recorded call lists only include STUBBED callees, so the
out-of-line-vs-inline operator= call-shape difference cannot DIFF the
call stream (Task 208 mechanism).  vptr_norm=True zaps the vtable
stores (exe 0x84C688 vs ours' own vtable, Task 184 precedent);
SEH/TIB writes are dropped by the default keep().

Write GRANULARITY may differ (exe's operator= vs ours' inlined
zero-fill of the 8-byte CResRef; scalar store grouping), which at
worst demotes sets to EQUAL(state) with identical values - the
accepted pass per Task 208 (6 EQUAL(state) sets there).

The three sets vary the preseed byte across the whole 0x94 block so
every ctor store either flips a known value (garbage-ff), coincides
with the written value (zero-seed), or takes a third pattern
(pattern-5a).
"""

CASE = {
    'name': 'CGameStatsSprite::CGameStatsSprite()',
    'short': 'CGameStatsSprite ctor: arrays + scalars + re-init loops',
    'exe': 0x4CAEC0,
    'ours': ('map', '??0CGameStatsSprite@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameStatsSprite',
    'this_size': 0x94,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    spr = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', spr, CASE['this_size'], [])

    seed = inp.get('seed', 0xFF)
    m.set_this(0, bytes([seed]) * CASE['this_size'])
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    return m


SETS = {
    # All-0xFF preseed: every ctor store flips a byte (sensitivity).
    'garbage-ff': dict(),
    # Zero preseed: stores that coincide with the preseed must still
    # appear in the write stream.
    'zero-seed':  dict(seed=0x00),
    # Third distinct pattern.
    'pattern-5a': dict(seed=0x5A),
}
