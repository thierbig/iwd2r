"""0x508320 CMessageSetPath::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                        (never fires here)
    playerId = *(int*)(pData + 3);  objectId = *(int*)(pData + 7);
    if (game->remoteObjectArray.Find(playerId, objectId, &localId) != 1)
        return FALSE;                                  (members stay poisoned)
    m_targetId = localId;                              (this +4)
    len = pData[0xB];                                  (BYTE)
    copy(min(len, 8) bytes wire -> 9-byte scratch);    (vanilla: inline
                                                        dword+byte loops;
                                                        port: memcpy, P4-10
                                                        domain 0..8)
    m_sAreaString = CString(scratch, min(len, 8));     (CString(ptr,len) temp,
                                                        operator= into the
                                                        member, dtor temp)
    m_position  = *(int*)(pData + len + 0xC);          (this +0x20)
    m_nPath     = *(short*)(pData + len + 0x10);       (this +0xC)
    m_currPath  = *(short*)(pData + len + 0x12);       (this +0x14)
    m_currDest  = CPoint(*(int*)(+len+0x14),           (this +0x18, 8 bytes)
                          *(int*)(+len+0x18));
    if (m_nPath < 1)                                   (signed short cmp)
        m_pPath = NULL;                                (this +0x10)
    else
        m_pPath = new LONG[m_nPath];                   (size m_nPath<<2,
                                                        movsx + mul + cmovb
                                                        guard on ours)
        memcpy(m_pPath, pData + len + 0x14, 4*nPath);  (path LONGs verbatim)
    UTIL_ASSERT(cursor == dwSize);                     (never fires: dwSize
                                                        = 0xC + len + 0x10
                                                        + 4*nPath exactly)
    return TRUE;

Unlike c505dc0/c508ba0 the Find miss IS fatal here (FALSE, nothing
decoded), and the decoded object is a path array, not a resref: the new[]
block's CONTENT is compared (exe inline dword stores vs ours' memcpy stub
copy -- both land as recorded heap writes on the bump_new block).

Per-side layout diverges and is field_mapped: VC6 packs LONG* m_pPath at
+0xE (2 bytes after the SHORT m_nPath); MSVC aligns it to +0x10, which
pushes m_currPath +0x12->+0x14, m_currDest +0x14->+0x18, m_position
+0x1C->+0x20, m_sAreaString +0x20->+0x24 (sizeof 0x24 -> 0x28, PDB- and
dis-verified: `lea ecx,[esi+0x24]` feeds CString::operator=).  this_size
0x28 covers the larger ours; every member store is bridged by field_map.

The one place the drift reaches the CALL sequence is CString::operator=:
its callee-this is this+0x20 (exe) vs this+0x24 (ours) -- an interior
this-region pointer normalizes to different raw blk+offset strings, the
same callee-this layout-drift artifact as c536fc0/c4e5000.  arg_masks[0]
folds exactly that one bit (0xFFFFFFFB): 0x20 and 0x24 both mask to 0x20,
while any other wrong-member destination (+0x18/+0x1C/+0x28/...) still
differs and DIFFs.  The source arg stays compared (the ctor's ret, a
STACK* temp on both sides -- ours pushes the ctor retval, ours VA
0x6a70c1 `push eax`).

operator new is COMPARED with action bump_new: the recorded size argument
pins m_nPath<<2 on both sides, and the identical per-side bump sequence
lands both m_pPath blocks at the same heap offset, so the path contents
compare byte for byte.

The exe's `& 0x3fffffff` (evidence 508320.md loop) masks only the LOOP
COUNT, not the copied values; under the m_nPath < 1 guard it is identity
for every reachable count, so high-bit path VALUES decode verbatim --
set5 probes 0x7FFFFFFF and -1.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`
(src/CMessage.h): FALSE only on the Find miss.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern).  The hand pins this case
# carried before (m_pObjectGame 0x17EC, m_cRemoteObjectArray 0x36D4) were
# right for the 2026-12-03 build but rotted when main landed the CChitin
# pack(2) (532e51c32) and MFC-order CList (ae989a6df) fixes: ours' real
# offsets moved (m_pObjectGame to 0x1C54 -- now IDENTICAL to the exe's --
# m_cRemoteObjectArray to 0x370C) and the stale seeds zeroed ours' game
# pointer, so the Find arg came out the bare immediate.  layout.our_offsets
# with the max-index-wins PDB pick (c552f532a) returns exactly the linked
# codegen's immediates and self-heals future layout work.
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageSetPath::UnmarshalMessage',
    'short': 'SetPath::Unmarshal',
    'exe': 0x508320,
    'ours': 'CMessageSetPath::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetPath',
    # VC6 sizeof 0x24; ours 0x28 (m_pPath alignment shifts everything past
    # +0xC) -- the region must cover the larger side.
    'this_size': 0x28,
    'members': ('m_targetId', 'm_nPath', 'm_pPath', 'm_currPath',
                'm_currDest', 'm_position', 'm_sAreaString'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'ctorptrlen_orig': 0x7FA7F5,
              'ctorptrlen_ours': ('map', '??0CString@@QAE@PBDH@Z'),
              'cstringassign_orig': 0x7FCD07,
              'cstringassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
              'new_orig': 0x7FC95B,
              'new_ours': ('map', '??2@YAPAXI@Z'),
              # the wire->scratch name copy and the path copy vanilla
              # inlines (dword/byte loops and a dword loop); ours calls
              # imported memcpy for both.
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
    rl = len(inp['name'])
    n = inp['nPath']
    # closing assert on both sides: cursor walks 3 hdr + 4 id + 1 len + rl
    # name + 4 pos + 2+2 shorts + 8 point + 4n path
    wire_len = 0xC + rl + 0x10 + 4 * n
    this = blk_alloc(0x28)
    pdata = blk_alloc(0x40)               # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x28,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    off = ctx['off'][side]                # per-side member offsets
    # every member poisoned distinctly; the miss arm must leave them all
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    m.set_this(off['m_nPath'], struct.pack('<H', 0xBEEB))
    m.uc.mem_write(this + off['m_pPath'], b'\x77' * 4)    # stale pointer
    m.set_this(off['m_currPath'], struct.pack('<H', 0x5151))
    m.uc.mem_write(this + off['m_currDest'],
                   struct.pack('<II', 0x11111111, 0x22222222))
    m.set_this(off['m_position'], struct.pack('<I', 0x33333333))
    m.uc.mem_write(this + off['m_sAreaString'], b'\x99' * 4)  # assign stubbed
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<B', rl))
    m.uc.mem_write(pdata + 0xC, inp['name'])
    base = 0xC + rl
    m.uc.mem_write(pdata + base, struct.pack('<i', inp['position']))
    m.uc.mem_write(pdata + base + 4, struct.pack('<h', n))
    m.uc.mem_write(pdata + base + 6, struct.pack('<h', inp['currPath']))
    m.uc.mem_write(pdata + base + 8, struct.pack('<i', inp['destX']))
    m.uc.mem_write(pdata + base + 12, struct.pack('<i', inp['destY']))
    for i, p in enumerate(inp['points']):
        m.uc.mem_write(pdata + base + 0x10 + 4 * i, struct.pack('<i', p))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    # a real CString ctor returns `this` (the temp's address); ours' compiled
    # operator= call site pushes that retval as the SOURCE arg (ours VA
    # 0x6a70c1 `push eax` right before call 0x40ad9e) while the exe pushes
    # its own fixed temp -- top-level ret 'ecx' (machine.py:438) hands back
    # the this-pointer ECX already holds, exactly what the real ctor does.
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorptrlen_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    # the destination this drifts with the documented layout shift (+0x20
    # exe vs +0x24 ours); the 0xFFFFFFFB mask folds that one bit and hides
    # nothing else (see docstring).  The source arg stays compared.
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['cstringassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                'arg_masks': [0xFFFFFFFB, None]})
    # COMPARED: the size argument pins m_nPath<<2; identical bump sequences
    # put both m_pPath blocks at the same heap offset so the copied path
    # contents compare byte for byte.
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    # codegen-shape asymmetries, none behavior:
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})       # vanilla 3 dtors, ours may differ
    if side == 'ours':
        # vanilla inlines the name copy (dword+byte loops) and the path
        # copy (dword loop); ours calls imported memcpy for both.  The copy
        # action still performs the real memory copy, so the path block's
        # recorded heap writes compare against the exe's inline stores.
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': addrs['memcpyiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'copy', 'inline_ok': True})
    return m


SETS = {
    # Find hit: full decode with a 3-point path
    'set1-hit-3path': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                           findRet=1, name=b'AR3000', position=100,
                           nPath=3, currPath=1, destX=50, destY=60,
                           points=(1, 2, 3)),
    # Find miss: FALSE, every member keeps its poison
    'set2-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000, localId=0x777,
                      findRet=0, name=b'AR3000', position=100,
                      nPath=3, currPath=1, destX=50, destY=60,
                      points=(1, 2, 3)),
    # nPath 0: m_pPath = NULL, no new call, no path copy; empty name
    'set3-empty-path': dict(playerId=0, objectId=-1, localId=-1,
                            findRet=1, name=b'', position=-1,
                            nPath=0, currPath=0, destX=0, destY=0,
                            points=()),
    # odd name length, negative coords, negative point, negative localId
    'set4-negative-odd': dict(playerId=0x99, objectId=0x7F001, localId=-2,
                              findRet=1, name=b'ODD', position=-100,
                              nPath=1, currPath=-1, destX=-50, destY=-60,
                              points=(-4,)),
    # full-width name (8), high-bit path values decode verbatim (the exe's
    # 0x3fffffff mask touches only the loop count), currPath SHRT_MAX
    'set5-boundary-fullwidth': dict(playerId=-5, objectId=0, localId=0,
                                    findRet=1, name=b'12345678', position=0x7FFFFFFF,
                                    nPath=2, currPath=0x7FFF, destX=-1, destY=1,
                                    points=(0x7FFFFFFF, -1)),
}
