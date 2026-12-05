"""0x509730 CMessage51::UnmarshalMessage -- differential case.

The exe decodes a network search message into a CMessage51: header (player id
@+3, remote id @+7), frontList byte @+0xB written to this+0x18 UNCONDITIONALLY
before the branch (0x509789), bSearch byte @+0xC, then ONE target Find
(0x5097AF) before any branch -- a miss returns FALSE with the members left
poisoned.  A hit stores the local id at this+4; bSearch==0 stores the point
x/y from wire +0xD/+0x11 into this+0xC/0x10 and returns 1.  bSearch==1
allocates a packed CSearchRequest (0x60, operator new 0x7FC95B -- VC6 folds
scalar and array news to one address) and runs the REAL ctor 0x548FD0
natively, whose GetFrameRate chain (g_pBaldurChitin -> pActiveEngine ->
engine+4 -> vid fps byte; exe walks chitin+0x3C4 and vid+0x94, ours its
own compiled CChitin::pActiveEngine / CVidMode fps slot, resolved live)
reads fps=0 in both engines, taking the <10 arms:
minNodes=MINNODES*(0+1)/10=50, minNodesBack=20 (MINNODES/MAXNODES/... are
statically initialized in OUR image too, so the ctor writes compare).  The
body then decodes: sourceSide/counts/removeSelf/frontList2/nAL byte @+0x16,
the area name (nAL bytes) into a 12-byte zeroed STACK buffer, GetArea on a
by-value CString temp, searchBitmap = area + 0x76C UNCONDITIONALLY
(0x5098B6, even for NULL), terrain 16 bytes, pathSmooth, collisionSearch,
collisionDelay, exclusive, source Find (miss -> req+0x2C = image [0x851878]
= 0xFFFFFFFF, which is what OUR INVALID_INDEX (-1) holds), sourcePt, then a
party loop (new LONG[n1], count byte captured BEFORE the loop, per-entry
Find -- a miss decrements req+0x7 but keeps walking the ORIGINAL bound,
leaving the slot at its bump_new fill), a target loop (same shape, req+0x8),
a points loop (new POINT[n3], no Find), and five consecutive wire LONGs
into req+0x44..0x54 that overwrite everything the ctor put there.  No
trailing cnt == dwSize guard; returns 1 / 0.

Compare-invisible divergences (documented, NOT stepped around): the exe
copies nAL UNCLAMPED bytes into the 12-byte stack buffer (0x509879, overflows
for nAL > 8) while ours clamps to 8 (P4-10) -- both buffers live on the
dropped stack and the GetArea/CString stubs never deref the content, and the
terrain offsets use the wire byte on both sides.  The exe body has NO CString
dtor call (VC6 inlined it) while ours calls one at the end of the temp's full
expression -- the dtor stub is inline_ok on both sides.  The CString ctor and
GetArea run as stubs on both sides (never the real bodies); GetArea's two
recorded args carry stub/fixture artifacts and are folded with arg_masks [0,0]
(see the stub comment for the exact mechanism -- the stub never derefs them),
and the by-value CString CONTENT never enters the compare because no side's
stub derefs the buffer.  The native ctors also differ in terrain-fill
granularity only: the exe fills req+0x14..0x23 with four dword writes of the
image byte at [0x84d6a3] (0x548FE7), ours with sixteen byte writes of the
image byte at [0xc5f74e] -- same addresses, same bytes, so the sets land
EQUAL(state).

The CMessage51 layout is IDENTICAL in both engines (vptr, m_targetId +4,
m_sourceId +8, m_ptTarget +0xC, m_pSearchRequest +0x14, m_frontList +0x18,
size 0x1C), so the case uses no field map and poisons the members at fixed
offsets; m_sourceId is never written by either body and must survive poisoned.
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
ENGINE_SLOT_ORIG = 0x3C4    # exe: chitin + pActiveEngine
FPS_OFF_ORIG = 0x94         # exe: vid fps byte (ours resolved live:
                            # CVidMode::field_94, was 0xB4 at landing)

CASE = {
    'name': 'CMessage51::UnmarshalMessage',
    'short': 'CMessage51::Unmarshal',
    'exe': 0x509730,
    'ours': 'CMessage51::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage51',
    'this_size': 0x1C,
    'field_mapped': False,
    'members': (),
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'ctorstr_orig': 0x7FCC88,
              'ctorstr_ours': ('map', '??0CString@@QAE@PBD@Z'),
              'getarea_orig': 0x5B7510,
              'getarea_ours': ('map', '?GetArea@CInfGame@@QAEPAVCGameArea@@VCString@@@Z'),
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
              'new_scalar_orig': 0x7FC95B,
              'new_scalar_ours': ('map', '??2@YAPAXI@Z'),
              'new_array_ours': ('map', '??_U@YAPAXI@Z'),
              'memcpyiat_ours': ('import', 'memcpy'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u32',
}


def _wire(inp):
    if inp['bSearch'] == 0:
        w = bytearray(0x15)
        w[3:7] = struct.pack('<I', inp['player'])
        w[7:11] = struct.pack('<I', inp['remoteId'])
        w[0xB] = inp['frontList']
        w[0xD:0x11] = struct.pack('<I', inp['x'])
        w[0x11:0x15] = struct.pack('<I', inp['y'])
        return bytes(w), 0x15
    nal = inp['nAL']
    n1, n2, n3 = inp['nParty'], inp['nTargetIds'], inp['nPoints']
    ln = 0x58 + nal + 8 * (n1 + n2 + n3)
    w = bytearray(ln)
    w[3:7] = struct.pack('<I', inp['player'])
    w[7:11] = struct.pack('<I', inp['remoteId'])
    w[0xB] = inp['frontList']
    w[0xC] = 1
    w[0xD] = inp['sourceSide']
    w[0xE] = n1
    w[0xF] = n2
    w[0x10] = n3
    w[0x11:0x15] = struct.pack('<I', inp['removeSelf'])
    w[0x15] = inp['frontList2']
    w[0x16] = nal
    name = inp['name']
    w[0x17:0x17 + len(name)] = name
    off = 0x17 + nal
    w[off:off + 16] = inp['terrain']
    off += 16
    w[off:off + 4] = struct.pack('<I', inp['pathSmooth'])
    w[off + 4:off + 8] = struct.pack('<I', inp['collisionSearch'])
    w[off + 8] = inp['collisionDelay']
    w[off + 12:off + 16] = struct.pack('<I', inp['exclusive'])
    off += 16
    w[off:off + 4] = struct.pack('<I', inp['srcPlayer'])
    w[off + 4:off + 8] = struct.pack('<I', inp['srcRemote'])
    w[off + 8:off + 12] = struct.pack('<II', *inp['srcPt'])
    off += 16
    for player, remote in inp['partyPairs']:
        w[off:off + 8] = struct.pack('<II', player, remote)
        off += 8
    for player, remote in inp['targetPairs']:
        w[off:off + 8] = struct.pack('<II', player, remote)
        off += 8
    for px, py in inp['points']:
        w[off:off + 8] = struct.pack('<II', px, py)
        off += 8
    for i, v in enumerate(inp['longs']):
        w[off + 4 * i:off + 4 * i + 4] = struct.pack('<I', v)
    return bytes(w), ln


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_rarray = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        engine_slot = layout.our_offsets(
            pdb, 'CBaldurChitin')['pActiveEngine'][0]
        fps_off = layout.our_offsets(pdb, 'CVidMode')['field_94'][0]
    else:
        chitin_game, game_rarray = CHITIN_GAME_ORIG, GAME_RARRAY_ORIG
        engine_slot, fps_off = ENGINE_SLOT_ORIG, FPS_OFF_ORIG
    BLK_PTR[0] = BLK_LO
    wire, wire_len = _wire(inp)
    this = blk_alloc(0x1C)
    pdata = blk_alloc(0x80)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    engine = blk_alloc(0x20)
    vid = blk_alloc(0x100)
    rarray = game + 0x3800
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C,
                [('pData', pdata, 0x80, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    m.uc.mem_write(pdata, wire)
    # Poison every member distinctly; both engines share these offsets, so
    # no field map is involved.  m_sourceId (+8) must survive poisoned: the
    # source id lands in the REQUEST (req+0x2C), never in the message.
    m.set_this(0x04, struct.pack('<I', 0xDEADBEEF))
    m.set_this(0x08, struct.pack('<I', 0x13572468))
    m.set_this(0x0C, struct.pack('<II', 0x11111111, 0x22222222))
    m.set_this(0x14, struct.pack('<I', 0x77777777))
    m.set_this(0x18, b'\xb7')
    # Engine chain for the native CSearchRequest ctor: chitin -> game
    # (remote object array), chitin+pActiveEngine -> engine, engine+4 -> vid
    # with a ZERO fps byte (GetFrameRate returns 0 -> the <10 arms).
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(chitin + engine_slot, struct.pack('<I', engine))
    m.uc.mem_write(engine + 4, struct.pack('<I', vid))
    m.uc.mem_write(vid + fps_off, b'\x00')
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': inp['findRets'],
                'rets_writes': [[(2, [loc])] if ret == 1 else []
                                for ret, loc in zip(inp['findRets'],
                                                    inp['findLocals'])]})
    m.add_stub({'name': 'CString::CString(char const*)', 'kind': 'code',
                'addr': addrs['ctorstr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 'ecx'})
    m.add_stub({'name': 'CInfGame::GetArea', 'kind': 'code',
                'addr': addrs['getarea_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                # Recorded-arg artifacts only, folded like c508320's
                # CString::operator= fold: [0] the CInfGame `this` -- the
                # fixture derives each side's game block from its own
                # GAME_RARRAY offset, so the two engines legitimately pass
                # pointers that land at different pool offsets; [1] the
                # by-value CString: VC6 pushes the 4-byte object itself
                # (its char* was never written by the stubbed ctor -> stack
                # junk 0) while ours' MSVC code constructs the copy in the
                # arg slot (push ecx; mov ecx,esp; call ctor at 0x6a19f9..)
                # and the callee records the slot's first dword -- the same
                # never-written junk, seeded by the pushed ecx (= the
                # chitin pointer, normalized blk+0xb0).  The stub returns 0
                # on both sides and never derefs either argument.
                'arg_masks': [0, 0]})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_scalar_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    if side == 'ours':
        # VC6 folds scalar and array news into 0x7FC95B; ours uses ??2 for
        # the request and ??_U for the LONG[]/POINT[] lists.  Both carry the
        # same stub NAME so the call sequences compare.
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_array_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    # The exe body has no CString dtor call (VC6 inlined it); ours destroys
    # the GetArea temp.  inline_ok keeps that out of the compare.
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': addrs['memcpyiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'copy', 'inline_ok': True})
    return m


TERRAIN = bytes(range(0x10, 0x20))

SETS = {
    # Hit + point arm: frontList lands at +0x18, local at +4, point at
    # +0xC/+0x10; m_pSearchRequest and m_sourceId stay poisoned.
    'set1-point-hit': dict(player=0xAAAA, remoteId=0x3333, frontList=0x5A,
                           bSearch=0, x=0x1234, y=0x5678,
                           findRets=[1], findLocals=[0x777]),
    # Target Find miss BEFORE the branch: only the early frontList write
    # happens, every other member stays poisoned, return 0.
    'set2-Find-miss': dict(player=0xAAAA, remoteId=0x3333, frontList=0x5A,
                           bSearch=0, x=0x1234, y=0x5678,
                           findRets=[0], findLocals=[0]),
    # All-zero hit: frontList 0, local id 0, zero point.
    'set3-point-zero': dict(player=0, remoteId=0, frontList=0,
                            bSearch=0, x=0, y=0,
                            findRets=[1], findLocals=[0]),
    # Full search arm, all four Finds hit: request 0x60 + LONG[1] + LONG[1]
    # + POINT[1] news, terrain/path/collision/exclusive/sourcePt decode,
    # five wire LONGs over the ctor's scaled values.
    'set4-search-hit-full': dict(
        player=0xAAAA, remoteId=0x3333, frontList=0x18,
        bSearch=1, sourceSide=3, nParty=1, nTargetIds=1, nPoints=1,
        removeSelf=1, frontList2=2, nAL=8, name=b'AR1000\0\0',
        terrain=TERRAIN, pathSmooth=1, collisionSearch=1, collisionDelay=7,
        exclusive=1, srcPlayer=0xAAAA, srcRemote=0x4444, srcPt=(0x55, 0x66),
        partyPairs=[(0xAAAA, 0x1111)], targetPairs=[(0xAAAA, 0x2222)],
        points=[(0x77, 0x88)], longs=[111, 222, 333, 444, 1],
        findRets=[1, 1, 1, 1], findLocals=[0x777, 0x888, 0x999, 0xAAA]),
    # Source Find miss: req+0x2C = 0xFFFFFFFF both sides (exe image
    # [0x851878] vs our CGameObjectArray::INVALID_INDEX).
    'set5-search-source-miss': dict(
        player=0xAAAA, remoteId=0x3333, frontList=0x18,
        bSearch=1, sourceSide=3, nParty=1, nTargetIds=1, nPoints=1,
        removeSelf=0, frontList2=2, nAL=8, name=b'AR1000\0\0',
        terrain=TERRAIN, pathSmooth=0, collisionSearch=0, collisionDelay=0,
        exclusive=0, srcPlayer=0xABAB, srcRemote=0x4444, srcPt=(0x55, 0x66),
        partyPairs=[(0xAAAA, 0x1111)], targetPairs=[(0xAAAA, 0x2222)],
        points=[(0x77, 0x88)], longs=[111, 222, 333, 444, 1],
        findRets=[1, 0, 1, 1], findLocals=[0x777, 0, 0x999, 0xAAA]),
    # Party-list Find miss: req+0x7 decrements 1 -> 0, the slot keeps its
    # bump_new fill, and the loop still walks the ORIGINAL bound (1).
    'set6-search-party-miss': dict(
        player=0xAAAA, remoteId=0x3333, frontList=0x18,
        bSearch=1, sourceSide=3, nParty=1, nTargetIds=1, nPoints=1,
        removeSelf=1, frontList2=2, nAL=8, name=b'AR1000\0\0',
        terrain=TERRAIN, pathSmooth=0, collisionSearch=0, collisionDelay=0,
        exclusive=0, srcPlayer=0xAAAA, srcRemote=0x4444, srcPt=(0x55, 0x66),
        partyPairs=[(0xABAB, 0x1111)], targetPairs=[(0xAAAA, 0x2222)],
        points=[(0x77, 0x88)], longs=[111, 222, 333, 444, 1],
        findRets=[1, 1, 0, 1], findLocals=[0x777, 0x888, 0, 0xAAA]),
    # Boundary area name TESTAREA (8 chars, no NUL), LONGs at the dword
    # edges.
    'set7-search-boundary-nAL8': dict(
        player=0xFFFFFFFF, remoteId=0xFFFFFFFF, frontList=0xFF,
        bSearch=1, sourceSide=0xFF, nParty=1, nTargetIds=1, nPoints=1,
        removeSelf=0xFFFFFFFF, frontList2=0xFF, nAL=8, name=b'TESTAREA',
        terrain=bytes(range(0xE0, 0xF0)), pathSmooth=0x7FFFFFFF,
        collisionSearch=0x80000000, collisionDelay=0xFF,
        exclusive=0xFFFFFFFF, srcPlayer=0xFFFFFFFF, srcRemote=0x80000001,
        srcPt=(0xFFFFFFFF, 0x80000000), points=[(0x7FFFFFFE, 0x1)],
        partyPairs=[(0xFFFFFFFF, 0x1357)], targetPairs=[(0x80000000, 0x2468)],
        longs=[0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, 1, 0x7FFFFFFE],
        findRets=[1, 1, 1, 1], findLocals=[0x1357, 0x2468, 0x1357, 0x9ABC]),
    # nAL=9 (exe overflows its 12-byte buffer with 9 name bytes, ours clamps
    # the copy to 8 -- compare-invisible: stack, and every later offset uses
    # the wire byte on both sides).
    'set8-search-nAL9-clamp': dict(
        player=0xAAAA, remoteId=0x3333, frontList=0x18,
        bSearch=1, sourceSide=3, nParty=1, nTargetIds=1, nPoints=1,
        removeSelf=1, frontList2=2, nAL=9, name=b'AR1000\0\0X',
        terrain=TERRAIN, pathSmooth=1, collisionSearch=1, collisionDelay=7,
        exclusive=1, srcPlayer=0xAAAA, srcRemote=0x4444, srcPt=(0x55, 0x66),
        partyPairs=[(0xAAAA, 0x1111)], targetPairs=[(0xAAAA, 0x2222)],
        points=[(0x77, 0x88)], longs=[111, 222, 333, 444, 1],
        findRets=[1, 1, 1, 1], findLocals=[0x777, 0x888, 0x999, 0xAAA]),
}
