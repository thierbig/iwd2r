"""Differential emu case: CAIAction::CAIAction(const CAIAction &) @ 0x409090.

Body (docs/evidence/409090.md): thiscall copy ctor, 0xD6-byte object.
exe: esi = this (dst), edi = [esp+0x1c] = src.  Construction phase is
fully INLINED on the exe: per CAIObjectType member (this+2, +0x3E,
+0x7A) it seeds only the CString name with the empty-CString singleton
value ([0x8C1758]) -- no calls.  Body: word +0 <- src+0; then Set
(0x40B6E0, REAL on both sides -- this case IS the differential test of
the two Set implementations) on each of the three CAIObjectTypes with
ecx = &dst member, arg = &src member; then dwords +0xB6/+0xBA/+0xBE;
m_string1/m_string2 via the ??0ABV CString copy ctor (exe 0x7FC98F,
ecx = &dst member, arg = &src member); dwords +0xCA/+0xCE/+0xD2.

ours: construction phase CALLS the 10-arg CAIObjectType convenience
ctor (ILT 0x41cb98 -> ??0CAIObjectType@@QAE@EEEEEEEEHEH@Z 0x4725f0,
all-default args = the member default ctor) x3 and the CString default
ctor (ILT 0x4163f1 -> ??0CString@@QAE@XZ 0x8fbc40) x2 -- both are
inline_ok no-op stubs so the byte pads the exe's inline construction
leaves at sentinel (+9, +0x17 of each member) stay sentinel here too.
Body: ILT 0x415055 -> Set ('?Set@CAIObjectType@@QAEXABV1@@Z' 0x474db0,
REAL) x3, then plain member assigns through ??4CString
(ILT 0x40adbc -> 0x8fbc80) x2 for the strings.

Set's name copy is the exe Set class-switch tail (classmask==0 ->
jump table 0x40b854 -> 11 arms, each `push eax; mov [ecx+0x18],mask;
call 0x7FCD07; ret 4`): opass.  ours' Set ends with the equivalent
`m_sName = type.m_sName`.  So opass fires 3x on the exe (Set tails)
and 5x here (3 Set tails + 2 member strings) -- inline_ok hides the
count; the assign_ecx write ([ecx] = [arg0] deref) still happens, so
the final-layout compare sees dst name/data pointers == src's on both
sides.  Same masking as the c5838a0 strings lane (kept 0/0).

Fixture constraints (verified exe paths only): every src CAIObjectType
keeps m_nClassMask = 0 (the classmask!=0 arm 0x40b84b was never
disassembled) and m_nClass in 1..11 (the jump-table range); LocationType
covers 1 (POINT: +0x20/+0x24/+0x28), 2 (RECT: +0x2C..0x3B) and 0
(nothing written -- sentinel survives).  SubRace 0xFF exercises the
0xFF->0 fixup both Sets share (0x40b6f9 src 0x40b701).  The dst block
is pre-filled with the 0xA5 sentinel; every byte Set/the ctor body
does NOT write must still match on both sides.

Fixture: CStringData blob idiom (25+len allocs, header 1/len/0x40 at
ptr-12, 0x100 NUL pad); the five src CString data pointers are planted
blobs (three CAIObjectType names + m_string1/m_string2).  Nothing in
either body derefs a CString (no dtor runs), the pointers just
propagate into the dst.  Two sets: set1 mixed (POINT/RECT/default,
0xFF SubRace fixup, distinct bytes everywhere), set2 plain (all
LocationType 0, SubRace 0x0D, different ids/specifics/strings/dest).
"""

import struct

CASE = {
    'name': 'CAIAction::CAIAction',
    'short': 'CAIAction copy ctor',
    'exe': 0x409090,
    'ours': ('map', '??0CAIAction@@QAE@ABV0@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD6,
    'members': ('m_actionID', 'm_actorID', 'm_acteeID', 'm_acteeID2',
                'm_specificID', 'm_specificID2', 'm_specificID3',
                'm_string1', 'm_string2', 'm_dest', 'm_internalFlags'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'opass_orig': 0x7FCD07,
        'opass_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'ccb_orig': 0x7FC98F,
        'set_orig': 0x40B6E0,
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'otdc_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'dc_ours': ('map', '??0CString@@QAE@XZ'),
    },
}


SETS = {
    'set1-mixed': dict(
        action=0x1018,
        types=[
            dict(ea=1, gen=2, race=3, sub=0xFF, cls=1, inst=7,
                 sc=(1, 2, 3, 4, 5), spec=11, gnd=12, aln=13, avc=14,
                 loc=1, pt=(100, 200), rad=30),
            dict(ea=4, gen=5, race=6, sub=0x0D, cls=2, inst=8,
                 sc=(9, 8, 7, 6, 5), spec=21, gnd=22, aln=23, avc=24,
                 loc=2, rect=(1, 2, 3, 4)),
            dict(ea=7, gen=8, race=9, sub=0x11, cls=1, inst=9,
                 sc=(0, 0, 0, 0, 0), spec=31, gnd=32, aln=33, avc=34,
                 loc=0),
        ],
        names=(b'Enemy', b'Actee', b'Actee2'),
        specs=(11, 22, 33),
        str1=b'ab', str2=b'WalkTo',
        dest=(300, -400), flags=5),
    'set2-plain': dict(
        action=0x2001,
        types=[
            dict(ea=10, gen=11, race=12, sub=0x0D, cls=3, inst=1,
                 sc=(5, 4, 3, 2, 1), spec=41, gnd=42, aln=43, avc=44,
                 loc=0),
            dict(ea=13, gen=14, race=15, sub=0x0D, cls=4, inst=2,
                 sc=(6, 7, 8, 9, 10), spec=51, gnd=52, aln=53, avc=54,
                 loc=0),
            dict(ea=16, gen=17, race=18, sub=0x0D, cls=5, inst=3,
                 sc=(11, 12, 13, 14, 15), spec=61, gnd=62, aln=63,
                 avc=64, loc=0),
        ],
        names=(b'X', b'Y', b'Z'),
        specs=(44, 55, 66),
        str1=b'cd', str2=b'Attack',
        dest=(-1, 2), flags=0x81),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xD6)
    src = blk_alloc(0xD6)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xD6,
                [('src', src, 4, 'ref')])

    def plant(ptr, data):
        m.uc.mem_write(ptr - 12,
                       struct.pack('<iii', 1, len(data), 0x40)
                       + data + b'\0')
        m.uc.mem_write(ptr + len(data) + 1, bytes(0x100))

    # five src CString data pointers: three CAIObjectType names + the
    # two member strings.
    ptrs = []
    for nm in inp['names']:
        p = blk_alloc(25 + len(nm))
        plant(p, nm)
        ptrs.append(p)
    p1 = blk_alloc(25 + len(inp['str1']))
    plant(p1, inp['str1'])
    p2 = blk_alloc(25 + len(inp['str2']))
    plant(p2, inp['str2'])

    srcb = bytearray(0xD6)
    struct.pack_into('<H', srcb, 0x00, inp['action'])
    for i, t in enumerate(inp['types']):
        base = 2 + i * 0x3C
        struct.pack_into('<I', srcb, base + 0x00, ptrs[i])
        for j, k in enumerate(('ea', 'gen', 'race', 'sub', 'cls')):
            srcb[base + 4 + j] = t[k]
        struct.pack_into('<i', srcb, base + 0x0A, t['inst'])
        srcb[base + 0x0E:base + 0x13] = bytes(t['sc'])
        for j, k in enumerate(('spec', 'gnd', 'aln', 'avc')):
            srcb[base + 0x13 + j] = t[k]
        struct.pack_into('<i', srcb, base + 0x18, 0)  # verified exe path only
        struct.pack_into('<i', srcb, base + 0x1C, t['loc'])
        if t['loc'] == 1:
            struct.pack_into('<ii', srcb, base + 0x20,
                             t['pt'][0], t['pt'][1])
            struct.pack_into('<i', srcb, base + 0x28, t['rad'])
        elif t['loc'] == 2:
            struct.pack_into('<iiii', srcb, base + 0x2C, t['rect'][0],
                             t['rect'][1], t['rect'][2], t['rect'][3])
    struct.pack_into('<iii', srcb, 0xB6, inp['specs'][0],
                     inp['specs'][1], inp['specs'][2])
    struct.pack_into('<I', srcb, 0xC2, p1)
    struct.pack_into('<I', srcb, 0xC6, p2)
    struct.pack_into('<ii', srcb, 0xCA, inp['dest'][0], inp['dest'][1])
    struct.pack_into('<I', srcb, 0xD2, inp['flags'])
    m.uc.mem_write(src, bytes(srcb))
    m.uc.mem_write(this, b'\xA5' * 0xD6)

    # --- inline_ok compiler / construction traffic ---
    # ours-only construction-phase default ctors: no-op so the byte pads
    # the exe's inline construction leaves at sentinel stay sentinel.
    if 'otdc_' + side in addrs:
        m.add_stub({'name': 'otdc', 'kind': 'code',
                    'addr': addrs['otdc_' + side], 'conv': 'thiscall',
                    'nargs': 10, 'pop': 40,
                    'arg_masks': [0] * 11, 'inline_ok': True,
                    'default': {'ret': 0}})
    if 'dc_' + side in addrs:
        m.add_stub({'name': 'dc', 'kind': 'code',
                    'addr': addrs['dc_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': 0}})
    # CString assign: [ecx] = [arg0].  exe fires 3 (Set class-switch
    # name tails), ours 5 (3 Set tails + 2 member strings) -- inline_ok
    # hides the count, the write still lands in the compared layout.
    m.add_stub({'name': 'opass', 'kind': 'code',
                'addr': addrs['opass_' + side], 'conv': 'thiscall',
                'action': 'assign_ecx', 'deref': True, 'inline_ok': True,
                'nargs': 1, 'pop': 4})
    # exe-only ??0ABV copy ctor for m_string1/m_string2 (ecx = &dst
    # member, arg = &src member); ours assigns via opass instead.
    if 'ccb_' + side in addrs:
        m.add_stub({'name': 'ccb', 'kind': 'code',
                    'addr': addrs['ccb_' + side], 'conv': 'thiscall',
                    'action': 'assign_ecx', 'deref': True,
                    'inline_ok': True, 'nargs': 1, 'pop': 4})
    # Set itself runs REAL on both sides (addrs['set_*'] is resolved in
    # extra but deliberately NOT stubbed): this case is the differential
    # test of the two Set implementations.
    return m
