"""0x46F930 CGameArea::DebugDump -- the debug-dump echoer: when
bEchoToScreen is set it drives 12 DisplayText lines through
g_pBaldurChitin->m_pEngineWorld (header line, the message argument,
Name from m_resRef, Outdoor / Day-Night / Extended-Night / Weather
TRUE-FALSE from m_header.m_areaType bits 0x1/0x2/0x40/0x4, the 4-way
CITY-FOREST-DUNGEON-NORMAL areaType arm, four probability words at
+0x42..+0x48), then walks m_entryPoints and echoes one line per entry
(startX +0x20, startY +0x22, script name).  With bEchoToScreen clear it
touches nothing and returns.

exe listing (entry 0x46F930, thiscall, args = const CString& message +
BOOLEAN echo, ret 8, SEH frame); ours at CGameArea::DebugDump
(src/CGameArea.cpp:2839), same shape.  Deltas and waivers the fixture
carries:

1. sTemp.Format is CRT-backed on both sides (exe CString::Format
   0x7FAEE8 -- callee is mislabeled in the annotate tool but the call
   shape is cdecl with caller cleanup `add esp,0x10/0xc/0x18`; ours
   Format template -> CString::FormatPrintf) and would route the CRT
   heap / locale machinery under the emulator, so Format is stubbed
   INLINE_OK on BOTH sides: the formatted strings are stack temps that
   die in the next line's masked DisplayText, so their content carries
   no compared state.
2. The exe builds its CString line texts with CString(const char*)
   ctor 0x7FCC88 / dtor 0x7FCC1A and optimizes CString("") to the
   global empty CString object [0x84c960]; ours calls its own
   out-of-line CString ctors (default + const char*) and dtor through
   compat.  The whole CString family is therefore inline_ok stubbed
   per side (exe family exe-only, ours family ours-only) -- those
   objects are stack temps under the same waiver as delta 1.  Same
   for CResRef::GetResRef (exe 0x78AA20, ours real out-of-line): its
   const char* feeds only the stubbed Format.
3. DisplayText (exe 0x692460, ours
   ?DisplayText@CScreenWorld@@QAEPAU__POSITION@@ABVCString@@0HE@Z) is
   the one COMPARED callee: nargs 4 thiscall, receiver + args all
   masked -- the recorded contract is the call COUNT and ORDER (12
   echo lines + one per non-null entry), not the string pointers,
   which are stack temps / per-image globals on both sides.
4. Ours' live layout matches the exe at every offset this function
   touches (verified live in build): m_header at +0 with m_areaType
   0x40 and the probability words 0x42/0x44/0x46/0x48, m_resRef 0x1F0,
   m_entryPoints 0x1D4 with m_pNodeHead at +0, and the entry-point
   struct m_startX 0x20 / m_startY 0x22 / m_entryName[32] at 0.  The
   list node shape also matches (exe {next +0, data +8}; compat CNode
   {pNext +0, pPrev +4, data +8} -- both sides touch only +0/+8), so
   the node/data fixtures are planted once for both sides.
5. The exe SKIPS entry points whose data pointer is NULL
   (0x46FD95 mov eax,[node+8]; 0x46FD98 cmp eax,ebx; 0x46FD9C je
   0x46FDFA -- the advance still happens); ours had no such guard and
   dereferenced NULL inside the FormatPrintf argument push (fixed in
   src/CGameArea.cpp -- see the 0x46F930 fix commit).  The
   'echo-null-first' set drives exactly this path and is the
   finding's witness: exe 13 DisplayText calls (skips entry 1), ours
   errored on the NULL deref before the fix.
6. The areaType 4-way arm (CITY/FOREST/DUNGEON/NORMAL) selects only a
   format-string pointer under delta 1/3 masking, so arm selection is
   proven by completion per set (fixture-driven branch coverage, same
   waiver shape as c475870 delta 3).

Expected verdict: EQUAL per set.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameArea::DebugDump',
    'short': 'CGameArea::DebugDump(CString&, BOOLEAN) -> void',
    'exe': 0x46F930,
    'ours': ('map', '?DebugDump@CGameArea@@QAEXABVCString@@E@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'fmt_orig': 0x7FAEE8,  # CString::Format (callee label is a
        'fmt_ours': ('map',    # stale annotate name; caller-cleaned
                     '?FormatPrintf@CString@@AAAXPBDZZ'),
        'dt_orig': 0x692460,   # CScreenWorld::DisplayText (compared)
        'dt_ours': ('map',
                    '?DisplayText@CScreenWorld@@QAEPAU__POSITION@@'
                    'ABVCString@@0HE@Z'),
        # exe-only VC6 temp machinery (waiver 2)
        'opeq_orig': 0x7FCC88,   # CString::operator=(LPCSTR)
        'sdtor_orig': 0x7FCC1A,  # CString::~CString
        # exe-only CResRef::GetResRef (waiver 4)
        'gres_orig': 0x78AA20,
        'chitin_orig': 0x8CF6DC,  # g_pBaldurChitin (g2 seam)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # ours-only CRT imports behind the line temp (waiver 3)
        'malloc_ours': ('import', 'malloc'),
        'memcpy_ours': ('import', 'memcpy'),
        'free_ours': ('import', 'free'),
        # exe IAT insurance (Interlocked*/lstrlenA live inside the
        # stubbed CString helpers; bound so a stray call cannot wild-jump)
        'iat_lstrlen': 0x84713C,
        'iat_inc': 0x847138,
        'iat_dec': 0x847140,
    },
    'returns': 'void',
}

# exe literals (listing above); ours' live offsets coincide (verified in
# build -- the plants below use these shared values and assert ours-side
# via layout.nested_offset).
OFF_AREA = 0x40        # m_header.m_areaType word
OFF_RAIN = 0x42        # m_rainProbability word
OFF_SNOW = 0x44
OFF_FOG = 0x46
OFF_LIGHTNING = 0x48
OFF_HEAD = 0x1D4       # m_entryPoints.m_pNodeHead
EP_X = 0x20            # CAreaFileCharacterEntryPoint::m_startX word
EP_Y = 0x22            # m_startY word
EXE_CHITIN_WORLD = 0x1C88   # CBaldurChitin::m_pEngineWorld (0x46f94f)

THIS_SIZE = 0x800

DEFAULT = dict(echo=1, area=0, rain=75, snow=50, fog=25, lightning=10,
               entries=0, null1=0, x1=100, y1=200, x2=300, y2=400)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STACK_LO, Machine, blk_alloc
    pack = struct.pack
    inp = {**DEFAULT, **inp}

    BLK_PTR[0] = BLK_LO
    if side != 'orig':
        import layout
        pdb = Path(ctx['pdb'])
        # Delta 4: the shared offsets must stay live-verified, never
        # trusted from the exe constants above.
        assert layout.nested_offset(pdb, 'CGameArea',
                                    ('m_header', 'm_areaType')) == OFF_AREA
        assert layout.nested_offset(
            pdb, 'CGameArea', ('m_header', 'm_rainProbability')) == OFF_RAIN
        assert layout.nested_offset(
            pdb, 'CGameArea', ('m_header', 'm_snowProbability')) == OFF_SNOW
        assert layout.nested_offset(
            pdb, 'CGameArea', ('m_header', 'm_fogProbability')) == OFF_FOG
        assert layout.nested_offset(
            pdb, 'CGameArea',
            ('m_header', 'm_lightningProbability')) == OFF_LIGHTNING
        assert layout.nested_offset(pdb, 'CGameArea',
                                    ('m_entryPoints', 'm_pNodeHead')) == OFF_HEAD
        ep = layout.our_offsets(pdb, 'CAreaFileCharacterEntryPoint')
        assert ep['m_startX'][0] == EP_X and ep['m_startY'][0] == EP_Y
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        assert ch['m_pEngineWorld'][0] == EXE_CHITIN_WORLD

    this = blk_alloc(THIS_SIZE)
    msg = blk_alloc(4)          # const CString& message {m_pchData}
    msgdata = blk_alloc(0x20)
    echo_cell = blk_alloc(4)
    # ours' malloc stand-in (waiver 3): low stack region -- frames grow
    # down from ESP0 = STACK_LO+0xFF000, so +0x1000 is untouched; the
    # ctor's CStringData stores there are dropped by the write filter
    scratch = STACK_LO + 0x1000
    n0 = blk_alloc(0xC)         # node {next, prev, data}
    n1 = blk_alloc(0xC)
    d0 = blk_alloc(0x38)        # entry-point blob: name[32] at 0, x/y at 0x20
    d1 = blk_alloc(0x38)

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('msg', msg, 4, 'ref'), ('echo', echo_cell, 4, 'val')])

    w = m.uc.mem_write
    # msg CString -- shared MFC shape on both sides (compat/mfc_string.h
    # mirrors the exe's CStringData header at data-12).  Content is only
    # forwarded to stubbed helpers; never compared.
    w(msgdata, pack('<iii', -1, 8, 8))  # nRefs / nDataLength / nAllocLength
    w(msgdata + 12, b'TEST MSG\0')
    m.set_arg('msg', 0, pack('<I', msgdata + 12))
    # g2 seam: g_pBaldurChitin -> chitin blob -> m_pEngineWorld world
    # object (the DisplayText receiver).  Image reads, never compared.
    import g2
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    world = g2.aux_alloc(0x20)
    w(addrs['chitin_' + side], pack('<I', chitin))
    w(chitin + EXE_CHITIN_WORLD, pack('<I', world))
    w(echo_cell, pack('<I', inp['echo']))
    w(d0, bytes(0x38))
    w(d1, bytes(0x38))
    w(d0 + EP_X, pack('<HH', inp['x1'], inp['y1']))
    w(d1 + EP_X, pack('<HH', inp['x2'], inp['y2']))

    # list state: head -> n0 [ -> n1] -> NULL (delta 5: n0's data can be
    # NULL; the exe still advances past it and skips the echo).
    count = inp['entries']
    head = 0
    if count >= 1:
        head = n0
        nxt = n1 if count >= 2 else 0
        dat = 0 if inp['null1'] else d0
        w(n0, pack('<III', nxt, 0x9999000, dat))
    if count >= 2:
        w(n1, pack('<III', 0, 0x9999001, d1))

    w(this + OFF_AREA, pack('<H', inp['area']))
    w(this + OFF_RAIN, pack('<H', inp['rain']))
    w(this + OFF_SNOW, pack('<H', inp['snow']))
    w(this + OFF_FOG, pack('<H', inp['fog']))
    w(this + OFF_LIGHTNING, pack('<H', inp['lightning']))
    w(this + OFF_HEAD, pack('<I', head))

    # Delta 3: the compared callee.  Receiver + 4 args all masked --
    # count and order carry the contract.
    m.add_stub({'name': 'dt', 'kind': 'code', 'addr': addrs['dt_' + side],
                'conv': 'thiscall', 'nargs': 4, 'pop': 0x10,
                'arg_masks': [0, 0, 0, 0, 0], 'default': {'ret': 0}})
    # Delta 1: Format is inline_ok BOTH sides (exe thunk 0x7FAEE8 vs ours
    # FormatPrintf -- different arg layouts; the formatted strings are
    # stack temps that die in the next masked DisplayText).
    m.add_stub({'name': 'CString::Format', 'kind': 'code',
                'addr': addrs['fmt_orig'] if side == 'orig'
                else addrs['fmt_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 0,
                'inline_ok': True, 'default': {'ret': 0}})
    if side == 'orig':
        # Delta 2: VC6 temp machinery (no-write, inline_ok, records
        # dropped) + exe-only CResRef::GetResRef (buffer ptr via ecx).
        m.add_stub({'name': 'CString::operator=(LPCSTR)', 'kind': 'code',
                    'addr': addrs['opeq_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['sdtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CResRef::GetResRef', 'kind': 'code',
                    'addr': addrs['gres_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'ret': 'ecx'})
        # IAT insurance: lstrlenA/Interlocked* live inside the stubbed
        # CString helpers; a stray call must not wild-jump
        m.add_stub({'name': 'lstrlenA', 'kind': 'iat',
                    'addr': addrs['iat_lstrlen'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'InterlockedIncrement', 'kind': 'iat',
                    'addr': addrs['iat_inc'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 2}})
        m.add_stub({'name': 'InterlockedDecrement', 'kind': 'iat',
                    'addr': addrs['iat_dec'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 1}})
    else:
        # ours' CString temps allocate through the CRT (waiver 3):
        # malloc returns the low STACK-region scratch and the ctor's own
        # stores fill it (dropped by the write filter); memcpy/free are
        # no-ops.  Plain stubs -- bump_new/copy would RECORD heap writes
        # the allocation-free exe can't match.
        m.add_stub({'name': 'malloc', 'kind': 'iat',
                    'addr': addrs['malloc_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': scratch}})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


SETS = {
    # echo clear: zero DisplayText calls, straight to the exit.
    'echo-off': dict(echo=0, area=0x00),
    # all header bits set -> CITY arm; 12 echo lines, no entry points.
    'echo-all-caps': dict(echo=1, area=0x2F),
    # FOREST arm, two entry points -> 14 calls.
    'echo-forest-two': dict(echo=1, area=0x10, entries=2,
                            x1=100, y1=200, x2=300, y2=400),
    # delta 5 witness: first entry's data is NULL -- the exe skips it
    # (13 calls), ours errored on the deref before the fix.
    'echo-null-first': dict(echo=1, area=0x20, entries=2, null1=1,
                            x2=300, y2=400),
    # CITY arm, single entry -> 13 calls.
    'echo-city-one': dict(echo=1, area=0x08, entries=1, x1=7, y1=9),
}
