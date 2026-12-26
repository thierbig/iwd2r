"""0x788220 BOOL CDimm::Resume().

exe 0x788220..0x78824c ret (this=ecx, no stack args), 15 instrs, no calls:
eax = this->field_E6; if <= 0 -> xor eax,eax (FALSE). Else dec, store back;
if still > 0 -> FALSE. On hitting 0: field_E6 = 0, field_4 = 0 (dword),
field_8 = 0 as a WORD (mov word ptr [ecx+8],dx — field_8 is a 2-byte field)
and mov eax,1 (TRUE).

Ours src/CDimm.cpp 0x788220, map ?Resume@CDimm@@QAEHXZ 0x4ba620: same
shape — word store at +8 comes from `short field_8` (src/CDimm.h:93),
field_4 int (h:92), field_E6 int (h:107). Store ORDER differs (ours
writes E6, word[8], then [4]; exe E6, [4], word[8]) but the compared
final state is identical and there are no calls.

Zero stubs. this+0x4/+0x8/+0xE6 are offset-preserved fields (field_XXX
names carry their offsets in ours' source, so exe == ours by
construction); this_class left empty, c4a4fc0 precedent. Block is
0x100 bytes to cover 0xE6+4. Sets drive the decremented counter across
its branches and prove field_4/field_8 are only cleared on the TRUE
path.
"""

CASE = {
    'name': 'CDimm::Resume',
    'short': 'decrement field_E6; on 0 clear field_4 + word field_8, TRUE',
    'exe': 0x788220,
    'ours': ('map', '?Resume@CDimm@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': '',
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100, [])
    m.uc.mem_write(this + 4, struct.pack('<i', inp['f4']))
    m.uc.mem_write(this + 8, struct.pack('<h', inp['f8']))
    m.uc.mem_write(this + 0xE6, struct.pack('<i', inp['e6']))
    return m


SETS = {
    'set1-decrement-busy': dict(e6=2, f4=0x1234ABCD, f8=0x7FFF),
    'set2-last-count-true': dict(e6=1, f4=0x1234ABCD, f8=0x7FFF),
    'set3-already-zero': dict(e6=0, f4=0x1234ABCD, f8=0x7FFF),
    'set4-negative': dict(e6=-1, f4=0x1234ABCD, f8=0x7FFF),
    'set5-huge-counter': dict(e6=0x7FFFFFFF, f4=0, f8=0),
}
