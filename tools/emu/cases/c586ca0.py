"""0x586CA0 Icewind586B70::sub_586CA0 -- the summoned-creature capacity gate.

    bool Icewind586B70::sub_586CA0(CGameSprite* sprite)
    if (!IcewindMisc::IsPC(sprite)) return true;   [stubbed, per-set ret]
    return GetCount() + 1 <= 6;                    [exe: inlined count loop]

Exe (listings 0x586CA0..0x586CDF): the gate calls IcewindMisc::IsPC (0x586CA8)
and answers TRUE on the not-a-PC arm (`mov al,1 / ret 4`, 0x586CB4); the PC
arm loads the table pointer from this+4 (0x586CBA), walks six 0xa-stride
entries counting those with field_0 != 0 && field_4 != 0 (0x586CC4..0x586CD5),
then `inc edx / cmp edx,6 / setle al` (0x586CD7..0x586CDB) -- literally
GetCount() + 1 <= 6.  Ours states the same as `GetCount() + 1 <= 6` with the
NOTE: Uninline marker (src/Icewind586B70.cpp:43): the exe inlined the count
loop, ours calls its own GetCount, which walks the std::vector<Entry> header
at this+0/4 in 0xc strides -- real code over the planted fixture, no stub
needed, and intra-image calls are not stub-recorded so the call lanes stay
one IsPC on both sides.

Stub contract:
  * IcewindMisc::IsPC (exe 0x5851F0, ours named): cdecl, one pointer arg,
    per-set ret.  The real body vcalls the sprite's vtable slot 4 and
    compares a class byte; the answer is an input here, not the point.

Layout reconciliation: the same singleton shape as c586d60 -- the exe's table
pointer lives at this+4 into 6 x 10-byte packed entries, ours keeps
std::vector<Entry> mEntries at this+0 with 12-byte Entry.  The function is
read-only: the run writes nothing, so both sides simply plant their OWN table
at this+0x10 at their own stride and the verdict rides on the return byte
(planted bytes are pre-snapshot and final_state replays run writes only).

EAX: both sides compute the same al; upper-EAX garbage is masked by
'returns': 'u8' (setle al leaves the upper bits undefined on the exe side).

Undriven arms, by design: none.  The gate drives both ways with both table
states (set1/set8), the count drives 0/1/5/6 (set2/3/4/6), the field_4 == 0
"half" entry proves it is not counted (set5), and negative ids prove only
nonzeroness counts (set7).

Precedents: c586d60 (the family fixture this case clones).

Expected verdict: EQUAL on all eight sets ('returns': 'u8'; no writes, no
vptr, no string, no image-global lanes; both call lists are one IsPC).
"""

CASE = {
    'name': 'Icewind586B70::sub_586CA0',
    'short': 'Icewind586B70::sub_586CA0',
    'exe': 0x586CA0, 'ours': 'Icewind586B70::sub_586CA0',
    'convention': 'thiscall', 'this_class': None, 'this_size': 0x60,
    'members': (), 'field_mapped': False,
    'extra': {'ispc_orig': 0x5851F0,
              'ispc_ours': ('map', '?IsPC@IcewindMisc@@SAEPAVCGameSprite@@@Z')},
    'returns': 'u8',
}

STORAGE = 0x10          # ours' mEntries data; the exe's table base


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    s1 = blk_alloc(0x60)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sprite1', s1, 0x60, 'ref')])
    if side == 'orig':
        m.set_this(4, struct.pack('<I', this + STORAGE))      # the table pointer field
    else:
        m.set_this(0, struct.pack('<I', this + STORAGE))      # mEntries._Myfirst
        m.set_this(4, struct.pack('<I', this + STORAGE + 12 * 6))
        m.set_this(8, struct.pack('<I', this + STORAGE + 12 * 6))
    stride = 10 if side == 'orig' else 12
    neg = inp.get('neg', False)
    for j in range(6):
        if j < inp['full']:
            obj = (-1 - j) if neg else (0x1111 + j)
            ident = (-0x2223 - j) if neg else (0x2222 + j)
            ent = (obj, ident, 1)
        elif j < inp['full'] + inp.get('half', 0):
            ent = (0x3333 + j, 0, 1)                          # field_4 == 0: not counted
        else:
            ent = (0, 0, 0)
        m.set_this(STORAGE + stride * j,
                   struct.pack('<ii', ent[0], ent[1]) + bytes([ent[2]]))
    m.add_stub({'name': 'IcewindMisc::IsPC', 'kind': 'code',
                'addr': addrs['ispc_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': inp['ispc']}})
    return m


SETS = {
    'set1-not-a-pc-full': dict(full=6, ispc=0),
    'set2-empty': dict(full=0, ispc=1),
    'set3-one': dict(full=1, ispc=1),
    'set4-five': dict(full=5, ispc=1),
    'set5-five-plus-half': dict(full=5, half=1, ispc=1),
    'set6-full': dict(full=6, ispc=1),
    'set7-negative-ids': dict(full=6, neg=True, ispc=1),
    'set8-not-a-pc-empty': dict(full=0, ispc=0),
}
