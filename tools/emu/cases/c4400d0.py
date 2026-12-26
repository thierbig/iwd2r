# 0x4400D0 CCacheStatus::CCacheStatus
#
# Ctor of the 0x1C1E-byte caching/progress-bar status block hanging off
# CChitin (exe layout: m_cCachingStatus at CChitin+0x1D52, one stride to
# m_cSwitchingCDStatus at +0x3970).  Both sides are pure implicit member
# construction plus eight scalar zero stores; no arg, returns this.
#
# exe 0x4400D0 (SEH cookie frame, eh-state byte [esp+0x18] per member):
#   - m_mosBorders[4] at +0x20 via eh vector ctor iterator 0x7e79d2
#     (elem 0xB4, count 4, ctor 0x7b0aa0 / dtor 0x7b0b20)
#   - 13 more CVidMosaic ctors 0x7b0aa0: m_mosBackground +0x2F0,
#     m_mosTravelArea +0x3A4, field_1358, m_mosProgressBarSkull +0x140C,
#     m_mosProgressBarSkullHighlighted +0x14C0,
#     m_mosProgressBarBackground +0x164E, ...Foreground +0x1702,
#     ...Cap +0x17B6, m_mosMinibarSkull +0x186A, ...SkullHighlighted
#     +0x191E, ...Background +0x19D2, ...Foreground +0x1A86,
#     ...ForegroundCap +0x1B3A
#   - 3 CVidFont ctors 0x792ca0: m_vidFont +0x458, m_initialsFont +0x958,
#     m_parchmentFont +0xE58
#   - 1 CVidCell ctor 0x7acd70: m_skullAnimating +0x1574
#   - CCriticalSection ctor 0x7e6c5e at m_critSect +0x1BEE, inlined
#     vtable store 0x848218 and `call [0x8472d4]` (InitializeCriticalSection
#     IAT) IN THE MAIN BODY
#   - eight dword zero stores: +4 m_nScreensDrawn, +8 m_bDemandedResources,
#     +C m_bTravelScreen, +0x10 m_nProgressBarCaption, +0x14
#     m_nParchmentCaption, +0x18 m_dwLastUpdateTickCount, +0x1C16
#     m_bActivateEngine, +0x1C1A m_bWaiting; returns this (mov eax,esi)
#   - field_0 +0 and field_1C0E[8] +0x1C0E are never written
#
# ours 0x4972A0: same field set via the implicit member ctors (CVidMosaic
# 0x8420B0 incl. the MSVCRT ??_L ehvec helper 0xb9c063 for the borders
# array, CVidFont 0x829FF0, CVidCell 0x81C400) + the compat-shim
# CCriticalSection ctor 0x497510 + its own eight scalar stores.
#
# Stubs (member construction, both sides, inline_ok -- c423210 waiver-1
# shape):
#   All four member-ctor families are stubbed no-op:
#   - CVidMosaic 0x7b0aa0 / CVidCell 0x7acd70 / CVidFont 0x792ca0 (the
#     font ctor calls the cell ctor as its base): each ends in 0x7aca60,
#     which reads the live video-mode globals (word [0x85e848] height,
#     [0x85e84e] width, byte [0x85e856] bpp), operator new(0x20000)s a
#     scratch buffer and rep-fills three width-scaled planes from those
#     globals -- environment a raw image does not carry.  ours' compiled
#     ctors do the same against their own video globals.
#   - CCriticalSection 0x7e6c5e: takes ONE stack arg (bInitiallyOwn,
#     pushed as edi=0 at 0x440220; thiscall-with-stack-args = callee pops)
#     and ends in InitializeCriticalSection -- a KERNEL32 import, not
#     present on a raw image (iat-stubbed no-op 0x8472d4, c438710
#     Enter/LeaveCriticalSection precedent); the call is inlined IN THIS
#     CTOR'S MAIN BODY at 0x44022d/0x440236.  ours' shim ctor is INLINED
#     too (no stubbable call): operator new(0x30) at 0x4973f5 + guarded
#     block fill + field_1BF2 store -- the Task-138c crit seam.  ours'
#     operator new returns NULL (inline_ok) so ours' own guard at
#     0x4973fd runs: no heap block, a 0 dword at +0x1BF2 vs the exe's
#     4 untouched padding bytes; the dirty set seeds that dword at 0.
#     Verdicts are EQUAL(state): the one extra ours zero-store breaks
#     write-seq equality only.
#   Stubs leave every member byte at its seeded value on both sides;
#   the exe's inlined vtable store 0x848218 never fires with the ctor
#   stubbed, and ehvec helpers 0x7e79d2 (exe) / ??_L 0xb9c063 (ours)
#   just call the stubbed element ctor 4x for the borders array.  The
#   row's own content -- construction order plus the eight scalar zero
#   stores -- still compares real: the 0xAA-poisoned set proves exactly
#   the eight offsets flip and field_0 +0 / field_1C0E[8] +0x1C0E stay
#   untouched.

CASE = {
    'name': 'CCacheStatus::CCacheStatus',
    'short': 'Ctor: 17 CVidMosaic + 3 CVidFont + CVidCell + crit, 8 zeros',
    'exe': 0x4400D0,
    'ours': ('map', '??0CCacheStatus@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1C1E,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'returns': 'u32',
    'vptr_norm': True,
    'extra': {
        'mos_ours': ('map', '??0CVidMosaic@@QAE@XZ'),
        'font_ours': ('map', '??0CVidFont@@QAE@XZ'),
        'cell_ours': ('map', '??0CVidCell@@QAE@XZ'),
        'crit_ctor_ours': ('map', '??0CCriticalSection@@QAE@XZ'),
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1C1E)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C1E, [])

    # member ctors: no-op both sides (see header waiver 1)
    if side == 'ours':
        for nm, key in (('CVidMosaic::CVidMosaic', 'mos_ours'),
                        ('CVidFont::CVidFont', 'font_ours'),
                        ('CVidCell::CVidCell', 'cell_ours'),
                        ('CCriticalSection::CCriticalSection',
                         'crit_ctor_ours')):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'arg_masks': [0], 'default': {'ret': 0},
                        'inline_ok': True})
    else:
        for nm, addr in (('CVidMosaic::CVidMosaic', 0x7B0AA0),
                         ('CVidFont::CVidFont', 0x792CA0),
                         ('CVidCell::CVidCell', 0x7ACD70)):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addr,
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'arg_masks': [0], 'default': {'ret': 0},
                        'inline_ok': True})
        # exe CCriticalSection ctor takes ONE stack arg (bInitiallyOwn,
        # pushed as edi=0 at 0x440220) and pops it itself -- thiscall with
        # stack args = callee pops.  nargs 0/pop 0 here leaves esp 4 low
        # and the epilogue's `add esp,0x10` lands the final `ret` on the
        # eh-state slot (dword 0x11 after the byte store) -> eip=0x11.
        # ours' shim ctor is the default-ctor mangle (XZ, no stack args).
        m.add_stub({'name': 'CCriticalSection::CCriticalSection',
                    'kind': 'code', 'addr': 0x7E6C5E, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'default': {'ret': 0}, 'inline_ok': True})
        # the main body's inlined InitializeCriticalSection IAT call
        m.add_stub({'name': 'InitializeCriticalSection', 'kind': 'iat',
                    'addr': 0x8472D4, 'conv': 'cdecl', 'nargs': 1,
                    'pop': 4, 'default': {'ret': 0}, 'inline_ok': True})

    if side == 'ours':
        # ours' compat-shim CCriticalSection ctor is INLINED into this ctor
        # (0x4973eb inline vtable 0xc4b6b4 -> push 0x30 -> call operator new
        # via ILT 0x408652 -> ??2@YAPAXI@Z, so there is no stubbable
        # crit-ctor call on ours).  The shim's new(0x30) + block fill
        # ([0]=0x102, [0x28]=-1) + field_1BF2 block-ptr store is
        # compiler/compat traffic on the Task-138c crit seam.  Returning
        # NULL drives ours' own compiled guard (test eax,eax / je at
        # 0x4973fd): the heap block stays untouched and ours stores a plain
        # 0 dword at +0x1BF2, where the exe has 4 padding bytes its code
        # never reads or writes.  No exe-side behavior is fabricated; the
        # one-sided call is inline-ok (ignored in calls_eq).
        m.add_stub({'name': 'operator_new', 'kind': 'code',
                    'addr': addrs['nw_ours'], 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'arg_masks': [None], 'default': {'ret': 0},
                    'inline_ok': True})
    else:
        # VC6 malloc walks heap metadata that does not exist on a raw image
        # (c423210 waiver 2); this ctor never calls operator new (runs4
        # calls orig=0), stub kept as insurance.
        m.add_stub({'name': 'operator_new', 'kind': 'code',
                    'addr': addrs['nw'], 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'arg_masks': [None], 'action': 'bump_new'})

    if inp.get('poison'):
        fill = bytes([inp['poison']]) * 0x1C1E
        # exe +0x1BF2 is 4 padding bytes its code never touches; ours' shim
        # stores its crit-block pointer (0 on the guard path) there.  Seed
        # that dword at 0 so the dirty set compares the row's own content
        # (ctor order + the eight scalar stores) instead of the shim
        # indirection (Task-138c seam).
        fill = fill[:0x1BF2] + b'\0\0\0\0' + fill[0x1BF6:]
        m.uc.mem_write(this, fill)
    return m


SETS = {
    'clean': {},
    'dirty': {'poison': 0xAA},
}
