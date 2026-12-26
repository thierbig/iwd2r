"""0x5036E0 CMessagePlaySoundRef::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    CString v1; CAIObjectType v2;                      (FIXME-unused locals;
                                                        ours keeps both, exe
                                                        builds localObject via
                                                        the 11-arg ctor 0x40AE80)
    UTIL_ASSERT(pData != NULL);                        (never fires here)
    playerId = *(PLAYER_ID*)(pData + 3);
    objectId = *(LONG*)(pData + 7);
    if (game->remoteObjectArray.Find(playerId, objectId, &localId) == 1)
        m_targetId = localId;                          (this +4)
    else
        m_targetId = CGameObjectArray::INVALID_INDEX;  (image global
                                                        0x851878 == -1; NO
                                                        early FALSE -- decode
                                                        continues, TRUE)
    len = pData[0xB];                                  (BYTE)
    m_cResSound = CString(pData + 0xC, len);           (this +0xC via
                                                        CResRef::operator=
                                                        0x78ACC0; exe 0x5037A5
                                                        first copies len bytes
                                                        into a 9-byte stack
                                                        scratch and ctors from
                                                        there -- ours passes
                                                        the wire pointer
                                                        straight in)
    m_nChannel = pData[len + 0xC];                     (exe 0x503804-0x503808
                                                        RAW byte store, this
                                                        +0x14 -- ours folds
                                                        `== TRUE`)
    m_bPositioned = pData[len + 0xD];                  (exe 0x50380B-0x503817
                                                        RAW byte store, this
                                                        +0x15 -- ours folds
                                                        `== TRUE`)
    UTIL_ASSERT(0xE + len == dwSize);                  (never fires: dwSize
                                                        is set to 0xE + len;
                                                        this closing assert is
                                                        what proves the cnt
                                                        walk / length byte
                                                        on both sides)
    three CString dtors (temps);                       (count may differ per
                                                        side -- inline_ok)
    return TRUE;                                       (mov eax,1 always)

The Find miss is not fatal (INVALID_INDEX, body still decoded) -- same
shape as c503cb0 minus the m_x/m_y tail.  this_size 0x18 covers both
layouts (BYTE tail fields end at +0x15); every member store bridges via
field_map; the only cross-call pointer, CResRef::operator='s ECX, is
this+0xC on both sides (m_cResSound sits before any drift), so no
arg_masks are needed here.

The Assign/ctor family is stubbed so the wire layout is pinned by the
compared CALL args: the CResRef::operator= call (receiver this+0xC,
source = the CString temp -- a stack address on both sides, since a real
ctor returns `this` and top-level ret 'ecx' (machine.py:438) hands back
the ECX the stub entry held).  The CString ctor itself is inline_ok:
exe's source arg is its stack scratch, ours' is the raw wire pointer --
two different pointer tokens for the same bytes (same accepted gap as
c5034e0's CopyToString lane); the length byte and cnt walk stay provable
through the closing dwSize assert.  m_cResSound keeps its poisoned bytes
and the m_targetId / m_nChannel / m_bPositioned stores land in the state
comparison.  Find's out-param is a plain stack local on both sides.
set2 stores channel 0x51 / positioned 0x55: the exe's raw stores
(0x503808 / 0x503817) keep them verbatim -- an ours-side fold to 1/1
shows up as a state DIFF there.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`
(src/CMessage.h): TRUE on every path, both sides.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern, see c503cb0 for the rot story).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array

CASE = {
    'name': 'CMessagePlaySoundRef::UnmarshalMessage',
    'short': 'MsgPlaySoundRef::Unmarshal',
    'exe': 0x5036E0,
    'ours': 'CMessagePlaySoundRef::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessagePlaySoundRef',
    'this_size': 0x18,
    'members': ('m_targetId', 'm_cResSound', 'm_nChannel', 'm_bPositioned'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'objctor11_orig': 0x40AE80,
              # ours' default CAIObjectType ctor/dtor are inlined (not in the
              # build map) -- they run for real on the stack local, trivially.
              'ctorptrlen_orig': 0x7FA7F5,
              'ctorptrlen_ours': ('map', '??0CString@@QAE@PBDH@Z'),
              'resrefassign_orig': 0x78ACC0,
              'resrefassign_ours': ('map',
                                    '??4CResRef@@QAE?AV0@ABVCString@@@Z'),
              'cstringassign_orig': 0x7FCD07,
              'cstringassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
              # ours' CAIObjectType default ctor is INLINED into the function
              # and initialises its CString member via the char* overload --
              # its shim internals (IsShared/Release/EmptyData) need a live
              # CRT heap, so stub the overload itself.
              'assignpbd_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
              'ctor0arg_ours': ('map', '??0CString@@QAE@XZ'),
              # defensive: if ours' CString shim internals memcpy, this keeps
              # the IAT call from escaping; dropped from sequences anyway.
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
    wire_len = 0xE + rl                    # closing assert: 0xE + len == dwSize
    this = blk_alloc(0x18)
    pdata = blk_alloc(0x40)               # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x18,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    m.uc.mem_write(this + off['m_cResSound'], b'\x99' * 8)  # assign is stubbed
    m.set_this(off['m_nChannel'], struct.pack('<B', 0xAA))
    m.set_this(off['m_bPositioned'], struct.pack('<B', 0xBB))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<B', rl))
    m.uc.mem_write(pdata + 0xC, inp['resref'])
    m.uc.mem_write(pdata + 0xC + rl, struct.pack('<B', inp['channel']))
    m.uc.mem_write(pdata + 0xD + rl, struct.pack('<B', inp['positioned']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    # a real CString ctor returns `this` (the temp's address); ours' compiled
    # CResRef::operator= call site may push that retval as the SOURCE arg
    # while the exe pushes fixed stack buffers -- top-level ret 'ecx'
    # (machine.py:438) hands back the this-pointer ECX already holds, exactly
    # what the real ctor does.  inline_ok: exe sources its 9-byte stack
    # scratch (0x5037A5 movsd+movsb), ours the raw wire pointer -- two
    # pointer tokens for the same bytes; the length byte stays provable via
    # the closing dwSize assert.
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorptrlen_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx', 'inline_ok': True})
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
    if side == 'orig':
        # the dead localObject local, built by the 11-arg ctor (0x503730
        # call 0x40AE80); ours builds v2 with the 0-arg default ctor instead
        # -- both dropped from the sequences.
        m.add_stub({'name': 'CAIObjectType::CAIObjectType(11)', 'kind': 'code',
                    'addr': addrs['objctor11_orig'], 'conv': 'thiscall',
                    'nargs': 11, 'pop': 44, 'default': {'ret': 0},
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'CString::operator=(char const*)', 'kind': 'code',
                    'addr': addrs['assignpbd_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})   # inlined CAIObjectType ctor's member
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor0arg_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'copy', 'inline_ok': True})
    return m


SETS = {
    # Find hit: m_targetId = localId; 7-byte resref, 0/1 tail bytes
    'set1-hit': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                     findRet=1, resref=b'SNDSHLD', channel=1, positioned=1),
    # RAW-store probe: exe keeps 0x51/0x55 verbatim (0x503808/0x503817);
    # an ours-side `== TRUE` fold collapses them to 1/1 -> state DIFF
    'set2-raw-fold': dict(playerId=0x99, objectId=0x7F001, localId=0x2222,
                          findRet=1, resref=b'ODD', channel=0x51,
                          positioned=0x55),
    # empty resref: length byte 0, tail starts right at +0xC
    'set3-empty-resref': dict(playerId=0, objectId=-1, localId=-1,
                              findRet=1, resref=b'', channel=255,
                              positioned=127),
    # Find miss: m_targetId = INVALID_INDEX (-1 from the image global), body
    # still decoded, TRUE
    'set4-miss-invalid': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                              localId=0x777, findRet=0, resref=b'SNDSHLD',
                              channel=1, positioned=1),
    # boundary length 8 (dword loop full, no tail) with full-width ids, miss
    'set5-fullwidth-boundary': dict(playerId=-5, objectId=0, localId=0,
                                    findRet=0, resref=b'12345678',
                                    channel=0xFF, positioned=0x80),
    # positioned=0 value coverage (fold and raw agree on 0)
    'set6-pos-zero': dict(playerId=0x12, objectId=0x4321, localId=0x4444,
                          findRet=1, resref=b'SND1', channel=1, positioned=0),
}
