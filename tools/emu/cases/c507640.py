"""0x507640 CMessageSetLastObject::MarshalMessage(BYTE** pData, DWORD* dwSize).

    UTIL_ASSERT(pData != NULL && dwSize != NULL);      (0x4879, never fires)
    do { rc = GetShare(m_targetId, THREAD_ASYNCH, &pTarget, INFINITE); }
    while (rc == SHARED || rc == DENIED);
    if (rc != SUCCESS) { *dwSize = 0; return; }        (0x5076ed: mov [esi],0;
                                                        jmp 0x507988 -- early
                                                        out, NO ReleaseShare)
    playerId  = pTarget->m_remotePlayerID;             (+0x62 vanilla / +0x6C ours)
    objectId  = pTarget->m_remoteObjectID;             (+0x66 / +0x70)
    ReleaseShare(m_targetId, THREAD_ASYNCH, INFINITE); (0x50772c)
    *dwSize = 8;                                       (0x50773b)
    *dwSize += GetName().GetLength() + 2;              (GN#1 0x507741, [eax-8]
                                                        length idiom, dtor,
                                                        0x50775d-62)
    *dwSize += 0x1C;                                   (0x50775f: add ecx,0x1c)
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);          (0x4898, never fires)
    (*pData)[0] = playerId;  [4] = objectId;           (0x50778a-0x50779a)
    [8:0xA] = (WORD) GetName().GetLength();            (GN#2 0x5077a0)
    memcpy((*pData)+0xA, GetName().GetBuffer(len), len);(GN#3 0x5077c0 + GetBuffer
                                                        0x5077d4 + inline
                                                        rep movsd/movsb; ours:
                                                        GetBuffer + imported
                                                        memcpy IAT thunk)
    [len+0xA .. len+0x12) = 8 selector bytes:          (this+0x10..0x14 and
        enemyAlly, general, race, subRace, class,       this+0x1f/0x20/0x21)
        specific, gender, alignment
    [len+0x12..len+0x14] = (WORD) m_type;              (this+0x48)
    [len+0x14] = m_nAvClass;                           (this+0x22)
    [len+0x15..len+0x19] = (DWORD) m_nClassMask;       (this+0x24)
    do { rc = GetShare(m_lAttacker.m_nInstance, ..., &pInst, INFINITE); }
    while (SHARED || DENIED);                          (0x50789e)
    if (rc == SUCCESS) { pair = pInst->m_remote*ID; ReleaseShare(...); }
    else { pair = (0, image default -1); }             (0x851878, no RS#2)
    [len+0x19..len+0x21] = the pair;                   (0x507910-0x50791a)
    [len+0x21..len+0x26) = 5 SpecialCase bytes         (this+0x1a, `add ebp,0x1a`
                                                        0x507922; stores at
                                                        +len+0x21..+len+0x25)
    UTIL_ASSERT(cnt == *dwSize);                       (0x4902: cnt = len+0x26)

*dwSize = 8 + (len + 2) + 0x1C = len + 0x26 (0x2A for a four-byte name).
Evidence 507640.md's "size 0x28 for a four-byte name" sentence is off by
two against the instruction arithmetic above (0x50773b/0x50774d/0x50775f);
507050's "size 40 for a four-byte name" is the one that fits its own
len+0x24 tail.  The oracle compares exe vs ours on identical inputs, so
the sentence cannot matter here; the port (src/CMessage.cpp, whose final
tail assert pins __LINE__ 18690) carries the same 8 + len+2 + (8+2+1+4+8+5)
arithmetic.

The wire does NOT round-trip: peer UnmarshalMessage 0x5079B0 reads the
fixed tail as NINE one-byte selectors (avClass ninth) then the class mask
then the WORD m_type (0x507a9c-0x507acd) -- a different order than Marshal
writes (8 selectors, m_type WORD, avClass, classMask).  The exe's
SetLastObject wire corrupts m_nAvClass/m_nClassMask/m_type in transit;
the port reproduces both halves faithfully and
tests/test_network.cpp pins the asymmetry ("asymmetric wire").  Fixing it
would be a behavioural change needing its own decision -- do NOT "fix"
the port toward either half here.

Every MFC/engine consumer is stubbed.  CAIObjectType::GetName returns a
CString BY VALUE (VC6 sret): the stub writes the fake CString data
pointer (block with the length dword at ptr-8, chars at ptr) into the
sret slot and, with the new machine.py 'ret':'arg0', returns the slot
itself -- exactly what the real 0x40CAC0 does, since both callers
immediately deref EAX (`mov eax,[eax]; mov eax,[eax-8]`).  GetName is
called 3x in the exe but 2x in ours (our port caches
`CString sName = m_lAttacker.GetName()`), and the CString dtors differ
4 vs 3 for the same reason: all inline_ok (machine.py filters inline_ok
calls out of the compare).  GetBuffer STAYS recorded -- it is 1 call on
both sides and its log carries the name length.  The two GetShare call
sites share one stub address; 'rets'+'rets_writes' script them per call
(first site -> pTarget/pobj1, second -> pInst/pobj2, so the two wire
pairs are value-distinguishable).

Both sides inline the getter chain: the exe computes
[chitin+0x1C54]+0x372C in-line (0x507886..), and ours' rebuild inlines
[chitin+0x1C54]+0x36DC (offsets resolve live from the build's PDB in
build(); identical chitin step to the exe since main's CChitin pack(2)
fix) -- the seeding stores game+0x50 (game_shift = 0x372C-0x36DC) at
chitin+0x1C54 so both sides hand GetShare the same absolute
game+0x372C, and GetShare's recorded `this` is a real compared value
('blk+0x372c').

The object is 0x4C bytes in the exe but 0x50 in ours (CAIObjectType is
60 bytes there, 64 here -- the known layout delta), so build() allocates
0x50 on BOTH sides to keep the blk_alloc bases aligned; the exe never
touches [0x4C,0x50).  Nested CAIObjectType members are seeded at
manually derived per-side absolute offsets (ctx['off'] is top-level
only): selectors this+0x10..0x14 identical, instance 0x16/0x18,
SpecialCase 0x1A/0x1C, specific/gender/alignment 0x1F/0x20/0x21 vs
0x21/0x22/0x23, avClass 0x22/0x24, classMask 0x24/0x28 (PDB dump +
Ghidra struct).

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`
(src/CMessage.h): EAX is not part of the contract.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern).  The hand pins this case
# carried before (m_pObjectGame 0x17EC, m_cObjectArray 0x3690) were right
# for the 2026-12-03 build but rotted when main landed the CChitin pack(2)
# (532e51c32) and MFC-order CList (ae989a6df) fixes: ours' real offsets
# moved (m_pObjectGame to 0x1C54 -- now IDENTICAL to the exe's --
# m_cObjectArray to 0x36DC) and the stale seeds zeroed ours' game pointer.
# layout.our_offsets with the max-index-wins PDB pick (c552f532a) returns
# exactly the linked codegen's immediates and self-heals future layout
# work.
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER = {'orig': 0x62, 'ours': 0x6C}
POBJ_OBJECT = {'orig': 0x66, 'ours': 0x70}
# CAIObjectType intra offsets, relative to m_lAttacker (this+0xC BOTH sides
# -- the instance pair seeds at 0xA/0xC land on both, proving la equal).
# Derived from the this-offsets in the docstring (exe listing + PDB dump):
# intra = this-offset - 0xC.  ours is exe+2 (our CAIObjectType carries an
# extra WORD ahead of the instance pair), except classmask ours=0x1C
# (this+0x28): MSVC 4-aligns the DWORD after avClass at this+0x24.  The
# classmask pair is empirically pinned: with the special seeds misplaced,
# orig read la+0x18..0x1C and ours la+0x1C..0x20 (set5 wrote 0xE2E10000 vs
# 0xE4E3E2E1).  The five selectors at intra 0x4..0x8 are identical both sides.
INTRA = {
    'instance':  {'orig': 0xA,  'ours': 0xC},
    'special':   {'orig': 0xE,  'ours': 0x10},
    'specific':  {'orig': 0x13, 'ours': 0x15},
    'gender':    {'orig': 0x14, 'ours': 0x16},
    'alignment': {'orig': 0x15, 'ours': 0x17},
    'avclass':   {'orig': 0x16, 'ours': 0x18},
    'classmask': {'orig': 0x18, 'ours': 0x1C},
}
SELECTORS = [0x11, 0x22, 0x33, 0x44, 0x55]       # enemyAlly..class
SPECIAL = [0xE1, 0xE2, 0xE3, 0xE4, 0xE5]
CLASSMASK = 0x0A0B0C0D

CASE = {
    'name': 'CMessageSetLastObject::MarshalMessage',
    'short': 'CMessageSetLastObject::Marshal',
    'exe': 0x507640,
    'ours': 'CMessageSetLastObject::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetLastObject',
    'this_size': 0x50,                      # exe object is 0x4C, ours 0x50
                                            # (CAIObjectType 60B vs 64B) --
                                            # allocated 0x50 on BOTH sides,
                                            # see docstring
    'members': ('m_targetId', 'm_sourceId', 'm_lAttacker', 'm_type'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'getname_orig': 0x40CAC0,
              'getname_ours': ('map', '?GetName@CAIObjectType@@QBE?AVCString@@XZ'),
              'getbuffer_orig': 0x7FCFFE,
              'getbuffer_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
              'ctor_ours': ('map', '??0CString@@QAE@XZ'),
              'opassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
              # our rebuild imports memcpy; vanilla inlines rep movsd+movsb.
              'memcpyiat_ours': ('import', 'memcpy'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0]
        game_shift = GAME_ARRAY_ORIG - game_array
    else:
        chitin_game, game_array = CHITIN_GAME_ORIG, GAME_ARRAY_ORIG
        game_shift = 0
    BLK_PTR[0] = BLK_LO
    buf_need = 0x20 + 0x26 + len(inp['name'])
    this = blk_alloc(0x50)                   # exe 0x4C / ours 0x50: alloc the
    ppdata = blk_alloc(max(0x40, buf_need))  # max BOTH sides so the bases
    dwsize = blk_alloc(4)                    # align; Machine gets 0x50 (the
    chitin = blk_alloc(0x1C58)               # exe never touches [0x4C,0x50))
    game = blk_alloc(0x3900)                 # one base, carved per side
    pobj1 = blk_alloc(0x78)                  # pTarget: m_remote*ID both layouts
    pobj2 = blk_alloc(0x78)                  # pInst (the instance pair)
    rblk = blk_alloc(8 + len(inp['name']))   # fake CString data: len at -8
    rdata = rblk + 8
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x50,
                [('ppData', ppdata, max(0x40, buf_need), 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    la = this + off['m_lAttacker']
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    for i, v in enumerate(SELECTORS):        # intra 0x4..0x8: identical both
        m.uc.mem_write(la + 4 + i, struct.pack('<B', v))
    m.uc.mem_write(la + INTRA['instance'][side],
                   struct.pack('<i', inp['instance']))
    for i, v in enumerate(SPECIAL):
        m.uc.mem_write(la + INTRA['special'][side] + i, struct.pack('<B', v))
    m.uc.mem_write(la + INTRA['specific'][side], b'\x66')
    m.uc.mem_write(la + INTRA['gender'][side], b'\x77')
    m.uc.mem_write(la + INTRA['alignment'][side], b'\x88')
    m.uc.mem_write(la + INTRA['avclass'][side], b'\x99')
    m.uc.mem_write(la + INTRA['classmask'][side],
                   struct.pack('<I', CLASSMASK))
    m.set_this(off['m_type'], struct.pack('<H', inp['m_type']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(rblk, struct.pack('<I', len(inp['name'])))
    m.uc.mem_write(rdata, inp['name'])
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    for pobj, pid, oid in ((pobj1, 0xAAAA, 0x3333), (pobj2, 0xBBBB, 0x4444)):
        m.uc.mem_write(pobj + POBJ_PLAYER[side], struct.pack('<i', pid))
        m.uc.mem_write(pobj + POBJ_OBJECT[side], struct.pack('<i', oid))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': {},
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    first = [(2, [pobj1])] if inp['hit1'] else []
    second = [(2, [pobj2])] if inp['hit2'] else []
    if inp['retry1']:
        # DENIED once at the first site (no out-param write), then both
        # scripted SUCCESS calls.
        gs['rets'] = [5, 0, 0]
        gs['rets_writes'] = [[], first, second]
    else:
        gs['rets'] = [0 if inp['hit1'] else 2, 0 if inp['hit2'] else 2]
        gs['rets_writes'] = [first, second]
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    m.add_stub({'name': 'CAIObjectType::GetName', 'kind': 'code',
                'addr': addrs['getname_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                # 'ret' is a TOP-LEVEL spec key (the arg0 override reads
                # spec['ret'], not default['ret'] -- default's 'ret' must
                # stay an int retval).
                'ret': 'arg0',
                'default': {'writes': [(0, [rdata])]}})
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': addrs['getbuffer_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'rets': [rdata]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})        # exe 4 dtors, ours 3
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    if side == 'ours':
        # one-sided call shapes the exe inlines: the local CString's
        # default construction (our rebuild may call the imported ctor on
        # a reused stack slot) and the copy-assign from the GetName temp
        # if MSVC did not elide it; plus the imported memcpy -- vanilla
        # inlines the copy (rep movsd + movsb), ours calls it through the
        # vcruntime140 IAT (call -> jmp dword ptr [slot]).
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                    'addr': addrs['opassign_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': addrs['memcpyiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'copy', 'inline_ok': True})
    return m


SETS = {
    # both GetShare sites hit: two value-distinct pairs on the wire
    'set1-hit-hit': dict(targetId=0x1234, instance=0x5678, m_type=0x1234,
                         hit1=True, hit2=True, retry1=False, name=b'AR3000'),
    # first site misses: *dwSize = 0, immediate return, no ReleaseShare
    'set2-miss-target': dict(targetId=0x1234, instance=0x5678, m_type=0x4321,
                             hit1=False, hit2=True, retry1=False,
                             name=b'AR3000'),
    # DENIED once at the first site, then both hit
    'set3-retry-denied': dict(targetId=-2, instance=-3, m_type=0x7F01,
                              hit1=True, hit2=True, retry1=True, name=b'AB'),
    # second site misses: instance pair = (0, image default -1), no RS#2
    'set4-instance-miss': dict(targetId=0x99, instance=0x5678, m_type=0x0F0E,
                               hit1=True, hit2=False, retry1=False,
                               name=b'AR3000'),
    # empty name: *dwSize = 0x26, length word zero, no copy iterations
    'set5-empty-string': dict(targetId=0, instance=0, m_type=0,
                              hit1=True, hit2=True, retry1=False, name=b''),
    # odd length exercises the movsb tail (vanilla) vs memcpy (ours)
    'set6-odd-length': dict(targetId=0x99, instance=0x11, m_type=0xC00D,
                            hit1=True, hit2=True, retry1=False, name=b'ODD'),
}
