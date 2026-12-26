"""0x4F54C0 CMessageEnterDialog::CMessageEnterDialog(DBHH) [thiscall ctor].

Vanilla (evidence docs/evidence/4F54C0.md): base CMessage(H,H) prologue
inlined -- entryNum (stack arg 1) -> DWORD this+0xC, a2 (stack arg 2,
BOOLEAN) -> BYTE this+0x10, caller (stack arg 3) -> this+8, target
(stack arg 4) -> this+4, derived vtable 0x849018 -> this+0.  Ours
(src/CMessage.cpp:14387) `CMessageEnterDialog(entryNum, a2, caller,
target)` stores m_entryNum (DWORD, native 000C) and field_10 (BOOLEAN,
native 0010, ours CMessage.h:963) through the out-of-line base ctor.
vptr_norm makes the vptr store-order difference final-state neutral;
the payload stores compare directly.  set3-garbage pushes dead
high-word garbage on the sub-dword param: both sides must mask at the
declared BYTE width.  Returns 'ptr'.  sizeof 0x14 both sides (highest
store BYTE +0x10).
"""

CASE = {
    'name': 'CMessageEnterDialog::CMessageEnterDialog',
    'short': 'MsgEnterDialog::ctor',
    'exe': 0x4F54C0,
    'ours': 'CMessageEnterDialog::CMessageEnterDialog',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x14,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    lits = {k: blk_alloc(4) for k in ('entryNum', 'a2', 'caller', 'target')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('entryNum', lits['entryNum'], 4, 'val'),
                 ('a2', lits['a2'], 4, 'val'),
                 ('caller', lits['caller'], 4, 'val'),
                 ('target', lits['target'], 4, 'val')])
    for k, v in inp.items():
        if k in lits:
            m.set_arg(k, 0, struct.pack('<I', v & 0xFFFFFFFF))
    return m


SETS = {
    'set1-basic': dict(entryNum=1200, a2=1, caller=7, target=42),
    'set2-zeros': dict(),
    # BOOLEAN with high garbage: only the low BYTE may land at +0x10
    'set3-garbage': dict(entryNum=0xDEAD04B0, a2=0xABCD0103,
                         caller=0xCAFE1111, target=0xD00D2222),
    'set4-sentinel': dict(entryNum=0x11223344, a2=0xFF, caller=0x55667788,
                          target=0x0A0B0C0D),
}
