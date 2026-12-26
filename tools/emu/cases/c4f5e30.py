"""0x4f5e30 CMessageSetDialogResRef::CMessageSetDialogResRef(cResRef, caller, target) -- ctor.

Evidence docs/evidence/4F5E30.md + exe disasm: thiscall ret 0x10 (SEH
frame); slots 1-2 = CResRef byval, slot 3 = caller -> [this+8]
(0x4f5e5e), slot 4 = target -> [this+4] (0x4f5e61); member CResRef
default ctor 0x78a960 on this+0xC (0x4f5e71) then op= 0x78ac30
(0x4f5e88) via a stack temp -- real callee code, same pattern as
c4f5bf0, so no stubs: self.calls only records stub calls, and both
sides' real CResRef code produces the same member bytes.  Base vptr
0x847b40 then derived 0x84c430 -- vptr_norm.  Ours
(src/CMessage.cpp:22903, map ??0CMessageSetDialogResRef@@QAE@VCResRef@@JJ@Z)
declares the same 4 stack slots in the same order.  m_cResRefDialog at
+0xC (8 bytes) is the only member past the CMessage base.  Sets:
plain, zero, extreme.
"""

CASE = {
    'name': 'CMessageSetDialogResRef::CMessageSetDialogResRef',
    'short': 'SetDialogResRef ctor: base + CResRef member copy',
    'exe': 0x4f5e30,
    'ours': 'CMessageSetDialogResRef::CMessageSetDialogResRef',
    'convention': 'thiscall',
    'this_class': 'CMessageSetDialogResRef',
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
    order = ('res0', 'res1', 'caller', 'target')
    args = []
    for nm in order:
        b = blk_alloc(4)
        args.append((nm, b, 4, 'val'))
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, args)
    for nm, b, _, _ in args:
        m.uc.mem_write(b, struct.pack('<I', inp[nm] & 0xFFFFFFFF))
    return m


SETS = {
    'set1-plain': dict(res0=0x47414553, res1=0x30303031,
                       caller=0x13579BDF, target=0x2468ACE0),
    'set2-zero': dict(res0=0, res1=0, caller=0, target=0),
    'set3-extreme': dict(res0=0xFFFFFFFF, res1=0x80000000,
                         caller=0xFFFFFFFF, target=0x80000000),
}
