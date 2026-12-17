"""0x5117F0 CMessage83::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    CAIObjectType localObject(0,0,0,0,0,0,0,0,-1,0,0);   (11 immediates;
                                                        VANILLA ONLY -- ours'
                                                        Find out is a plain
                                                        LONG, no object at all,
                                                        and vanilla never dtors
                                                        its local: one-sided,
                                                        inline_ok)
    UTIL_ASSERT(pData != NULL);                        (never fires here)
    cnt   = CNetwork::SPEC_MSG_HEADER_LENGTH;          (.data value 3, own
                                                        copy per side)
    playerId = *(int*)(pData + cnt + 0);               (wire +3)
    objectId = *(int*)(pData + cnt + 4);               (wire +7)
    if (game->remoteObjectArray.Find(playerId, objectId, &local) == 1)
        m_targetId = local;                            (this +4)
    else
        m_targetId = -1;                               (image default dword,
                                                        vanilla 0x851878 /
                                                        ours 0xbf386c -- both
                                                        verified -1; NO early
                                                        FALSE, continues)
    len     = pData[cnt + 8];                          (wire +0xB)
    copy(len bytes wire -> 9-byte zeroed stack scratch); (vanilla: inline
    localStr.ConstructWithLength(scratch, len);          rep movsd+movsb;
                                                         ours: NO copy --
                                                         constructs straight
                                                         from the wire buffer,
                                                         so the ctor's src
                                                         arg is a blk pointer,
                                                         not a stack pointer;
                                                         same bytes, same len,
                                                         codegen shape only --
                                                         src arg masked, len
                                                         stays live)
    m_resRef.operator=(localStr);                      (this +0xC, sret form
                                                        CResRef::operator=(
                                                        const CString&))
    localStr.~CString(); ...;                          (vanilla THREE dtors,
                                                        ours one -- inline_ok)
    return TRUE;                                       (mov eax,1 always)

The c511f40 shape minus the second string, the coords block and the
resRef2: the subtype-83 message carries one ref.  dwSize is never read
and the original has NO trailing size guard (src/CMessage.cpp NOTE) --
there is no halt set here, every path returns TRUE.  The Assign/ctor
family is stubbed so the wire layout is pinned by the compared CALL args
(ConstructWithLength's (scratch STACK*, len immediate) pair, the sret-form
CResRef::operator= with hidden return buffer + source) plus the single
this+4 store in the state comparison.

Count asymmetries, all inline_ok: the CAIObjectType ctor is one-sided
(vanilla constructs an 11-immediate local it never uses and never
destructs; ours declares a plain LONG) and the 3-vs-1 CString dtor
sweep.  The shared CString(char*, int) ctor masks only its src arg
(None entries keep this and the length immediate at full width).

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`
(src/CMessage.h): TRUE on every path, both sides.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (see c511f40's header note on the pack(2) /
# MFC-order fixes that moved ours' offsets -- layout.our_offsets self-heals).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessage83::UnmarshalMessage',
    'short': 'Message83::Unmarshal',
    'exe': 0x5117F0,
    'ours': 'CMessage83::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage83',
    'this_size': 0x15,                      # base 0xC + CResRef(9)
    'members': ('m_targetId', 'm_resRef'),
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
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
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
    wire_len = 0xC + len(inp['resref'])    # never read (no trailing guard)
    this = blk_alloc(0x15)
    pdata = blk_alloc(0x30)               # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x15,
                [('pData', pdata, 0x30, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))   # never read
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    m.uc.mem_write(this + off['m_resRef'], b'\x99' * 9)   # assign is stubbed
    rl = len(inp['resref'])
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<B', rl))
    m.uc.mem_write(pdata + 0xC, inp['resref'])
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    # one-sided (vanilla-only) unused CAIObjectType local, never destructed
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['objctor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'default': {'ret': 0},
                'inline_ok': True})
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    # src arg (stack scratch vs ours' wire pointer) masked; this and the
    # length immediate stay full-width (arg_masks None entries)
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorptrlen_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0},
                'arg_masks': [None, 0, None]})
    m.add_stub({'name': 'CResRef::operator=', 'kind': 'code',
                'addr': addrs['resrefassign_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    # count asymmetries vs vanilla -- codegen shape, not behavior:
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})       # vanilla 3 dtors, ours 1
    return m


SETS = {
    # Find hit: m_targetId = localId; odd string length -> movsb tail
    'set1-hit-odd': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                         findRet=1, resref=b'MSG83XY'),
    # Find miss: m_targetId = -1 (image default), still TRUE; full-width ids
    'set2-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                      localId=0x777, findRet=0, resref=b'RESREF83'),
    # empty string: length byte zero, no copy bytes, ctor still called len=0
    'set3-empty-string': dict(playerId=0, objectId=-1, localId=-1,
                              findRet=1, resref=b''),
    # odd length + negative localId stored on the hit path
    'set4-odd-negative-local': dict(playerId=0x99, objectId=0x7F001,
                                    localId=-2, findRet=1, resref=b'ODD'),
    # dword-aligned length (8) with a miss verdict
    'set5-aligned-miss': dict(playerId=-5, objectId=0, localId=0,
                              findRet=0, resref=b'12345678'),
}
