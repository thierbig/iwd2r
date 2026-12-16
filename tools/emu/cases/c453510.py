"""0x453510 CMessage95::GetCommType() -> SHORT.

Three-instruction image getter (exe 0x453510..0x453514):
    mov ax, word ptr [0x84820A] ; ret
The image word is 2 (CMessage::BROADCAST); each side reads its own
image, so no fixture -- the comparison surface is the u16 return alone.
this is never touched; this_size is CMessage95's exe extent (0x14, see
c4f6b80), no members declared.
"""

CASE = {
    'name': 'CMessage95::GetCommType',
    'short': 'CMessage95-GetCommType',
    'exe': 0x453510,
    'ours': 'CMessage95::GetCommType',
    'convention': 'thiscall',
    'this_class': 'CMessage95',
    'this_size': 0x14,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x14, [])


SETS = {
    # single arm -- constant read, no inputs
    'set1-constant': dict(),
}
