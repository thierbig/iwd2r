"""0x4F6C80 CMessage97::GetMsgSubType() -> BYTE.

Three-instruction image getter (exe 0x4F6C80..0x4F6C85):
    mov al, byte ptr [0x84CF38] ; ret
The image byte is 97 (0x61, the native CMessage97 wire subtype); each side
reads its own image, so no fixture -- the comparison surface is the u8
return alone.
this is never touched; this_size is CMessage97's exe extent (0x18: pack(2)
body 0x0C + m_nScript + m_resScript).
"""

CASE = {
    'name': 'CMessage97::GetMsgSubType',
    'short': 'CMessage97-GetMsgSubType',
    'exe': 0x4F6C80,
    'ours': 'CMessage97::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessage97',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x18)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x18, [])


SETS = {
    # single arm -- constant read, no inputs
    'set1-constant': dict(),
}
