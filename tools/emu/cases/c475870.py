"""0x475870 CGameArea::OnActionButtonClickTravel -- the travel
right-click handler: the click point's search square (pt/16, pt/12)
against TRAVEL_WIDTH selects an edge (west / east / north / south, or
the center fallthrough to west), the edge's flags bit 0 becomes the
direction's bit 16, a LEAVEAREA CAIAction carrying the edge RESREF
string is dispatched through CInfGame::GetGroup()->GroupAction(TRUE),
then a MOVETOPOINT action through GroupAction(FALSE).

exe listing (entry 0x475870, thiscall, one stack arg = const CPoint&
pt, void return, SEH frame); ours at CGameArea::OnActionButtonClickTravel
(src/CGameArea.cpp:5552), same shape.  Deltas and waivers the fixture
carries:

1. Accessor seam: exe SetLastClick is INLINE (three stores through
   [this+0x234]: game+0x4AA6 = -1 0x475af5, game+0x4AAA = -1 0x475afb,
   game+0x4AAE = image dword [0x851878] (= 0xffffffff) 0x475b0f) while
   ours calls the real out-of-line CInfGame::SetLastClick
   (src/CInfGame.cpp:12335: m_lastClick + m_lastTarget =
   CGameObjectArray::INVALID_INDEX).  Both write only the game blob in
   the g2 AUX region ('other' -- invisible under the contract).  Exe
   GetGroup 0x475db0 and ours' CInfGame::GetGroup (src/CInfGame.cpp:
   12210) both run un-stubbed and unrecorded over the planted blob;
   GroupAction 0x404d00 is the stubbed callee on both sides.
2. GroupAction is a thiscall with the CAIAction BY VALUE on the stack,
   and the two sides' CAIAction sizes differ (exe blob 0xD8 + BOOL +
   ptr, ret 0xE0; ours blob 0xE4 + BOOL + ptr, ret 0xEC -- ours'
   CAIAction carries 64-byte m_actorID/m_acteeID members), so the
   recorded stack-arg lists can never line up: machine.py's arg_masks
   are VALUE-width masks, every recorded list keeps 1 + nargs entries
   regardless of masking.  Twin stub 'ga' therefore records ONE masked
   arg (nargs 0, arg_masks [0]) -- the compare carries the call COUNT
   and ORDER (exactly twice: leave dispatch then move dispatch), and
   pops the real arg block (0xE0 exe / 0xEC ours) so each caller's
   stack stays aligned.  The override BOOL (leave TRUE 0x475b07 push 1
   / move FALSE 0x475b4e push ebx, mirrored in ours' body) is waived
   under this shape -- same as c47e970's GroupAction compare.
   The blob CONTENTS are uncompared by this fixture and were verified
   by reading instead: the exe default-ctors each action and stores
   members raw -- leave = id WORD 0x5b = 91 LEAVEAREA (0x4759fa via
   ds:0x84782a), SetString1("") 0x475a08, m_dest 0x475a15/0x475a1c,
   m_specificID dir|(flags&1)<<16 0x475a30, zeros 0x475a37 (specificID2)
   / 0x475a3e (specificID3) / 0x475a45 (internalFlags); move = id WORD
   0x17 = 23 MOVETOPOINT (0x475c37), 0 / -1 / 0 (0x475c40..0x475c4e),
   m_dest (0x475c55/0x475c5c), 0 (0x475c63).  The 0x475a3e store
   (m_specificID3 = 0) was missing from ours' leave ctor (the
   NOTE-Inlined ctor-163 shape) -- fixed in src; ctor-145 0x593d70
   already had the matching line.
3. The edge RESREF strings are planted EMPTY (the this-window is
   zeroed) on both sides: a non-empty CString(const char*)
   construction would route the exe's real CRT heap (uninitialized
   _crtheap under the emulator) through HeapAlloc; the empty path takes
   afxEmptyString and allocates nothing.  With empty strings the four
   SetString1 arms are observationally identical (their CString/blob
   writes are stack temps, dropped), so arm selection is proven by
   completion only -- fixture-driven branch coverage, same waiver shape
   as c47e970.  With the exe-side family stubs of delta 5 the CRT-heap
   path is unreachable regardless; the empty plant keeps the fixtures
   canonical.
4. UtilAssert stubs are noreturn on both sides (ours' CUtil::UtilAssert
   is __declspec(noreturn)); the switch default is unreachable
   (direction is always 0/4/8/12) and never driven.
5. The exe-side CString / CAIAction / CAIObjectType machinery below
   the stubbed 'ga' call is stubbed inline_ok EXE-ONLY (CString ctor
   0x7fcc88 / 0x7fc98f / 0x7fcd57, copy 0x409090, SetString1 0x41cd60
   -- ret 4; CAIAction ctor 0x403a40 / dtor 0x403b40, CString dtor
   0x7fcc1a -- ret 0; CAIObjectType ctor 0x40ae80 -- ret 0x2c, 11
   stack dwords pushed at each of its six call sites; the pops are the
   callees' ret imms).  Run un-stubbed, those exe bodies emit kept
   IMAGE writes (dword 0 at 0x4C1764, byte 0 at 0x4C176C -- a lazily
   zeroed static touched on both sides of the 'ga' calls) that ours'
   compiled machinery never produces; everything else they touch is
   stack temps (dropped).  ours' side calls no exe-address code, so
   exe-only stubs drop the whole chain from the calls compare and the
   image writes vanish; the ga blob is masked under the 'ga' compare
   regardless (delta 2).

Everything else that differs writes only stack temps or the game blob
-- invisible under the contract.  Exe-only IAT seam (defensive once
the delta-5 family is stubbed): the chain calls KERNEL32 lstrlenA
([0x84713c], arg always the empty constant 0x8c5cf8 -> ret 0 exact),
InterlockedDecrement ([0x847140], ret 1 keeps the stack-temp CString
free path unentered) and InterlockedIncrement ([0x847138], COW assign,
return ignored); all three are inline_ok import calls, invisible under
the contract.  Expected verdict: EQUAL per set.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameArea::OnActionButtonClickTravel',
    'short': 'CGameArea::OnActionButtonClickTravel',
    'exe': 0x475870,
    'ours': 'CGameArea::OnActionButtonClickTravel',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'ga_orig': 0x404D00,    # CAIGroup::GroupAction (CAIAction by value)
        'ga_ours': ('map', '?GroupAction@CAIGroup@@QAEXVCAIAction@@HPAV2@@Z'),
        'ua_orig': 0x780C00,    # UtilAssert (exe returns; ours noreturn)
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chitin_orig': 0x8CF6DC,  # g_pBaldurChitin (g2 seam)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

# exe literals (listing in the docstring; m_header at this+0):
EXE_OFF_M_PGAME = 0x234      # CInfGame* m_pGame (0x475ae8, 0x475b31)
EXE_F_N = 0x18               # m_header.m_flagsEdgeNorth byte
EXE_F_E = 0x24               # m_flagsEdgeEast byte
EXE_F_S = 0x30               # m_flagsEdgeSouth byte
EXE_F_W = 0x3C               # m_flagsEdgeWest byte (0x475906 mov bl,[esi+0x3c])
EXE_OFF_NAREAX = 0x54C       # m_cInfinity.nAreaX (decompile)
EXE_OFF_NAREAY = 0x550       # m_cInfinity.nAreaY (decompile)
# edge RESREF strings (read for SetString1, planted empty): north +0x10,
# east +0x1C (0x475a94 lea eax,[esi+0x1c]), south +0x28, west +0x34
# (0x475a80 lea eax,[esi+0x34]).
EXE_IAT_LSTRLENA = 0x84713C     # KERNEL32 lstrlenA slot
EXE_IAT_INTERLOCKED = 0x847140  # KERNEL32 InterlockedDecrement
EXE_IAT_INTERLOCKEDI = 0x847138  # KERNEL32 InterlockedIncrement

THIS_SIZE = 0x800

# exe GroupAction: blob 0xD8 + BOOL + ptr (ret 0xE0); ours: blob 0xE4 +
# BOOL + ptr (ret 0xEC).  Sizes differ, so the ga stub records one
# masked arg and pops the real arg block (see _ga_spec).
GA_EXE_POP = 0xE0
GA_OURS_POP = 0xEC


def _ga_spec(side, addrs):
    # The two CAIAction sizes differ, so the recorded stack-arg lists
    # can never line up (machine.py's arg_masks are value-width masks:
    # recorded length is 1 + nargs on both sides).  Same shape as
    # c47e970's GroupAction compare: record ONE masked arg -- the
    # contract carried is the call count and order (leave then move,
    # exactly twice); the override BOOL is waived.  pop still pops the
    # real arg block so each caller's stack stays aligned.
    pop = GA_EXE_POP if side == 'orig' else GA_OURS_POP
    return {'name': 'ga', 'kind': 'code', 'addr': addrs['ga_' + side],
            'conv': 'thiscall', 'nargs': 0,
            'pop': pop, 'arg_masks': [0],
            'default': {'ret': 0}}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2
    import layout

    g2.AUX_PTR[0] = g2.AUX_LO
    BLK_PTR[0] = BLK_LO

    pdb = Path(ctx['pdb'])
    ga = layout.our_offsets(pdb, 'CGameArea')
    hdr = layout.our_offsets(pdb, 'CAreaFileHeader')
    inf = layout.our_offsets(pdb, 'CInfinity')
    ours_pgame = ga['m_pGame'][0]
    ours_nareax = ga['m_cInfinity'][0] + inf['nAreaX'][0]
    ours_nareay = ga['m_cInfinity'][0] + inf['nAreaY'][0]
    ours_fN = ga['m_header'][0] + hdr['m_flagsEdgeNorth'][0]
    ours_fE = ga['m_header'][0] + hdr['m_flagsEdgeEast'][0]
    ours_fS = ga['m_header'][0] + hdr['m_flagsEdgeSouth'][0]
    ours_fW = ga['m_header'][0] + hdr['m_flagsEdgeWest'][0]
    for off in (ours_pgame, ours_nareax, ours_nareay,
                ours_fN, ours_fE, ours_fS, ours_fW):
        assert off + 4 <= THIS_SIZE, hex(off)

    g2offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None

    this_addr = blk_alloc(THIS_SIZE)
    pt_addr = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, THIS_SIZE,
                [('pt', pt_addr, 8, 'ref')])

    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin,
                                    {'tstop': 0, 'tcast': 0}, offs=g2offs)

    w = m.uc.mem_write
    w(pt_addr, struct.pack('<ii', inp['pt_x'], inp['pt_y']))

    # this-window: zero (the edge RESREF strings stay empty -- see waiver
    # 3), then plant per-side fields (the other side's plants first and
    # this side's own last: the m_pGame plant overlaps at a shared offset
    # with DIFFERENT per-side values), then a canonical re-snapshot.
    w(this_addr, bytes(THIS_SIZE))
    plants = (
        (EXE_OFF_M_PGAME, struct.pack('<I', game),
         ours_pgame, struct.pack('<I', game + game_pad)),
        (EXE_OFF_NAREAX, struct.pack('<I', inp['nareax']),
         ours_nareax, struct.pack('<I', inp['nareax'])),
        (EXE_OFF_NAREAY, struct.pack('<I', inp['nareay']),
         ours_nareay, struct.pack('<I', inp['nareay'])),
        (EXE_F_N, struct.pack('<I', inp['flags_n']),
         ours_fN, struct.pack('<I', inp['flags_n'])),
        (EXE_F_E, struct.pack('<I', inp['flags_e']),
         ours_fE, struct.pack('<I', inp['flags_e'])),
        (EXE_F_S, struct.pack('<I', inp['flags_s']),
         ours_fS, struct.pack('<I', inp['flags_s'])),
        (EXE_F_W, struct.pack('<I', inp['flags_w']),
         ours_fW, struct.pack('<I', inp['flags_w'])),
    )
    own_last = (1, 0) if side == 'orig' else (0, 1)   # 0 = exe, 1 = ours
    for which in own_last:
        for pl in plants:
            w(this_addr + pl[2 * which], pl[2 * which + 1])
    # The state compare replays each side's writes onto its this_init, so
    # the baseline must be the SAME on both sides: a canonical image (ours
    # plants, then the exe's).  Only the overlapped m_pGame bytes differ
    # between the two, and neither body writes them on any path these sets
    # take (the write logs are compared separately).
    canon = bytearray(THIS_SIZE)
    for which in (1, 0):
        for pl in plants:
            off, data = pl[2 * which], pl[2 * which + 1]
            canon[off:off + len(data)] = data
    m.this_init = bytes(canon)

    # ga: CAIAction by value (sizes differ per side); count+order only
    # (see _ga_spec).
    m.add_stub(_ga_spec(side, addrs))
    # ua: noreturn on BOTH sides (see delta 4).
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': addrs['ua_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'noreturn': True,
                'default': {'ret': 0}})
    if side == 'orig':
        # Delta 5: the exe's CString / CAIAction / CAIObjectType chain
        # below the stubbed 'ga' call, stubbed inline_ok exe-only (see
        # docstring): un-stubbed, those bodies emit kept IMAGE writes
        # (dword 0 at 0x4C1764, byte 0 at 0x4C176C) ours never
        # produces; everything else they touch is stack temps.  pops
        # are the callees' ret imms (verified in the listing).
        for spec in (
            {'name': 'xstr_ctor1', 'addr': 0x7FCC88, 'pop': 4},
            {'name': 'xstr_ctor2', 'addr': 0x7FC98F, 'pop': 4},
            {'name': 'xstr_ctor3', 'addr': 0x7FCD57, 'pop': 4},
            {'name': 'xsetstr', 'addr': 0x41CD60, 'pop': 4},
            {'name': 'xstr_copy', 'addr': 0x409090, 'pop': 4},
            {'name': 'xact_ctor', 'addr': 0x403A40, 'pop': 0},
            {'name': 'xact_dtor', 'addr': 0x403B40, 'pop': 0},
            {'name': 'xstr_dtor', 'addr': 0x7FCC1A, 'pop': 0},
            # CAIObjectType ctor: 11 stack dwords pushed at each of its
            # six call sites (0x47595d / 0x475987 / 0x4759b1 head,
            # 0x475b5f / 0x475b7f / 0x475b9f tail), ret 0x2c.
            {'name': 'xobjtype_ctor', 'addr': 0x40AE80, 'pop': 0x2C,
             'nargs': 11},
        ):
            m.add_stub({'name': spec['name'], 'kind': 'code',
                        'addr': spec['addr'], 'conv': 'thiscall',
                        'nargs': spec.get('nargs', 1),
                        'pop': spec['pop'], 'inline_ok': True,
                        'default': {'ret': 0}})
        # Defensive IAT seam: the chain above routes three KERNEL32
        # imports through UNBOUND IAT slots -- with the family stubbed
        # these sites no longer execute, but any call outside the
        # stubbed family still needs the loader-resolved values (the
        # emulator maps raw file bytes: the slots hold their
        # IMAGE_IMPORT_BY_NAME descriptor RVAs, and executing those
        # bytes wild-jumps).  Bind them as the loader would (same
        # pattern as c47e970 / c4637b0).  pop 4: stdcall 1-arg callees
        # pop their own arg, and the caller's esp-relative addressing
        # assumes it.
        # lstrlenA 0x84713c: its arg is ALWAYS the empty constant
        # 0x8c5cf8 (b'\x00'), so ret 0 is the exact real value.
        # InterlockedDecrement 0x847140: ret 1 keeps the never-needed
        # free path unentered -- the objects are stack temps, invisible
        # under the contract.  InterlockedIncrement 0x847138 (COW
        # assign): the copy path ignores the return.  All inline_ok so
        # calls_eq is unaffected (delta 5 of c47e970).
        m.add_stub({'name': 'lstrlenA', 'kind': 'iat',
                    'addr': EXE_IAT_LSTRLENA, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'InterlockedDecrement', 'kind': 'iat',
                    'addr': EXE_IAT_INTERLOCKED, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 1}})
        m.add_stub({'name': 'InterlockedIncrement', 'kind': 'iat',
                    'addr': EXE_IAT_INTERLOCKEDI, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 2}})
    return m


SETS = {
    # west edge: sq(0,0), x < TRAVEL_WIDTH (exe 0x475906 mov bl,[esi+0x3c]
    # -> dir 4; ours the first branch).
    'west': dict(pt_x=8, pt_y=8, flags_w=0, flags_e=0, flags_n=0,
                 flags_s=0, nareax=640, nareay=480),
    # east edge, boundary-inclusive: sq(38,38), x >= 640/16-2 == 38.
    'east': dict(pt_x=608, pt_y=456, flags_e=1, flags_w=0, flags_n=0,
                 flags_s=0, nareax=640, nareay=480),
    # north edge: sq(20,0), y < TRAVEL_WIDTH.
    'north': dict(pt_x=320, pt_y=8, flags_n=1, flags_w=0, flags_e=0,
                  flags_s=0, nareax=640, nareay=480),
    # south edge, boundary-inclusive: sq(20,38), y >= 480/12-2 == 38.
    'south': dict(pt_x=320, pt_y=456, flags_s=1, flags_w=0, flags_e=0,
                  flags_n=0, nareax=640, nareay=480),
    # center fallthrough: sq(20,20) hits no edge; both sides fall through
    # to the west flags / dir 4 (the switch default below is the
    # UtilAssert arm, never reached -- waiver 4).
    'center-fallthrough': dict(pt_x=320, pt_y=240, flags_w=0, flags_e=0,
                               flags_n=0, flags_s=0, nareax=640,
                               nareay=480),
    # west edge with flags bit 0 set: direction carries 1<<16.  The bit
    # lands in the masked GA blob, so this set proves the flags read
    # path only (see waiver 3).
    'west-flags1': dict(pt_x=8, pt_y=8, flags_w=1, flags_e=0, flags_n=0,
                        flags_s=0, nareax=640, nareay=480),
}
