"""0x4F5780 CMessageFamiliarAdd::CMessageFamiliarAdd(B,H,H) [thiscall ctor].

Vanilla (evidence docs/evidence/4F5780.md): base CMessage(H,H) prologue
inlined -- bFamiliarAdd (stack arg 1, BOOLEAN) -> BYTE this+0xC,
caller -> this+8, target -> this+4, derived vtable 0x848740 -> this+0.
Ours (src/CMessage.cpp:25301's class, ctor at CMessage.cpp) stores
m_bFamiliarAdd (BOOLEAN, ours CMessage.h:2186 native 000C) after the
out-of-line base ctor.  vptr_norm makes the vptr store-order difference
final-state neutral; the BYTE payload store compares directly.
set3-garbage pushes dead high-word garbage on the sub-dword param: both
sides must mask at the declared BYTE width.  Returns 'ptr'.  sizeof
0x10 both sides (highest store BYTE +0xC).
"""

CASE = {
    'name': 'CMessageFamiliarAdd::CMessageFamiliarAdd',
    'short': 'MsgFamiliarAdd::ctor',
    'exe': 0x4F5780,
    'ours': 'CMessageFamiliarAdd::CMessageFamiliarAdd',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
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
    lits = {k: blk_alloc(4) for k in ('bFamiliarAdd', 'caller', 'target')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bFamiliarAdd', lits['bFamiliarAdd'], 4, 'val'),
                 ('caller', lits['caller'], 4, 'val'),
                 ('target', lits['target'], 4, 'val')])
    for k, v in inp.items():
        if k in lits:
            m.set_arg(k, 0, struct.pack('<I', v & 0xFFFFFFFF))
    return m


SETS = {
    'set1-basic': dict(bFamiliarAdd=1, caller=7, target=42),
    'set2-zeros': dict(),
    # BOOLEAN with high garbage: only the low BYTE may land at +0xC
    'set3-garbage': dict(bFamiliarAdd=0xABCD0102, caller=0xDEAD1111,
                         target=0xBEEF2222),
    'set4-sentinel': dict(bFamiliarAdd=0xFF, caller=0x11223344,
                          target=0x55667788),
}
