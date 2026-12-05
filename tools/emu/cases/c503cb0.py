"""0x503CB0 CMessage112::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    CAIObjectType localObject(0,...,0xffffffff,0,0);   (11 immediates; dead
                                                        local, port omits it
                                                        -- parity waiver)
    UTIL_ASSERT(pData != NULL);                        (never fires here)
    playerId = *(int*)(pData + 3);  objectId = *(int*)(pData + 7);
    if (game->remoteObjectArray.Find(playerId, objectId, &localId) == 1)
        m_targetId = localId;                          (this +4)
    else
        m_targetId = -1;                               (INVALID_INDEX; NO
                                                        early FALSE -- decode
                                                        continues, TRUE)
    len = pData[0xB];                                  (BYTE)
    copy(min(len, 8) bytes wire -> 9-byte scratch);    (vanilla: inline
                                                        movsd+movsb loops;
                                                        port: memcpy, P4-10
                                                        domain 0..8)
    CString_ConstructWithLength(scratch, len);         (port's CString(ptr, len))
    m_cResSound.operator=(temp);                       (this +0xC, CResRef::
                                                        operator= 0x78ACC0)
    m_nChannel = pData[len + 0xC];                     (BYTE,  this +0x14)
    m_x = *(int*)(pData + len + 0xD);                  (this +0x16)
    m_y = *(int*)(pData + len + 0x11);                 (this +0x1A)
    UTIL_ASSERT(len + 0x15 == dwSize);                 (never fires: dwSize
                                                        is set to len + 0x15)
    three CString dtors (temps);                       (count may differ per
                                                        side -- inline_ok)
    return TRUE;                                       (mov eax,1 always)

The Find miss is not fatal (INVALID_INDEX, body still decoded) -- same
shape as c508ba0, plus the channel/x/y tail.

Per-side layout diverges past m_nChannel and is field_mapped: the exe
packs LONG m_x at +0x16 and m_y at +0x1A ("the two LONGs unaligned, as
the binary has them", sizeof 0x1E); ours' MSVC codegen aligns them --
dis-verified stores [ebx+0x18]/[ebx+0x1c] -- sizeof 0x20.  (The port's
src comments still claim the packed offsets; the PDB has the real ones.)
this_size 0x20 covers the larger ours; every member store bridges via
field_map.  The only cross-call pointer, CResRef::operator='s ECX, is
this+0xC on both sides (m_cResSound sits before the drift), so no
arg_masks are needed here.

The Assign/ctor family is stubbed so the wire layout is pinned by the
compared CALL args: the CString ctor (scratch STACK*, len immediate) pair
and the CResRef::operator= call; m_cResSound keeps its poisoned bytes and
the m_targetId / m_nChannel / m_x / m_y stores land in the state
comparison.  Find's out-param is a plain stack local on both sides.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`
(src/CMessage.h): TRUE on every path, both sides.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern).  The hand pins this case
# carried before (m_pObjectGame 0x17EC, m_cRemoteObjectArray 0x36D4) were
# correct for the 2026-12-03 build but rotted when main landed the CChitin
# pack(2) (532e51c32) and MFC-order CList (ae989a6df) fixes: ours moved to
# m_pObjectGame 0x1C54 -- now IDENTICAL to the exe's -- and rarray 0x370C,
# and the stale seeds zeroed ours' game pointer (measured: ours' Find arg
# came out the bare immediate 0x370c, base global 0).  layout.our_offsets
# with the max-index-wins PDB pick (c552f532a) returns exactly the linked
# codegen's immediates (`mov eax,[ecx+0x1c54]` / `lea 0x370c(%eax)`) and
# self-heals future layout work instead of re-rotting.
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array

CASE = {
    'name': 'CMessage112::UnmarshalMessage',
    'short': 'Msg112::Unmarshal',
    'exe': 0x503CB0,
    'ours': 'CMessage112::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage112',
    # exe sizeof 0x1E (packed m_x/m_y); ours 0x20 (MSVC aligns the LONGs)
    'this_size': 0x20,
    'members': ('m_targetId', 'm_cResSound', 'm_nChannel', 'm_x', 'm_y'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'objctor_orig': 0x40AE80,
              'objctor_ours': ('map',
                               '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
              'ctorptrlen_orig': 0x7FA7F5,
              'ctorptrlen_ours': ('map', '??0CString@@QAE@PBDH@Z'),
              'resrefassign_orig': 0x78ACC0,
              'resrefassign_ours': ('map',
                                    '??4CResRef@@QAE?AV0@ABVCString@@@Z'),
              'cstringassign_orig': 0x7FCD07,
              'cstringassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
              'ctor0arg_ours': ('map', '??0CString@@QAE@XZ'),
              'objdtor_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
              # the wire->scratch copy vanilla inlines (movsd+movsb loops)
              'memcpyiat_ours': ('import', 'memcpy'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_rarray = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
    else:
        chitin_game, game_rarray = CHITIN_GAME_ORIG, GAME_RARRAY_ORIG
    BLK_PTR[0] = BLK_LO
    rl = len(inp['resref'])
    wire_len = 0x15 + rl                   # closing assert: len + 0x15 == dwSize
    this = blk_alloc(0x20)
    pdata = blk_alloc(0x40)               # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x20,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    m.uc.mem_write(this + off['m_cResSound'], b'\x99' * 8)  # assign is stubbed
    m.set_this(off['m_nChannel'], struct.pack('<B', 0xAA))
    m.uc.mem_write(this + off['m_x'], struct.pack('<I', 0x11111111))
    m.uc.mem_write(this + off['m_y'], struct.pack('<I', 0x22222222))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<B', rl))
    m.uc.mem_write(pdata + 0xC, inp['resref'])
    m.uc.mem_write(pdata + 0xC + rl, struct.pack('<B', inp['channel']))
    m.uc.mem_write(pdata + 0xD + rl, struct.pack('<i', inp['x']))
    m.uc.mem_write(pdata + 0x11 + rl, struct.pack('<i', inp['y']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    # exe-only (the port omits the dead local, the row's parity waiver) --
    # inline_ok drops it from both sequences; its 11 constant stores are
    # dead-stack writes normalization drops anyway.
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['objctor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'default': {'ret': 0},
                'inline_ok': True})
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    # a real CString ctor returns `this` (the temp's address); ours' compiled
    # CResRef::operator= call site pushes that retval as the SOURCE arg while
    # the exe pushes fixed stack buffers -- top-level ret 'ecx'
    # (machine.py:438) hands back the this-pointer ECX already holds, exactly
    # what the real ctor does.  (ret 0 recorded a literal 0 in that arg.)
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorptrlen_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CResRef::operator=', 'kind': 'code',
                'addr': addrs['resrefassign_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    # codegen-shape asymmetries, none behavior:
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})       # vanilla 3 dtors, ours may differ
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['cstringassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                'inline_ok': True})       # vanilla never calls it here
    if side == 'ours':
        # the port omits the dead CAIObjectType local (parity waiver); these
        # are defensive -- dropped if ours emits the matching call.
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor0arg_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'CAIObjectType::~CAIObjectType', 'kind': 'code',
                    'addr': addrs['objdtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        # the wire->scratch copy vanilla inlines (movsd+movsb loops)
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': addrs['memcpyiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'copy', 'inline_ok': True})
    return m


SETS = {
    # Find hit: m_targetId = localId; plain 6-byte resref, positive coords
    'set1-hit': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                     findRet=1, resref=b'AR3000', channel=3, x=100, y=200),
    # Find miss: m_targetId = -1 (INVALID_INDEX), body still decoded, TRUE
    'set2-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000, localId=0x777,
                      findRet=0, resref=b'AR3000', channel=0, x=-1, y=-2),
    # empty resref: length byte 0, channel/x/y tail starts right at +0xC
    'set3-empty-resref': dict(playerId=0, objectId=-1, localId=-1,
                              findRet=1, resref=b'', channel=255,
                              x=0x7FFFFFFF, y=-0x80000000),
    # odd length exercises the movsb tail (vanilla); negative localId/coords
    'set4-odd-length': dict(playerId=0x99, objectId=0x7F001, localId=-2,
                            findRet=1, resref=b'ODD', channel=7, x=-50, y=-60),
    # boundary length 8 (dword loop full, no tail) with full-width ids, miss
    'set5-boundary-fullwidth': dict(playerId=-5, objectId=0, localId=0,
                                    findRet=0, resref=b'12345678',
                                    channel=0xFF, x=0x7FFFFFFF, y=-1),
}
