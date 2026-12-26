"""0x4F5300 CMessageColorChange::CMessageColorChange(BYTE*,H,H) [thiscall ctor].

Vanilla (evidence docs/evidence/4F5300.md): base CMessage(H,H) prologue
inlined -- caller (stack arg 2) -> this+8, target (stack arg 1) -> this+4,
derived vtable 0x84D0C0 -> this+0, then the 7-byte color copy guarded by
`test esi,esi` @ 0x4F530F / `je 0x4F532E` @ 0x4F531D: a NULL colors
pointer skips the loop entirely.  Ours (src/CMessage.cpp:12102) originally
dereferenced colors unconditionally -- the pre-fix run of this case showed
set2-null-colors ERRORing on ours (unmapped read at 0) while the exe side
EQUALed; ours now carries the matching NULL guard (cites 0x4F530F/0x4F531D).
The colors argument is a plain BYTE*: pushed by value from a fixture cell
('val') pointing at a planted 8-byte data block (7 sentinel bytes, same
addresses both sides).  vptr_norm makes the vptr store-order difference
final-state neutral.  Returns 'ptr'.  sizeof 0x14 both sides (highest
store BYTE +0xF; ours CMessage.h).
"""

CASE = {
    'name': 'CMessageColorChange::CMessageColorChange',
    'short': 'MsgColorChange::ctor',
    'exe': 0x4F5300,
    'ours': 'CMessageColorChange::CMessageColorChange',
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
    colors = blk_alloc(8)
    lits = {k: blk_alloc(4) for k in ('colors', 'caller', 'target')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('colors', lits['colors'], 4, 'val'),
                 ('caller', lits['caller'], 4, 'val'),
                 ('target', lits['target'], 4, 'val')])
    ptr = 0 if inp.get('null_colors') else colors
    m.set_arg('colors', 0, struct.pack('<I', ptr & 0xFFFFFFFF))
    for k in ('caller', 'target'):
        m.set_arg(k, 0, struct.pack('<I', inp.get(k, 0) & 0xFFFFFFFF))
    m.uc.mem_write(colors, struct.pack(
        '<7B', *inp.get('rgb', (0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77))))
    return m


SETS = {
    'set1-basic': dict(caller=7, target=42),
    # exe skips the copy loop on NULL; ours must skip it too (guard added
    # for this finding)
    'set2-null-colors': dict(null_colors=True),
    'set3-extremes': dict(caller=0xFFFFFFFF, target=0x80000000,
                          rgb=(0xFF, 0xFE, 0xFD, 0xFC, 0xFB, 0xFA, 0xF9)),
    'set4-sentinel': dict(caller=0x11223344, target=0x55667788,
                          rgb=(0xA0, 0xB1, 0xC2, 0xD3, 0xE4, 0xF5, 0x07)),
}
