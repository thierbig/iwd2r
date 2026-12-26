"""0x586CF0 Icewind586B70::sub_586CF0 -- is this creature already summoned?

    bool Icewind586B70::sub_586CF0(CGameSprite* sprite1, CGameSprite* sprite2)
    if (!IcewindMisc::IsPC(sprite1)) return true;   [stubbed, per-set ret]
    if (GetCount() + 1 > 6) return false;           [exe: inlined count loop]
    scan six entries: field_0 != 0 && field_4 != 0 && sprite2->GetId() == field_0

Exe (listings 0x586CF0..0x586D58): the gate calls IcewindMisc::IsPC
(0x586CF9) and answers TRUE on the not-a-PC arm (je 0x586D54 -> `mov al,1 /
ret 8`, 0x586D55); the PC arm loads the table pointer from this+4
(0x586D05), counts 0xa-stride entries with field_0 != 0 && field_4 != 0
(0x586D11..0x586D22), then `inc edi / cmp edi,6 / jle` (0x586D24..0x586D28)
-- literally GetCount() + 1 > 6 -> FALSE (`xor al,al / ret 8`, 0x586D2B);
the scan (0x586D31..0x586D52) hoists sprite2's id as `mov esi,[ecx+0x5c]`
(0x586D35, the exe's inline CGameObject::GetId) and returns FALSE on
`cmp esi,edx / je` (0x586D47, edx = the entry's field_0) after the two
nonzero guards, else TRUE.  Ours states the same with the NOTE: Uninline
marker (src/Icewind586B70.cpp:54): the exe inlined the count loop, ours
calls its own GetCount over the std::vector<Entry> header at this+0/4 --
real code over the planted fixture, no stub, and intra-image calls are not
stub-recorded.

Stub contracts:
  * IcewindMisc::IsPC (exe 0x5851F0, ours named): cdecl, one pointer arg,
    per-set ret.  The real body vcalls the sprite's vtable slot 4; the
    answer is an input here, not the point.
  * CGameObject::GetId (ours only): the exe hoists one `mov esi,[ecx+0x5c]`
    read (listing 0x586D35); ours calls the accessor through the
    incremental-link thunk once per eligible entry (up to six calls per run),
    so the stub takes a per-set `default` ret, not a rets sequence.
    Mechanical on both sides; inline_ok keeps ours' calls out of the call
    lanes (call lists are one IsPC on both sides).

Layout reconciliation: the same singleton shape as c586d60 -- the exe's table
pointer lives at this+4 into 6 x 10-byte packed entries, ours keeps
std::vector<Entry> mEntries at this+0 with 12-byte Entry.  The function is
read-only: the run writes nothing, so both sides plant their OWN table at
this+0x10 at their own stride and the verdict rides on the return byte
(planted bytes are pre-snapshot and final_state replays run writes only).

EAX: both sides compute the same al; upper-EAX garbage is masked by
'returns': 'u8'.

Undriven arms, by design: none.  The gate drives both ways (set1), the
capacity gate drives FALSE at count 6 (set2), the scan drives match mid and
last (set4/set5), no match (set3/set6), the field_4 == 0 "half" entry proves
it is skipped even when its field_0 equals the id (set7 -- the short
circuit), and a zero id never matches a zero field_0 (set8).

Precedents: c586d60 (the family fixture this case clones; per-set stub rets
c405f60, inline_ok stubs c572960).

Expected verdict: EQUAL on all eight sets ('returns': 'u8'; no writes, no
vptr, no string, no image-global lanes).
"""

CASE = {
    'name': 'Icewind586B70::sub_586CF0',
    'short': 'Icewind586B70::sub_586CF0',
    'exe': 0x586CF0, 'ours': 'Icewind586B70::sub_586CF0',
    'convention': 'thiscall', 'this_class': None, 'this_size': 0x60,
    'members': (), 'field_mapped': False,
    'extra': {'ispc_orig': 0x5851F0,
              'ispc_ours': ('map', '?IsPC@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
              'getid_ours': ('map', '?GetId@CGameObject@@QAEHXZ')},
    'returns': 'u8',
}

STORAGE = 0x10          # ours' mEntries data; the exe's table base
ID2 = 0x4444            # sprite2's creature id, planted at sprite2+0x5c


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    s1 = blk_alloc(0x60)
    s2 = blk_alloc(0x60)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sprite1', s1, 0x60, 'ref'), ('sprite2', s2, 0x60, 'ref')])
    id2 = inp.get('id2', ID2)
    m.set_arg('sprite2', 0x5c, struct.pack('<I', id2))
    if side == 'orig':
        m.set_this(4, struct.pack('<I', this + STORAGE))      # the table pointer field
    else:
        m.set_this(0, struct.pack('<I', this + STORAGE))      # mEntries._Myfirst
        m.set_this(4, struct.pack('<I', this + STORAGE + 12 * 6))
        m.set_this(8, struct.pack('<I', this + STORAGE + 12 * 6))
    stride = 10 if side == 'orig' else 12
    match = inp.get('match')
    for j in range(6):
        if j < inp['full']:
            obj = id2 if j == match else (0x1111 + j)
            ent = (obj, 0x2222 + j, 1)
        elif j < inp['full'] + inp.get('half', 0):
            obj = id2 if j == inp.get('half_match') else (0x3333 + j)
            ent = (obj, 0, 1)                                 # field_4 == 0: skipped
        else:
            ent = (0, 0, 0)
        m.set_this(STORAGE + stride * j,
                   struct.pack('<ii', ent[0], ent[1]) + bytes([ent[2]]))
    m.add_stub({'name': 'IcewindMisc::IsPC', 'kind': 'code',
                'addr': addrs['ispc_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': inp['ispc']}})
    if side == 'ours':
        m.add_stub({'name': 'CGameObject::GetId', 'kind': 'code',
                    'addr': addrs['getid_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': id2}})
    return m


SETS = {
    'set1-not-a-pc-full': dict(full=6, ispc=0),
    'set2-full-capacity': dict(full=6, ispc=1),
    'set3-empty-no-match': dict(full=0, ispc=1),
    'set4-match-mid': dict(full=5, match=2, ispc=1),
    'set5-match-last': dict(full=5, match=4, ispc=1),
    'set6-count5-no-match': dict(full=5, ispc=1),
    'set7-half-entry-skips-scan': dict(full=5, half=1, half_match=True, ispc=1),
    'set8-zero-id-no-match': dict(full=0, id2=0, ispc=1),
}
