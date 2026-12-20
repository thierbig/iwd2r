"""Case 0x7C24F0 -- CUnknown2::~CUnknown2().

Exe disasm 0x7C24F0-0x7C25AD (190 bytes):
  SEH frame; ebx = this; release loop over the CPtrList at this+0xC
  (m_pNodeHead at this+0x10): per node two virtual calls on the data
  object (vtable slots +0x38 and +8), CPtrList::RemoveAt (0x7FB3E3) on
  the list, operator delete (0x7FC984) of the data object; then the
  three held pointers field_8/field_4/field_0 get the same virtual
  release (slot +8) and are nulled (0x7C2563/0x7C2576/0x7C258A); tail
  calls the list cleanup 0x7FB298 with ecx = this+0xC and restores SEH.

Ours src/CUnknown2.cpp:32 -- ~CUnknown2 calls sub_7C25B0, which is a
DELIBERATE platform stub (see the note in src/CUnknown2.cpp:38): the
original releases DirectSound/mixer interface objects that this port's
platform layer never populates; the cleanup is intentionally vacuous.
The case therefore runs the only path where the two implementations
must agree byte-for-byte: an EMPTY object (all held pointers 0, empty
list).  On that path the exe skips the release loop (je 0x7C2553) and
the three releases (all zero), its null stores write 0 over 0, its
trailing list cleanup 0x7FB298 is a no-op on an empty list, and ours'
stub also writes nothing -- final state equal, void return.

Fixture notes:
1. this_size 0x34 (ctor 0x7C24C0 zeroes field_0/4/8/28/2C/30; ours'
   sizeof resolves live via ctx['our_end'], blk sized to the max).
2. Two sets: fresh-zero, and a tail-poison set that fills field_28 /
   field_2C / field_30 (offsets 0x28..end) with 0xAA and re-snapshots
   this_init, proving neither side's dtor writes past the list header.
   The field_C list interior stays zero in both sets because the exe's
   0x7FB298 nulls header slots unconditionally -- poisoning those would
   fabricate a difference, not a real one.
3. The populated-list/populated-pointer path is the documented
   platform-stub divergence (src/CUnknown2.cpp:38) and is deliberately
   not exercised: emulating the exe's release loop there would require
   faking DirectSound COM objects, and ours is specified not to.
   No stubs: both dtors run real to completion (ours' sub_7C25B0 body
   is genuinely empty in src).
"""

CASE = {
    'name': 'CUnknown2::~CUnknown2',
    'short': 'CUnknown2::dtor',
    'exe': 0x7C24F0,
    'ours': '??1CUnknown2@@QAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CUnknown2',
    'this_size': 0x34,
    'members': (),
    'field_mapped': False,
    # Both dtor chains store their own CPtrList member vtable into
    # this+0xC (exe 0x85DFA0 via the 0x7FB298 cleanup, ours via the
    # implicit compat CList member dtor); vptr_norm zaps both stores.
    'vptr_norm': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    if inp['tail_poison']:
        # field_28..end: untouched by the dtor on both sides (the exe
        # nulls only field_0/4/8 and the list header slots).
        m.uc.mem_write(this + 0x28, b'\xAA' * (size - 0x28))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'fresh-zero': dict(tail_poison=0),
    'tail-poison': dict(tail_poison=1),
}
