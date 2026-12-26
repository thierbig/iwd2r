"""0x4f5bf0 CMessage112::CMessage112(cResSound, x, y, caller, target) -- ctor.

Evidence docs/evidence/4F5BF0.md + exe disasm: thiscall ret 0x1c (SEH
frame); slots 1-2 = CResRef byval (member ctor 0x78a960 at +0xC then
op= 0x78ac30 from the stack temp), slot 4 = x -> [this+0x16]
(0x4f5c55), slot 5 = y -> [this+0x1a] (0x4f5c5c), slot 6 = caller ->
[this+8], slot 7 = target -> [this+4]; slot 3 (esp0+0xC) is popped but
never read by the ctor body (pad3 proves non-participation).  Ours
(src/CMessage.h:1106, map ??0CMessage112@@QAE@VCResRef@@HHHH@Z)
declares the same param order with no trailing pad: 6 stack slots.
Same order, so per-side arg lists place identical values where each
ABI expects them; the pad slot exists only on the exe side.  No
ours-side callers of CMessage112 (dead declaration), so the extra exe
slot has no ours-side caller to fix.  m_nChannel +0x14 is written by
neither ctor and stays zero.  vptr_norm covers vtable + empty-CString
stores.  Sets: plain, zero, extreme.
"""

CASE = {
    'name': 'CMessage112::CMessage112',
    'short': 'CMessage112 ctor: base + CResRef member + x/y fields',
    'exe': 0x4f5bf0,
    'ours': 'CMessage112::CMessage112',
    'convention': 'thiscall',
    'this_class': 'CMessage112',
    'this_size': 0x1E,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    import struct
    if side == 'orig':
        order = ('res0', 'res1', 'pad3', 'x', 'y', 'caller', 'target')
    else:
        order = ('res0', 'res1', 'x', 'y', 'caller', 'target', 'pad3')
    args = []
    for nm in order:
        b = blk_alloc(4)
        args.append((nm, b, 4, 'val'))
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, args)
    for nm, b, _, _ in args:
        m.uc.mem_write(b, struct.pack('<I', inp[nm] & 0xFFFFFFFF))
    return m


SETS = {
    'set1-plain': dict(res0=0x47414553, res1=0x30303031, pad3=0xA11CE,
                       x=0x11223344, y=0x55667788,
                       caller=0x13579BDF, target=0x2468ACE0),
    'set2-zero': dict(res0=0, res1=0, pad3=0, x=0, y=0, caller=0, target=0),
    'set3-extreme': dict(res0=0xFFFFFFFF, res1=0x80000000, pad3=0xDEAD,
                         x=0x80000000, y=0xFFFFFFFF,
                         caller=0xFFFFFFFF, target=0x80000000),
}
