"""0x4f5eb0 CMessageSetDialogWait::CMessageSetDialogWait(...) -- ctor.

Evidence docs/evidence/4F5EB0.md: thiscall ret 0x14; pure field
placement -- base CMessage stores caller at +8 (caller) and target at +4
(target), then wait +0xC = p1 + waitTarget +0x10 = p2 (vptr_norm).  Clone of c4f5bc0 (field-placement
shape).  Sub-dword params are seeded full-width identically on both
sides so the byte/word read compares equal.  Sets: plain, zero,
extreme.
"""

CASE = {
    'name': 'CMessageSetDialogWait::CMessageSetDialogWait',
    'short': 'CMessageSetDialogWait ctor: vptr + base + wait, waitTarget',
    'exe': 0x4f5eb0,
    'ours': 'CMessageSetDialogWait::CMessageSetDialogWait',
    'convention': 'thiscall',
    'this_class': 'CMessageSetDialogWait',
    'this_size': 0x14,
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
    args = []
    for nm in (('wait', 'waitTarget', 'caller', 'target')):
        b = blk_alloc(4)
        args.append((nm, b, 4, 'val'))
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, args)
    for nm, b, _, _ in args:
        m.uc.mem_write(b, struct.pack('<I', inp[nm] & 0xFFFFFFFF))
    return m


SETS = {
    'set1-plain': dict(wait=0x1E, waitTarget=0x2468, caller=0x11223344, target=0x55667788),
    'set2-zero': dict(wait=0x0, waitTarget=0x0, caller=0x0, target=0x0),
    'set3-extreme': dict(wait=0x80000000, waitTarget=0xFFFFFFFF, caller=0xFFFFFFFF, target=0x80000000),
}
