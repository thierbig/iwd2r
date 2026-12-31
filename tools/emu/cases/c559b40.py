"""0x559B40 CWorldMap::FindPath (exe) / CWorldMap::FindPath (ours).

Dijkstra over the world-map areas.  The differential is the recorded
(nMap, nArea) GetAllLinks call sequence across relax AND the rebuild walk,
the assert count, and the returned path pointer (returns='ptr'):
GetAllLinks is stubbed on BOTH sides with materialized CList/CObList
contents planted identically; the string/map/allocation funnel
(CopyToString, CString ctor/dtor, map lookup, operator new/delete, plex)
is inline_ok or per-side scripted (rationale in the comment block below).

Driven: path-2hop (0 -> 1 via area 2, nearest-first pops), unreachable
(dst flags=1: explorable bit 0x4 clear, nothing relaxable, open drains,
FreeDataChain, NULL) and src-eq-dst (src == dst: the exe 559d1a
`je 559ff4` skips the search, allocates the path list at 559ff4 and
55a053 `je 55a190` exits with ZERO GetAllLinks calls -- an EMPTY path
returned; ours mirrors it via the while(nCurArea != nDstArea) skip and
the pred=-1 stop before the rebuild's first GetAllLinks.  The set's
getalllinks rets are EMPTY, so a stray call would crash loudly.)

Ceiling: EQUAL(state,layout), not EQUAL -- the exe SetSize order is
aPrevious/aState/aDistance (559c9d/559cb0/559cc3), ours is
aState/aPrevious/aDistance (source decl order, 890b3e/890b4f/890b60);
the blk region classifies as 'other' in machine._region, so that is a
positional write-stream difference only and is never replayed into
final_state.  Internal scratch allocation order, no observable effect.

Undriven by construction: assert-firing inputs -- UtilAssert is noreturn
on both sides and a terminated compare can never carry equal tokens; the
arg SHAPE parity (4 cdecl args, line/file/cond/NULL) is pinned statically
and any unexpected assert shows as a loud terminated-DIFF.
"""

# Dijkstra over the world-map areas: 4 entry UTIL_ASSERTs (src/dst area
# indexes, src/dst area visible bit), 3 CObArray state arrays (state /
# previous / distance) sized m_nAreas, then the do-while: GetAllLinks on
# the CURRENT area, per link resolve the visible area's resref off the
# chitin chain (CopyToString + CString ctor/dtor PER LINK) into sub_55A450
# (map lookup), assert the link map / link index, read the link's target
# area + distance scale, relax against the target area's explorable bit
# (0x4).  Pop the nearest open area; empty open -> FreeDataChain + fail.
# On hit, allocate the CWorldMapList path (0x1C, vtable 0x84EBCC,
# blockSize 10) and walk `previous` backwards: per step GetAllLinks on the
# PREDECESSOR, scan for the link whose m_nArea == the current area, AddTail
# (inline CPlex_Create freelist dance).  Teardown: FreeDataChain + 3x
# CObArray dtor.
#
# Stubbing and the honest comparison:
# - GetAllLinks 0x559840 / ours ?GetAllLinks@CWorldMap@@QAEPAV?$CList@II@@II@Z
#   stubbed on BOTH sides with materialized CList/CObList contents planted
#   identically (header 0x1C: vptr, head@4, tail@8, count@0xC, free@0x10,
#   blocks@0x14, blockSize@0x18; node 0xC: next, prev, data).  The vtable
#   word is per-side by construction (exe 0x84EBCC literal vs ours from the
#   map) -- the only slot ever loaded is +4 (deleting dtor), each side's own
#   vtable resolves it natively.  THE differential: the recorded
#   (nMap, nArea) call sequence across relax AND the rebuild loop, plus the
#   assert count and the returned path pointer (returns='ptr'; identical
#   allocation order per side maps both H blocks to the same symbolic heap
#   token).
# - map lookup: exe calls sub_55A450(this, CString by-value 4 bytes) per
#   link, ours calls 0-arg sub_55A3A0() per link (src/CWorldMap.cpp:496;
#   it builds the CString temp internally and forwards to sub_55A450).
#   Same funnel, different arg shape -> inline_ok on both sides (filtered
#   from calls_eq), scripted ret 0: nLinkMap 0 on both sides, so the
#   downstream m_ppLinks[0]/m_pData[0] reads see the same planted world map.
# - allocation identity (kept divergence, compat/mfc_list.h): exe MFC
#   CObArray/CObList use CPlex block chains (CPtrArray_SetSize 12-byte
#   arrays, inline CPlex_Create nodes in the path list, FreeDataChain
#   teardown); ours uses CDWordArray over std::vector (SetSize out-of-line,
#   per-node plain `new`) -- operator new/delete are inline_ok stubs on both
#   sides whose scripted return addresses are per-side but land on
#   identically sized blocks, so every surviving value (the three arrays,
#   the path list, the path nodes) is written by NATIVE code on both sides.
#   CAVEAT: the array buffers land CROSSWISE -- exe SetSize order is
#   aPrevious/aState/aDistance (calls 559c9d/559cb0/559cc3, buffer identity
#   cross-checked via the fill/init reads 559cd5=ctor1 state, 559cf3 prev,
#   559cfe dist), ours is aState/aPrevious/aDistance (source decl order,
#   calls 890b3e/890b4f/890b60).  The blk region classifies as 'other' in
#   machine._region, so this is a POSITIONAL write-stream difference only:
#   final_state replays this/args/heap, never the arrays.  Internal scratch
#   allocation order, no observable effect; kept divergence, and the reason
#   this case's ceiling is EQUAL(state,layout) not EQUAL.
#   exe opdel nargs 1 (scalar ??3),
#   ours opdel nargs 2 (??3@YAXPAXI@Z ptr,size) -- both inline_ok, shapes
#   per side, never compared.
# - util_assert: exe pushes (line, __FILE__, cond-string, 0) -- 4 cdecl
#   args, ours' macro is UtilAssert(__LINE__, __FILE__, #cond, NULL) --
#   identical shape.  noreturn on both sides; slots 1/2 via arg_cstr (the
#   pointed-to literals are per-image; the CONTENT compares), slot 0 is the
#   __LINE__ (exe 0x4e8 == ours 1256), slot 3 NULL on both.
# - exe-only plants: the chitin chain FindPath walks per link to fetch the
#   visible area's CResRef (DAT_008cf6dc+0x1c54 -> game; game+0x37e0 byte
#   index 0; game+0x37e2 -> area; area+0x1f0 "AR2000").  Ours never touches
#   it (its sub_55A3A0 is stubbed above that walk).
#
# Sets: path-2hop (0 -> 1 via area 2: relax 0 pushes 1 (d10) and 2 (d5),
# pop 2 relaxes 1 to d8 pred=2, pop 1 == dst, rebuild walks pred 2 then 0
# returning links 2 then 1), unreachable (dst flags=1: bit 0x4 clear ->
# nothing relaxable, open drains, FreeDataChain, NULL) and src-eq-dst
# (src == dst: zero GetAllLinks, empty path returned -- see the
# src == dst arm note below).
#
# Undriven arms, both by construction rather than by choice:
# - Assert-firing inputs: UtilAssert is noreturn on both sides, and a
#   terminated compare would carry ours' OWN __FILE__/__LINE__/#cond
#   (port-native metadata, per-image by construction) against the exe's
#   originals -- they can never be equal tokens.  Same policy as
#   c4022e0.  The arg SHAPE parity is pinned statically: exe pushes
#   (line, file, cond, NULL) -- 4 cdecl args -- identical to ours'
#   macro UtilAssert(__LINE__, __FILE__, #cond, NULL); any UNEXPECTED
#   assert in the driven sets shows as a loud terminated-DIFF.
# - src == dst: pinned by set src-eq-dst (dst flag-visible).  NOT a
#   do-while: exe 559d1a `je 559ff4` skips the search, allocates the path
#   list at 559ff4 (opnew 0x1c), reads previous[nSrc] at 55a049, and
#   55a053 `je 55a190` exits with ZERO GetAllLinks calls -- an EMPTY path
#   returned.  ours mirrors it via the `while (nCurArea != nDstArea)` skip
#   and the pred=-1 stop before the rebuild's first GetAllLinks
#   (src/CWorldMap.cpp:527/561).  The set's getalllinks rets are EMPTY, so
#   a stray GetAllLinks on either side would return NULL and crash the
#   compare loudly (ERROR), not pass silently.

import struct
from pathlib import Path

VT_EXE = 0x84EBCC

CASE = {
    'name': 'CWorldMap::FindPath',
    'short': 'CWorldMap::FindPath',
    'exe': 0x559B40,
    'ours': 'CWorldMap::FindPath',
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x40,
    # m_cHeader (aggregate) is not PDB-annotated -- only the two pointer
    # members the algorithm dereferences are mapped.
    'members': ('m_pData', 'm_ppAreas'),
    # m_ppLinks (+0x18) is dereferenced by both sides but is not in the
    # PDB-annotated member list -- left out of `members`, the raw reads go
    # through the planted pointer at this+0x18 either way.
    'field_mapped': True,
    'extra': {
        'vt_ours': ('map', '??_7?$CList@II@@6B@'),
        'ga_ours': ('map', '?GetAllLinks@CWorldMap@@QAEPAV?$CList@II@@II@Z'),
        'ml_ours': ('map', '?sub_55A3A0@CWorldMap@@QAEIXZ'),
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
        # Post-CArray-compat rebuild, FindPath's temp-list teardown also
        # reaches the plain scalar delete ??3@YAXPAX@Z(void*) (no size
        # tag).  Left unstubbed it runs the real CRT free() on a fixture
        # block and dies in __security_check_cookie; same modeling as the
        # size-tagged sibling above.
        'opdel2_ours': ('map', '??3@YAXPAX@Z'),
        # ours' CDWordArray::SetSize grow path fills through the CRT
        # memset IMPORT (unique in this build: vcruntime140.dll); the raw
        # image's IAT slot holds stale bytes.  Resolved to the slot VA at
        # run time -- no literal.
        'memset_ours': ('import', 'memset'),
        'memmove_ours': ('import', 'memmove'),
        'memcpy_ours': ('import', 'memcpy'),
    },
    'returns': 'ptr',
}


def w32(uc, a, *dw):
    for i, v in enumerate(dw):
        uc.mem_write(a + 4 * i, struct.pack('<I', v & 0xFFFFFFFF))


def build(side, inp, pe, addrs, ctx):
    # lazy import: the contract test loads case modules without unicorn
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CWorldMap')
        assert off['m_pData'][0] == 0x10, off
        assert off['m_ppAreas'][0] == 0x14, off
        assert off['m_ppLinks'][0] == 0x18, off

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)
    data = blk_alloc(0xB8)
    aptr = blk_alloc(4)
    lptr = blk_alloc(4)
    aarr = blk_alloc(3 * 0xF0)
    lk = blk_alloc(3 * 0xD8)
    plex = blk_alloc(0x200)
    arrs = [blk_alloc(0x40) for _ in range(3)]
    strs = [blk_alloc(0x40) for _ in range(8)]
    pathlist = blk_alloc(0x1C)
    pnodes = [blk_alloc(0x40) for _ in range(8)]

    bn = blk_alloc(4)
    bs = blk_alloc(4)
    bd = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                [('nMap', bn, 4, 'val'), ('nSrc', bs, 4, 'val'),
                 ('nDst', bd, 4, 'val')])
    uc = m.uc
    w32(uc, bn, 0)
    w32(uc, bs, inp['src'])
    w32(uc, bd, inp['dst'])
    vt = VT_EXE if side == 'orig' else addrs['vt_ours']

    def clist(vals):
        hdr = blk_alloc(0x1C)
        nodes = [blk_alloc(0xC) for _ in vals]
        for i, n in enumerate(nodes):
            nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
            prv = nodes[i - 1] if i > 0 else 0
            w32(uc, n, nxt, prv, vals[i])
        w32(uc, hdr, vt,
            nodes[0] if nodes else 0,
            nodes[-1] if nodes else 0,
            len(vals), 0, 0, 10)
        return hdr

    # World map object: 1 map, data blob, area table, link table.
    w32(uc, this + 0x8, 1)
    w32(uc, this + 0x10, data)
    w32(uc, this + 0x14, aptr)
    w32(uc, this + 0x18, lptr)
    # Data blob 0xB8 per map: 3 areas, 3 links.
    w32(uc, data + 0x20, 3)
    w32(uc, data + 0x2C, 3)
    w32(uc, aptr, aarr)
    w32(uc, lptr, lk)
    # m_ppAreas[nMap] is ONE contiguous array of 0xF0-byte areas (exe:
    # m_ppAreas[nMap]+dest*0xF0+0x30); flags at +0x30: bit0 visible
    # (asserts), bit2 explorable (relax).
    w32(uc, aarr + 0x30, 5)
    w32(uc, aarr + 0xF0 + 0x30, inp['dst_flags'])
    w32(uc, aarr + 2 * 0xF0 + 0x30, 5)
    # Links: 0 -> area 1 scale 10; 1 -> area 2 scale 5; 2 -> area 1 scale 3.
    w32(uc, lk + 0x00, 1)
    w32(uc, lk + 0x24, 10)
    w32(uc, lk + 0xD8 + 0x00, 2)
    w32(uc, lk + 0xD8 + 0x24, 5)
    w32(uc, lk + 2 * 0xD8 + 0x00, 1)
    w32(uc, lk + 2 * 0xD8 + 0x24, 3)

    # GetAllLinks results, planted identically per side.
    l0a = clist([0, 1])
    l2 = clist([2])
    l1 = clist([])
    l0b = clist([0, 1])

    if side == 'orig':
        # Chitin chain walked per link for the visible area's resref.
        chitin = blk_alloc(0x2000)
        game = blk_alloc(0x400)
        var = blk_alloc(0x300)
        # FindPath loads the chitin pointer from absolute ds:0x8cf6dc
        # (559d53; BSS-zero in the raw image) then walks +0x1c54 -> game.
        w32(uc, 0x8CF6DC, chitin)
        w32(uc, chitin + 0x1C54, game)
        uc.mem_write(game + 0x37E0, b'\x00')
        w32(uc, game + 0x37E2, var)
        uc.mem_write(var + 0x1F0, b'AR2000\x00\x00')

    mode = inp['mode']
    if mode == 'path-2hop':
        rets = [l0a, l2, l2, l0b]
    elif mode == 'unreachable':
        rets = [l0a, l2]
    else:
        rets = []

    # opnew rets are per-side: the exe consumes 3 array buffers + the path
    # object (its list nodes are carved inline from the plex block, no
    # opnew); ours consumes 3 array buffers, one node per 2->1 AddHead
    # (2 in path-2hop), the path object, then one node per AddTail.  The
    # path object lands on the same `pathlist` block on both sides, so the
    # returns='ptr' lane compares.  src-eq-dst walks no links and allocates
    # no nodes: 3 arrays + the path object, identically on both sides --
    # without the mode branch ours' 4th ret would be strs[0] and the
    # returned path token would miss the exe's.
    if mode == 'src-eq-dst':
        new_rets = arrs + [pathlist]
    elif side == 'orig':
        new_rets = arrs + [pathlist] + pnodes
    else:
        new_rets = arrs + strs[:2] + [pathlist] + pnodes
    if side == 'orig':
        # cdecl, caller cleans (add esp,0x10 at 559d2a etc.); noreturn so
        # pop only matters if the assert fires in a driven set.
        m.add_stub({'name': 'util_assert', 'addr': 0x780C00,
                    'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                    'arg_cstr': [False, True, True, False], 'noreturn': True})
        m.add_stub({'name': 'getalllinks', 'addr': 0x559840,
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'rets': rets})
        # CResRef::CopyToString(this=&link area resref, &CString) -- the
        # exe inlines sub_55A3A0's body here (ours keeps it behind the
        # stubbed sub_55A3A0).  Stopped at 0x78a9f0 rather than run: its
        # CString::operator= (0x7fcd57) ends in the lstrlenA import slot
        # [0x84713c], which is unresolved in the raw image (thunk at
        # 0x4a373c executes as garbage).  inline_ok: ours never issues
        # this call (its lookup is stubbed above the CString layer).
        # ret $0x4 at 78aa16; value irrelevant -- the lookup is ret 0.
        m.add_stub({'name': 'copy_to_string', 'addr': 0x78A9F0,
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'inline_ok': True, 'default': {'ret': 0}})
        # CString(const CString&) 0x7fc98f and ~CString 0x7fcc1a around
        # the by-value lookup key: the copy ctor's empty-string arm
        # still calls CString::operator= (0x7fcd57, call at 7fc9b7 ->
        # lstrlenA [0x84713c]) and the dtor's free arm calls [0x847140]
        # (7fcc2e) -- both unresolved import slots in the raw image.
        # The temp is only read by the stubbed map_lookup, so ret 0
        # leaves nothing observable.  c4369e0 stubs the same pair.
        m.add_stub({'name': 'cstring_ctor', 'addr': 0x7FC98F,
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'cstring_dtor', 'addr': 0x7FCC1A,
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'map_lookup', 'addr': 0x55A450,
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'inline_ok': True, 'rets': [0, 0, 0, 0]})
        m.add_stub({'name': 'opnew', 'addr': 0x7FC95B,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'inline_ok': True, 'rets': new_rets})
        m.add_stub({'name': 'opdel', 'addr': 0x7FC984,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'plex_create', 'addr': 0x7FB7A8,
                    'conv': 'cdecl', 'nargs': 3, 'pop': 12,
                    'inline_ok': True, 'rets': [plex] * 8})
        # CPlex::Free -- THISCALL (caller 0x5477e6 loads ecx,[esi+0x14], no
        # stack args) ending in a plain `ret` at 0x7fb7dd: pop 0.  pop 4
        # over-pops esp, and the deleting dtor's balanced epilogue then
        # reads its return address 4 bytes high -> fetch eip=0x2 (r3 crash).
        m.add_stub({'name': 'plex_free', 'addr': 0x7FB7C8,
                    'conv': 'thiscall', 'nargs': 1, 'pop': 0,
                    'inline_ok': True})
    else:
        # cdecl (us: UtilAssert(int, const char*, const char*, const char*),
        # caller cleans); noreturn.
        m.add_stub({'name': 'util_assert', 'addr': addrs['ua_ours'],
                    'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                    'arg_cstr': [False, True, True, False], 'noreturn': True})
        m.add_stub({'name': 'getalllinks', 'addr': addrs['ga_ours'],
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'rets': rets})
        m.add_stub({'name': 'map_lookup', 'addr': addrs['ml_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'rets': [0, 0, 0, 0]})
        m.add_stub({'name': 'opnew', 'addr': addrs['opnew_ours'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'inline_ok': True, 'rets': new_rets})
        # ours ??3@YAXPAXI@Z(void*, size_t) is cdecl, caller cleans.
        m.add_stub({'name': 'opdel', 'addr': addrs['opdel_ours'],
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0, 'inline_ok': True})
        # Plain sibling ??3@YAXPAX@Z(void*), cdecl, caller cleans; ours
        # only (the exe deletes through its own stubbed sites).
        m.add_stub({'name': 'opdel2', 'addr': addrs['opdel2_ours'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'inline_ok': True})
        # ours' SetSize fills through the imported memset (cdecl, caller
        # cleans; the raw image's IAT slot holds stale bytes and dispatches
        # into an unrelated EH funclet).  Redirect the slot to a 'fill'
        # stub with memset(dst, val, n) semantics; the exe's fill is
        # inline CRT code, so ours-side calls are inline_ok (never
        # compared).
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
        # Same treatment for the vector copy path: SetSize/operator[] fill
        # via std::_Copy_memmove_tail through the imported memmove, and the
        # sibling memcpy import goes stale identically.  Non-overlapping
        # regions here, so the 'copy' (memcpy) semantics cover both.
        m.add_stub({'name': 'memmove', 'kind': 'iat',
                    'addr': addrs['memmove_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})

    return m


SETS = {
    'path-2hop': {'mode': 'path-2hop', 'src': 0, 'dst': 1, 'dst_flags': 5},
    'unreachable': {'mode': 'unreachable', 'src': 0, 'dst': 1, 'dst_flags': 1},
    'src-eq-dst': {'mode': 'src-eq-dst', 'src': 1, 'dst': 1, 'dst_flags': 5},
}
