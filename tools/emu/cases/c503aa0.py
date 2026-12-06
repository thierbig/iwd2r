"""0x503AA0 CMessage112::MarshalMessage(BYTE** pData, DWORD* dwSize).

    CResRef res; CString name;                 (both run NATIVE: exe ctor
        0x40E5E8-equivalent + operator= 0x6EE770-equivalent inline the copy;
        ours calls outlined native thunk bodies -- unstubbed natives record
        nothing and their writes are stack writes, dropped)
    CAIObjectType unused;                      (exe constructs via 11-arg ctor
        0x40AE80 -- never read, destructed at the tail (its CString member
        accounts for one of the exe's TWO ~CString calls); ours never
        constructs the local -- CAIObjectType layout lane, issue #218;
        stubbed inline_ok so the exe-only token drops)
    UTIL_ASSERT(pData != NULL && dwSize != NULL);   (both sides check BEFORE
        the GetShare loop; on null -> UtilAssert 0x780C00-equivalent,
        __declspec(noreturn) -> termination)
    do { rc = GetShare(m_targetId, THREAD_ASYNCH, &pObject, INFINITE); }
    while (rc == SHARED(4) || rc == DENIED(5));
        (chitin global -> CInfGame -> +0x372C array; exe inlines the chain,
        ours outlines GetObjectGame/GetObjectArray as 2-instruction natives
        landing on the same absolute address via game_shift)
    if (rc == SUCCESS(0)) {
        player = pObject->m_remotePlayerID;    (pobj+0x62 exe / +0x6C ours)
        remoteId = pObject->m_remoteObjectID;  (pobj+0x66 / +0x70)
        ReleaseShare(m_targetId, THREAD_ASYNCH, INFINITE);
    } else {
        player = 0; remoteId = -1;             (*dwSize NOT zeroed -- unlike
            CMessageSpriteEquipment::MarshalMessage 0x50B680, the body
            continues and marshals the full wire with the miss pair)
    }
    res = m_cResSound; res.CopyToString(&name);   (stub writes name's
        m_pchData = rd; len lives at rd-8)
    length = (BYTE) name.GetLength();          (full GetLength, truncated to
        BYTE for the wire; *dwSize uses the FULL len -- len>255 would diverge
        but CResRef carries <= 8 chars, data-unreachable; sets keep len<=8)
    *dwSize = name.GetLength() + 0x12;
    UTIL_ASSERT(STATICBUFFERSIZE >= *dwSize);  (ours 0x4000, src/CMessage.cpp;
        set9 drives len=0x7FFFFFFF -> *dwSize=0x80000011 above ANY sane exe
        threshold -> both terminate BEFORE GetBuffer/wire)
    wire[0:4]  = player;
    wire[4:8]  = remoteId;
    wire[8]    = length;
    memcpy(wire+9, name.GetBuffer(name.GetLength()), length);
        (vanilla inlines rep movsd+movsb; ours imports memcpy through the
        IAT -- inline_ok)
    wire[9+length]   = m_nChannel;             (this+0x14 both)
    wire[0xA+length] = m_x;                    (this+0x16 exe / +0x18 ours)
    wire[0xE+length] = m_y;                    (this+0x1A exe / +0x1E ours)
    UTIL_ASSERT(wireCursor == *dwSize);        (cnt == len+0x12, never fires
        for len<=255)
    ~name();                                   (exe: TWO dtor calls -- the
        second is the unused CAIObjectType's CString; ours: ONE;
        stubbed inline_ok both sides)

Evidence 503AA0.md.  0x12 header = remote id pair + len byte; tail = name +
channel + x + y.  Miss arm marshals the (0, -1) pair and still returns the
full size -- the row-1 `*dwSize = 0` early-return does NOT exist here.

EQUAL(state,layout) on purpose: the exe's inline rep movsb tail writes the
name's trailing len%4 bytes as single-byte stores; ours' memcpy stub writes
dword-granularity (zero fill immediately overwritten by the channel/x/y
tail stores) -- final memory identical, write sequence differs; sets with
len%4==0 (8, 0) come out plain EQUAL(layout).

this is allocated 0x40: the exe object ends at 0x1E (m_y+4), ours at 0x20
(m_x/m_y aligned to 0x18/0x1C); each side only READS its own fields, so the
shared 0x40 base covers both.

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
THIS_SIZE = 0x40                                 # see docstring

CASE = {
    'name': 'CMessage112::MarshalMessage',
    'short': 'CMessage112::Marshal',
    'exe': 0x503AA0,
    'ours': 'CMessage112::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage112',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_sourceId', 'm_cResSound', 'm_nChannel',
                'm_x', 'm_y'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'copytostring_orig': 0x78A9F0,
              'copytostring_ours': ('map',
                                    '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
              'getbuffer_orig': 0x7FCFFE,
              'getbuffer_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
              'caictor_orig': 0x40AE80,
              'caictor_ours': ('map',
                               '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
              'ctor_ours': ('map', '??0CString@@QAE@XZ'),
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
    this = blk_alloc(THIS_SIZE)
    ppdata = blk_alloc(0x100)                # wire buffer, header + name
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    pobj = blk_alloc(0x78)
    game_side = game + game_shift
    null_p = inp.get('nullP', False)
    null_d = inp.get('nullD', False)
    if null_p:
        pdata_arg = blk_alloc(4)             # zeroed -> 'val' pushes NULL
    else:
        pdata_arg = ppdata
    if null_d:
        dwsize_arg = blk_alloc(4)            # zeroed -> 'val' pushes NULL
    else:
        dwsize_arg = dwsize
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('ppData', pdata_arg, 0x100 if not null_p else 4,
                  'val' if null_p else 'ref'),
                 ('dwSize', dwsize_arg, 4,
                  'val' if null_d else 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.set_this(off['m_cResSound'], b'\x99' * 8)
    m.set_this(off['m_nChannel'], struct.pack('<B', inp['channel']))
    m.set_this(off['m_x'], struct.pack('<i', inp['x']))
    m.set_this(off['m_y'], struct.pack('<i', inp['y']))
    if not null_p:
        m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
        m.uc.mem_write(ppdata + 8, b'\0' * 0xF0)   # deterministic wire bytes
    if not null_d:
        m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + POBJ_PLAYER[side], struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pobj + POBJ_OBJECT[side], struct.pack('<i', inp['objectId']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    resref = inp['resref']
    rblk = blk_alloc(8 + len(resref))
    rd = rblk + 8                            # fake-CString data pointer
    # lenOverride only shapes the seeded LENGTH dword (the body reads the
    # len at rd-8 long before touching the bytes; the oversize set asserts
    # out before any byte is read, so no huge allocation is needed).
    m.uc.mem_write(rblk, struct.pack('<I', inp.get('lenOverride',
                                                   len(resref))))
    m.uc.mem_write(rd, resref)

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit if inp['hit'] else {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    if inp['retry']:
        gs['rets'] = list(inp['retry'])   # DENIED(5)/SHARED(4) once, then hit
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    m.add_stub({'name': 'CResRef::CopyToString', 'kind': 'code',
                'addr': addrs['copytostring_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'writes': [(0, [rd])], 'ret': 0},
                'inline_ok': True})   # exe `this` is the stack temp res,
                                      # ours' likewise -- the resref bytes
                                      # and length the body observes are
                                      # driven by the rd fixture
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': addrs['getbuffer_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': rd},
                'inline_ok': True})   # arg = full GetLength (NOT the BYTE)
    # exe-only: the 11-arg ctor for the never-read CAIObjectType local; ours
    # never constructs it (layout lane, issue #218) -- token drops.
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['caictor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'ret': 'ecx',
                'inline_ok': True})
    # exe: TWO dtor calls (the second belongs to the unused CAIObjectType's
    # CString); ours: ONE -- inline_ok keeps only the observable tail equal.
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})   # line/file/expr RVAs drift
    if side == 'ours':
        # vanilla inlines the local CString's default construction; our
        # rebuild calls the ctor on the stack slot.
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        # vanilla inlines the copy (rep movsd + movsb); ours imports memcpy
        # through the vcruntime140 IAT (call -> jmp dword ptr [slot]).
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': addrs['memcpyiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'copy', 'inline_ok': True})
    return m


SETS = {
    # hit: full wire -- pair from pobj, name of len 8, channel/x/y tail
    'set1-hit-full': dict(
        targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
        resref=b'AX1X2X3X', channel=0x7F, x=0x11223344, y=-0x2B1,
        hit=True, retry=[]),
    # miss: player=0, remoteId=-1, NO ReleaseShare, and *dwSize = len+0x12
    # (NOT zeroed -- the marshal still runs; pins the row-1 divergence)
    'set2-miss': dict(
        targetId=0x1234, playerId=0xBEEF, objectId=-700,
        resref=b'GONG01', channel=0x12, x=0x55555555, y=0x2A,
        hit=False, retry=[]),
    # DENIED once then SUCCESS (do-while loops on rc==5)
    'set3-retry-denied': dict(
        targetId=-2, playerId=0x7FFFFFFF, objectId=-0x80000000,
        resref=b'AX1X2X3X', channel=0xFF, x=-1, y=1,
        hit=True, retry=[5]),
    # SHARED once then SUCCESS (the second do-while arm, rc==4)
    'set4-retry-shared': dict(
        targetId=0x55, playerId=-5, objectId=0x7F001,
        resref=b'BOW01', channel=0x01, x=0x7F7F7F7F, y=0x0F0F,
        hit=True, retry=[4]),
    # empty resref: len byte 0, *dwSize = 0x12, zero-byte memcpy
    'set5-empty-resref': dict(
        targetId=0x99, playerId=0x1111, objectId=-3,
        resref=b'', channel=0x63, x=0x1010, y=-0x1010,
        hit=True, retry=[]),
    # extremes: -1 / INT_MAX ids, saturated channel, INT_MIN y, short name
    'set6-edge-values': dict(
        targetId=0x77, playerId=-1, objectId=0x7FFFFFFF,
        resref=b'AB', channel=0xFF, x=0x7FFFFFFF, y=-0x80000000,
        hit=True, retry=[]),
    # pData == NULL -> assert #1 (line 15706) fires BEFORE the GetShare
    # loop on both sides -> noreturn termination
    'set7-pdata-null': dict(
        targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
        resref=b'AX1X2X3X', channel=0x7F, x=0x11223344, y=-0x2B1,
        hit=True, retry=[], nullP=True),
    # dwSize == NULL -> same assert #1 arm
    'set8-dwsize-null': dict(
        targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
        resref=b'AX1X2X3X', channel=0x7F, x=0x11223344, y=-0x2B1,
        hit=True, retry=[], nullD=True),
    # GetLength 0x7FFFFFFF -> *dwSize = 0x80000011 > any STATICBUFFERSIZE ->
    # assert #2 (line 15714) BEFORE GetBuffer/wire (no 0xFF-byte reads)
    'set9-oversize-len': dict(
        targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
        resref=b'AB', channel=0x7F, x=0x11223344, y=-0x2B1,
        hit=True, retry=[], lenOverride=0x7FFFFFFF),
}
