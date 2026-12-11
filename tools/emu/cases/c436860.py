"""CASE 0x436860 CBaldurMessage::OnMovieRequestToServer(INT, BYTE*, DWORD) -> BOOLEAN
(multiplayer 'host asks us to play the dawn/dusk movie' handler, G5-NET group).

Fixture: chitin blob (0x2000) planted as g_pChitin (exe literal 0x8CF6D8; ours
('map','?g_pChitin@@3PAVCChitin@@A')); CBaldurChitin blob planted as
g_pBaldurChitin (0x8CF6DC / ('map','?g_pBaldurChitin@@3PAVCBaldurChitin@@A'));
CInfGame blob pointed at by baldur->game; CScreenWorld blob pointed at by
baldur->world.  CNetwork at chitin+0x952: session-open +0x6E0 / hosting +0x6E1
(exe literals +0x1032/+0x1033, ours read live via layout.our_offsets with drift
asserts -- 4337D0/43BA50 fixture).  The wire block holds a Pascal-style movie
name: byte[3] = length 8, bytes[4..11] = "AR1000"/"BGSUNRIS"/"BGSUNSET".

Waivers (each verified against the listings, exe 0x436860..0x4369d2 vs ours
0x689ef0..0x68a05f):
 1. Session gates: exe inlines the [g_pChitin]+0x1032/+0x1033 byte tests
    (0x43687a/0x43688f); ours calls real GetSessionOpen (ILT 0x40f06a) and
    GetSessionHosting (ILT 0x418dc2) over the same planted bytes.  No stub
    events either side.  The closed/not-hosting bail builds NO string temps on
    either side (exe 0x4369be xor al,al; ours 0x68a043 xor al,al).
 2. Wire plumbing: exe's a2 is an INDEX into the caller-populated table
    [0x85E670] (at-rest image value 0x3; the fixture plants the wire block
    there) -- len = tbl[a2], chars at tbl+a2+1 (0x4368a1..0x4368d9).  Ours' a2
    is a DIRECT pointer -- len at +3, chars at +4 (0x689f4d).  Per side the a2
    arg block is 4 bytes 'val' under the same snap name 'idx': orig plants
    the at-rest index 3, ours plants the wire-block address (read at start);
    the wire block itself is unnamed scratch both sides (read-only -> zero
    recorded writes -> never enters the state diff).  Ours adds a min-8 clamp
    on the wire length (documented deviation P4-10 in CMessage.cpp; the exe
    rep movs dwords unchecked into a 9-byte stack buffer).  Driven length is
    exactly 8, so the clamp never engages.
 3. Movie statics: exe's runtime-init statics [0x8E79D8]/[0x8E7A08] are
    planted as 0x20-byte blks (CStringData header nRefs=-1 / nDataLength=8 /
    nAllocLength=0x20 at p, chars "BGSUNRIS"/"BGSUNSET" at p+12, m_pchData =
    p+12).  Copy-ctor 0x7fc98f runs REAL (its nRefs<0 path lands in
    operator=(LPCTSTR)); 0x7FCD57 is stubbed orig-only with action
    'assign_ecx' deref False inline_ok (the refcount dance reduces to the one
    observable store temp.m_pchData = src).  GetBuffer 0x7FCFFE then runs REAL
    (nRefs<=1 and 8<=0x20 -> returns m_pchData unchanged) and both compares
    are inline repe cmpsb over nDataLength=8 (0x436920/0x43693f).
 4. Ours runs the WHOLE string chain real: compat default ctor 0x4163bf
    (0x8fad80 -> 0x8fb880 -> 0x8fb530, which just returns the in-image empty
    static 0xea1c7c -- pure), CResRef ctor 0x40551a (0x6ebc70, with core
    helper 0x6ec260 uppercase (pure loop) + NUL-pad through the memset IAT
    thunk 0xbc34a9 -- only names SHORTER than 8 reach the memset; len-8
    names take the 0x6ec280 pop/ret), CopyToString 0x408b02
    (0x6ec0f0), compat operator=(LPCTSTR) 0x420252 (0x8fae10, whose
    GetBuffer/alloc path runs under ours-only IAT/code stubs: memcpy/memmove/
    memset/malloc/free as ('import', name) and scalar new/delete[] as
    bump_new/free),
    compare 0x417427 (0x8fb360, pure NUL-based byte loop); the temps' dtor is
    stubbed both sides (waiver 5).
    Ours' movie statics [0xEDA1D8]/[0xEDA1F8] are planted with m_pchData
    pointing at NUL-terminated 9-byte blks ("BGSUNRIS\0"/"BGSUNSET\0" -- the
    compare is NUL-based, no headers needed).  No stub events on the string
    chain either side -> call lists stay symmetric.
 5. Dtor: stubbed BOTH sides under one shared name (43BA50 precedent).  The
    exe's real dtor 0x7FCC1A decrements nRefs UNCONDITIONALLY (only the
    shared-empty special case at 0x7fcc22 skips) through the unbound IAT
    slot [0x847140] (InterlockedDecrement -- its raw file-image value jumps
    into random game code and wild-fetches), then frees the buffer at <= 0;
    with the assign_ecx temps sharing the planted -1 statics that would free
    fixture memory (the real operator=(LPCTSTR) 0x7fcd57 would have given
    each temp a private refcount-1 buffer).  Ours' real dtor 0x42058b would
    free the bump_new'd temp buffer through the stubbed IAT free.  Both
    reduce to a no-op named event; the planted statics stay untouched.
 6. Screens read: exe literals [0x8CF6DC]+0x1C54 (game), mode +0x43E2,
    hostdialog byte +0x1C58, world +0x1C88, hardpaused byte +0x146; ours reads
    the same fields through its live layout (m_pObjectGame via
    layout.our_offsets; mode via nested CInfGame m_gameSave.m_mode; hostdialog
    via nested m_multiplayerSettings.m_bHostPermittedDialog; m_pEngineWorld
    asserted 0x1C88; m_bHardPaused read as a DWORD at the live offset -- the
    exe reads a BYTE at +0x146, the documented header-comment deviation).
    Width-appropriate pack per side, no cross-side offset asserts.
 7. GetObjectGame: exe inlines the [g_pBaldurChitin]+0x1C54 load (0x436949);
    ours calls real GetObjectGame (ILT 0x40ca1d -> 0x48e380, a pure pointer
    read).  No stub events.
 8. Truth table: exe plays iff mode not in {0x182,0x502} AND hostdialog != 1
    AND hardpaused != 1 (bl flag chain 0x43694f..0x436983); ours evaluates the
    same conjunction with edx=1->0 on a mode hit and cmovne on hostdialog
    (0x689fdb..0x68a017).  Same branch taken on every driven set.
 9. Tails: SetPendingMovie (exe 0x6930F0 / ours map) and
    StartMovieMultiplayerHost (exe 0x6931E0 / ours map) are stubbed as the
    compared calls; arg_masks [None, 0] mask the &CResRef stack buffer (its
    address differs per side) and compare the this pointer (m_pEngineWorld)
    for real.  Return value 0 (both sides ret/discarded).

Undriven arm (documented, not emulated): wire length > 8 makes the exe copy
past its 9-byte stack buffer (UB; ours clamps to 8 per waiver 2).

Sets: closed (FALSE); not-hosting (FALSE); dawn match (TRUE, no tail); dusk
match (TRUE, no tail); play (StartMovie tail, TRUE); pending on hardpause /
mode 0x182 / mode 0x502 / hostdialog (SetPendingMovie tail, TRUE).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::OnMovieRequestToServer',
    'short': 'OnMovieRequestToServer',
    'exe': 0x436860,
    'ours': ('map', '?OnMovieRequestToServer@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x80,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [],
    'extra': {
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'dawn_ours': ('map', '?DAWN_MOVIE@CInfinity@@2VCString@@B'),
        'dusk_ours': ('map', '?DUSK_MOVIE@CInfinity@@2VCString@@B'),
        'pend': 0x6930F0,
        'pend_ours': ('map', '?SetPendingMovie@CScreenWorld@@QAEXPAE@Z'),
        'start': 0x6931E0,
        'start_ours': ('map', '?StartMovieMultiplayerHost@CScreenWorld@@QAEXPAE@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'ctol': 0x7FCD57,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'del_ours': ('map', '??3@YAXPAX@Z'),
        'memcpy_ours': ('import', 'memcpy'),
        'memmove_ours': ('import', 'memmove'),
        'memset_ours': ('import', 'memset'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STACK_LO, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    # Blob sizes are trimmed to the highest planted offset each (the bump
    # area is capped at 0x8000 before the sentinel blocks): chitin covers
    # net +0x1034, baldur world/game ptrs +0x1C88, game mode +0x43E2,
    # world hardpause +0x150.
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1100)
    baldur = blk_alloc(0x1D00)
    game = blk_alloc(0x4400)
    world = blk_alloc(0x200)
    wire = blk_alloc(0x20)
    a1 = blk_alloc(4)
    idx = blk_alloc(4)
    sz = blk_alloc(4)

    # Stack args (source order; machine pushes right-to-left): a1 INT (dead),
    # a2 the movie name, a3 DWORD (dead).  a2 is a 4-byte 'val' block on BOTH
    # sides so the state snap keys align ('arg:idx'): orig pushes the at-rest
    # table index (dword 3), ours pushes the wire-block address (read at
    # start) -- the documented protocol difference (waiver 2).  The wire
    # block itself is unnamed scratch on both sides (read-only, zero
    # recorded writes, so it never enters the state diff).
    args = [('msgfrom', a1, 4, 'val'), ('idx', idx, 4, 'val'),
            ('dwsize', sz, 4, 'val')]
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, args)

    # Wire block: Pascal-style name -- byte[3] = len, bytes[4..] = chars.
    nb = inp['name'].encode()
    m.uc.mem_write(wire + 3, pack('<B', len(nb)))
    m.uc.mem_write(wire + 4, nb)
    m.uc.mem_write(idx, pack('<I', 3 if side == 'orig' else wire))
    if side == 'orig':
        # The exe's a2 indexes the caller-populated name table [0x85E670]
        # (image at-rest 0x3, pefile-verified): plant the wire block there.
        m.uc.mem_write(0x85E670, pack('<I', wire))

    if side == 'ours':
        # g_pChitin / g_pBaldurChitin through the live globals.
        m.uc.mem_write(a('chitin'), pack('<I', chitin))
        m.uc.mem_write(a('baldur'), pack('<I', baldur))
    else:
        m.uc.mem_write(0x8CF6D8, pack('<I', chitin))
        m.uc.mem_write(0x8CF6DC, pack('<I', baldur))

    # CNetwork at chitin+0x952; session-open +0x6E0 / hosting +0x6E1 are exe
    # literals (+0x1032/+0x1033), read live for ours and asserted equal.
    net_open, net_hosting = (0x6E0, 0x6E1)
    if side == 'ours':
        import layout
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net['m_bConnectionEstablished'][0] == net_open
        assert net['m_bIsHost'][0] == net_hosting
        baldur_off = layout.our_offsets(pdb, 'CBaldurChitin')
        game_off = baldur_off['m_pObjectGame'][0]
        world_off = baldur_off['m_pEngineWorld'][0]
        assert world_off == 0x1C88
        mode_off = layout.nested_offset(pdb, 'CInfGame',
                                        ('m_gameSave', 'm_mode'))
        hdlg_off = layout.nested_offset(
            pdb, 'CInfGame',
            ('m_multiplayerSettings', 'm_bHostPermittedDialog'))
        hp_off = layout.our_offsets(pdb, 'CScreenWorld')['m_bHardPaused'][0]
        hp_pack = '<I'
    else:
        game_off, world_off = (0x1C54, 0x1C88)
        mode_off, hdlg_off, hp_off = (0x43E2, 0x1C58, 0x146)
        hp_pack = '<B'
    netbase = chitin + 0x952
    m.uc.mem_write(netbase + net_open, pack('<B', inp['open']))
    m.uc.mem_write(netbase + net_hosting, pack('<B', inp['hosting']))
    m.uc.mem_write(baldur + game_off, pack('<I', game))
    m.uc.mem_write(baldur + world_off, pack('<I', world))
    m.uc.mem_write(game + mode_off, pack('<I', inp['mode']))
    m.uc.mem_write(game + hdlg_off, pack('<B', inp['hostdialog']))
    m.uc.mem_write(world + hp_off, pack(hp_pack, inp['hardpaused']))

    # Movie-name compare material.
    if side == 'orig':
        # Runtime-init statics: planted CStringData blks (nRefs=-1 so the
        # copy-ctor's jl path and GetBuffer's nRefs<=1 test run for real).
        for static, chars in ((0x8E79D8, b'BGSUNRIS'), (0x8E7A08, b'BGSUNSET')):
            p = blk_alloc(0x20)
            m.uc.mem_write(p, pack('<iii', -1, len(chars), 0x20) + chars)
            m.uc.mem_write(static, pack('<I', p + 12))
    else:
        for g, chars in ((a('dawn'), b'BGSUNRIS'), (a('dusk'), b'BGSUNSET')):
            q = blk_alloc(0x10)
            m.uc.mem_write(q, chars + b'\0')
            m.uc.mem_write(g, pack('<I', q))

    # Compared tail calls (the only stub events in this case).
    for nm, key in (('CScreenWorld::SetPendingMovie', 'pend'),
                    ('CScreenWorld::StartMovieMultiplayerHost', 'start')):
        m.add_stub({'name': nm, 'kind': 'code', 'addr': a(key),
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [None, 0], 'default': {'ret': 0}})
    # CString dtor stubbed BOTH sides under one shared name (43BA50
    # precedent): the exe's real dtor 0x7fcc1a decrements nRefs
    # UNCONDITIONALLY (only the shared-empty special case skips) through the
    # unbound IAT slot [0x847140] (InterlockedDecrement -- its raw
    # file-image value jumps into random game code and wild-fetches), then
    # frees the buffer at <= 0.  With the assign_ecx temps sharing the
    # planted -1 statics that would free fixture memory (the real
    # operator=(LPCTSTR) would have given each temp a private refcount-1
    # buffer); ours' real dtor would free the bump_new'd temp buffer through
    # the stubbed IAT free.  Both reduce to a no-op named event; the planted
    # statics stay untouched (docstring waiver 5).
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}, 'inline_ok': True})
    if side == 'orig':
        # operator=(LPCTSTR) reached from the REAL copy-ctor 0x7fc98f.
        m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                    'addr': a('ctol'), 'conv': 'thiscall', 'nargs': 1,
                    'pop': 4, 'arg_masks': [None, 0], 'action': 'assign_ecx',
                    'deref': False, 'inline_ok': True})
    else:
        # nsb9f IAT/code stubs for ours' compat CString alloc path (55DBD0
        # lesson: unbound IAT slots hold raw file-image values = wild jumps).
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': a('memcpy'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memmove', 'kind': 'iat', 'addr': a('memmove'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        # CResRef ctor helper 0x6ec260's NUL-pad (short names only; len-8
        # names never reach it) is memset through IAT thunk 0xbc34a9.
        m.add_stub({'name': 'memset', 'kind': 'iat', 'addr': a('memset'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
        # ours' compat CString allocates through the CRT (std::malloc in
        # compat/mfc_string.cpp, c4876e0 waiver 3); malloc returns a low
        # STACK-region scratch (frames grow down from STACK_LO).
        scratch = STACK_LO + 0x1000
        m.add_stub({'name': 'malloc', 'kind': 'iat', 'addr': a('malloc'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'default': {'ret': scratch}, 'inline_ok': True})
        m.add_stub({'name': 'free', 'kind': 'iat', 'addr': a('free'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'operator new', 'kind': 'code', 'addr': a('new'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': 'bump_new', 'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': a('del'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    return m


W = dict(open=1, hosting=1, name='AR1000', mode=0x111, hostdialog=0,
         hardpaused=0)
SETS = {
    'closed': dict(W, open=0),
    'not-hosting': dict(W, hosting=0),
    'dawn': dict(W, name='BGSUNRIS'),
    'dusk': dict(W, name='BGSUNSET'),
    'play': dict(W),
    'pending-hardpause': dict(W, hardpaused=1),
    'pending-mode182': dict(W, mode=0x182),
    'pending-mode502': dict(W, mode=0x502),
    'pending-hostdialog': dict(W, hostdialog=1),
}
