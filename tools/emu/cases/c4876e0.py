"""0x4876E0 CGameDoor::DebugDump(const CString& message, BOOLEAN bEchoToScreen).

Differential contract: the 14 CScreenWorld::DisplayText calls (recorded,
compared: world `this`, lMarker -1, bMoveToTop FALSE; sName/sText
pointers masked -- exe builds them as stack temps, ours passes the msg
arg block / stack temps) and the write-seq/final-state lanes.  The
echo gate is driven both ways (echo_false: 0 calls both sides -- exe
0x487712 reads the echo byte and jumps to the epilogue 0x487be5; ours
wraps everything in if (bEchoToScreen)) and every flag arm across the
sets (locked 0x2, reset-trap 0x4, trapped/detected words, difficulties).

FINDING (fixed in this commit, src/CGameDoor.cpp): the exe prints a
"Reset Trap: %s" line (test byte [esi+0x5c4]&4 at 0x487a2a, format
0x8a8810, DisplayText 0x487a77) that our port lacked.  Our side emitted
11 Format calls vs exe 12; the flags-0x4 set ('reset_trap_flag_0x4') is
its regression set.

Waivers (calls_eq-excluded or masked, by construction):
1. The 12 CString::Format calls are inline_ok on BOTH sides (c5a69b0
   precedent): the exe's 0x7faee8 is a cdecl variadic thunk (prologue
   mov ecx,[esp+4]; lea eax,[esp+0xc] = &varargs; push va_list; push
   fmt; call 0x7fab9b) whose arg layout differs from ours' thiscall
   FormatPrintf -- the arm is carried by the compared DisplayText count
   (14 both sides; a missing Format line is a missing DisplayText line).
2. VC6 hoists the per-line "" temps into function-scope slots defaulted
   from the [0x8c1758] empty singleton, assigned per site via
   CString::operator=(LPCSTR) 0x7fcc88 and torn down by ~CString
   0x7fcc1a (both exe-only, inline_ok, no-write); ours re-ctors a fresh
   CString("") per site (MSVC2022) which runs harmlessly on the shared
   EmptyData singleton.  CString internal mechanics -- compat layer.
3. ours' line-1 temp CString("DEBUG DUMP: CGameDoor") allocates through
   the CRT (std::malloc/std::memcpy/std::free in compat/mfc_string.cpp);
   the exe builds the same text by operator= from .rdata with no
   allocation.  ours' IAT slots are bound to no-op stubs; malloc returns
   a low STACK-region scratch buffer (frames grow down from ESP0 =
   STACK_LO+0xFF000, so +0x1000 is untouched) -- the ctor's CStringData
   stores land in the stack region and are dropped by the write filter;
   harness allocation, not ours.
4. exe-only CResRef::GetResRef 0x78aa20 inline_ok ret-by-ecx (ours'
   conversion may inline; its buffer pointer is consumed by the masked
   Format vararg anyway).
5. Layout drift: our CGameDoor layout differs from the exe's (e.g.
   m_dwFlags 0x61c vs 0x5c4) -- fields planted per side from
   ctx['off'] (exe header comments are listing-verified against
   4876e0.asm); area m_resRef +0x1f0 and chitin m_pEngineWorld +0x1c88
   match on both sides.

No CList traffic (free-pool HARD RULE not implicated).  No undriven
arms: both echo-gate arms and every flag arm are covered by the sets.
"""

CASE = {
    'name': 'CGameDoor::DebugDump',
    'short': 'DebugDump',
    'exe': 0x4876E0,
    'ours': ('map', '?DebugDump@CGameDoor@@UAEXABVCString@@E@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameDoor',
    'this_size': 0x800,
    'members': ('m_pos', 'm_pArea', 'm_dwFlags', 'm_lockDifficulty',
                'm_keyType', 'm_trapActivated', 'm_trapDetected',
                'm_trapDetectionDifficulty', 'm_trapDisarmingDifficulty',
                'm_scriptRes', 'm_posXTrapOrigin', 'm_posYTrapOrigin'),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'fmt_orig': 0x7FAEE8,
        'fmt_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
        'dt_orig': 0x692460,
        'dt_ours': ('map',
                    '?DisplayText@CScreenWorld@@QAEPAU__POSITION@@'
                    'ABVCString@@0HE@Z'),
        # exe-only VC6 temp machinery (waiver 2)
        'opeq_orig': 0x7FCC88,
        'sdtor_orig': 0x7FCC1A,
        # exe-only CResRef::GetResRef (waiver 4)
        'gres_orig': 0x78AA20,
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # ours-only CRT imports behind the line-1 temp (waiver 3)
        'malloc_ours': ('import', 'malloc'),
        'memcpy_ours': ('import', 'memcpy'),
        'free_ours': ('import', 'free'),
        # exe IAT insurance (Interlocked*/lstrlenA live inside the
        # stubbed CString helpers; bound so a stray call cannot wild-jump)
        'iat_lstrlen': 0x84713C,
        'iat_inc': 0x847138,
        'iat_dec': 0x847140,
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, STACK_LO, Machine, blk_alloc
    from layout import our_offsets

    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    area = blk_alloc(0x900)
    world = blk_alloc(0x100)
    chitin = blk_alloc(0x2000)
    msg = blk_alloc(4)
    msgdata = blk_alloc(0x20)
    echo = blk_alloc(4)
    # ours' malloc stand-in (waiver 3): low stack region -- frames grow
    # down from ESP0 = STACK_LO+0xFF000, so +0x1000 is untouched; the
    # ctor's CStringData stores there are dropped by the write filter
    scratch = STACK_LO + 0x1000

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('msg', msg, 4, 'ref'), ('echo', echo, 4, 'val')])
    w = m.uc.mem_write

    # msg CString -- shared MFC shape on both sides (compat/mfc_string.h
    # mirrors the exe's CStringData header at data-12).
    w(msgdata, p('<iii', -1, 8, 8))    # nRefs / nDataLength / nAllocLength
    w(msgdata + 12, b'TEST MSG\0')
    m.set_arg('msg', 0, p('<I', msgdata + 12))
    m.set_arg('echo', 0, p('<I', inp['echo']))

    # CGameDoor fixture -- identical VALUES, per-side offsets (waiver 5).
    off = ctx['off'][side]
    m.set_this(off['m_pos'], p('<ii', inp['pos_x'], inp['pos_y']))
    m.set_this(off['m_pArea'], p('<I', area))
    m.set_this(off['m_dwFlags'], p('<I', inp['flags']))
    m.set_this(off['m_lockDifficulty'], p('<I', inp['lockdiff']))
    m.set_this(off['m_trapDetectionDifficulty'], p('<H', inp['tdiff']))
    m.set_this(off['m_trapDisarmingDifficulty'], p('<H', inp['rdiff']))
    m.set_this(off['m_trapActivated'], p('<H', inp['trapA']))
    m.set_this(off['m_trapDetected'], p('<H', inp['trapD']))
    m.set_this(off['m_posXTrapOrigin'], p('<H', inp['ox']))
    m.set_this(off['m_posYTrapOrigin'], p('<H', inp['oy']))
    m.set_this(off['m_keyType'], b'KEY00001')      # %.*s reads exactly 8
    m.set_this(off['m_scriptRes'], b'SCR00001')    # bytes; no terminator

    # CGameArea fixture: m_resRef "AR1000" (exe 0x4877bc lea ecx,[eax+0x1f0]
    # in 4876e0.asm; ours from the build PDB).  CBaldurChitin::m_pEngineWorld
    # -> the CScreenWorld both sides deref (exe 0x1c88 literal; ours PDB).
    pdb = Path(ctx['pdb'])
    if side == 'orig':
        area_ref = 0x1F0
        ew_off = 0x1C88
    else:
        area_ref = our_offsets(pdb, 'CGameArea')['m_resRef'][0]
        ew_off = our_offsets(pdb, 'CBaldurChitin')['m_pEngineWorld'][0]
    w(area + area_ref, b'AR1000\0\0')
    w(chitin + ew_off, p('<I', world))
    # g_pBaldurChitin -- image global both sides
    w(addrs['chitin_orig'] if side == 'orig' else addrs['chitin_ours'],
      p('<I', chitin))

    # The compared contract: 14 DisplayText per side (world `this` and the
    # -1/FALSE markers compared; sName/sText pointers masked).  Format is
    # inline_ok both sides (waiver 1 -- exe thunk vs thiscall arg layouts).
    m.add_stub({'name': 'CString::Format', 'kind': 'code',
                'addr': addrs['fmt_orig'] if side == 'orig'
                else addrs['fmt_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 0,
                'inline_ok': True, 'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenWorld::DisplayText', 'kind': 'code',
                'addr': addrs['dt_orig'] if side == 'orig'
                else addrs['dt_ours'],
                'conv': 'thiscall', 'nargs': 4, 'pop': 0x10,
                'arg_masks': [None, 0, 0, None, None],
                'default': {'ret': 0}})
    if side == 'orig':
        # VC6 temp machinery (waiver 2): no-write, inline_ok, records dropped
        m.add_stub({'name': 'CString::operator=(LPCSTR)', 'kind': 'code',
                    'addr': addrs['opeq_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['sdtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        # exe-only CResRef::GetResRef (waiver 4): buffer ptr via ecx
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
        # ours' line-1 temp allocates through the CRT (waiver 3): return
        # the low STACK-region scratch and let the ctor's own stores fill
        # it (dropped by the write filter); memcpy/free are no-ops.  Plain
        # stubs -- bump_new/copy would RECORD heap writes the
        # allocation-free exe can't match.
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
    'echo_true': dict(pos_x=0x111, pos_y=0x222, flags=0, lockdiff=55,
                      tdiff=40, rdiff=45, trapA=0, trapD=0, ox=0x33,
                      oy=0x44, echo=1),
    'echo_false': dict(pos_x=0x111, pos_y=0x222, flags=0, lockdiff=55,
                       tdiff=40, rdiff=45, trapA=0, trapD=0, ox=0x33,
                       oy=0x44, echo=0),
    'locked': dict(pos_x=0x111, pos_y=0x222, flags=0x2, lockdiff=55,
                   tdiff=40, rdiff=45, trapA=0, trapD=0, ox=0x33,
                   oy=0x44, echo=1),
    # FINDING regression: flags 0x4 arm (exe prints "Reset Trap: %s")
    'reset_trap_flag_0x4': dict(pos_x=0x111, pos_y=0x222, flags=0x4,
                                lockdiff=55, tdiff=40, rdiff=45, trapA=0,
                                trapD=0, ox=0x33, oy=0x44, echo=1),
    'trapped': dict(pos_x=0x111, pos_y=0x222, flags=0, lockdiff=55,
                    tdiff=40, rdiff=45, trapA=1, trapD=1, ox=0x33,
                    oy=0x44, echo=1),
    'all_trap_bits': dict(pos_x=0x111, pos_y=0x222, flags=0x6, lockdiff=55,
                          tdiff=87, rdiff=93, trapA=1, trapD=1, ox=0x33,
                          oy=0x44, echo=1),
}
