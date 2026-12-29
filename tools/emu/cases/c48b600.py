"""0x48B600 CGameDoor::FillOpenPoly -- differential emu case.

exe: thiscall, ret 0x10; this=CGameDoor; (pArea @+0x04 ret-slot at +0x00,
pVidMode, nSurface, dwColor on the stack).  Reads the viewport from
this->m_pArea (exe CInfinity embeds at area+0x4CC: nCurrentX 0x55C,
nCurrentY 0x560, rViewPort 0x514/0x518/0x51C/0x520; ours embeds at
+0x490: 0x520/0x524/0x4D8/0x4DC/0x4E0/0x4E4 -- identical inf-relative
values).  Walks field_6F2 (CArray<CRect*>), intersects each rect with
the viewport, and on a non-empty intersection runs the FX pipeline
FXPrep -> FXLock -> CVidInf::FXRender -> FXUnlock -> FXBltFrom with the
CVidPoly built from field_706/m_nOpenPolygon.

Compared surface: the exe's IntersectRect/OffsetRect go through the IAT
to stubs with the real API's semantics (one-sided, ours inlines the
compat shims in compat/win_types.h): IntersectRect is scripted per
element with the intersection it must write, OffsetRect really adds
(dx, dy) to left/right and top/bottom.  The FX pipeline stubs
(FXPrep -> FXLock -> CVidInf::FXRender -> FXUnlock -> FXBltFrom) record
every CRect*/CPoint* argument BY CONTENT and the value args as ints
(flags 0x80 = FXPREP_COPYFROMBACK, read by the exe from its static
0x851934; nSurface; dwColor; the 0x10 flag; FALSE; ptPos.x/.y;
ptReference 0/0; trailing 0) -- so ours' inline intersect/offset
arithmetic is checked through what the callees receive, round after
round.  The FXPrep/FXLock/FXUnlock returns come from the set (a
constant, or a list consumed one entry per call).  SetPoly compares the
field_706 data pointer ('sent:shadow' both sides) and the
m_nOpenPolygon count.

Driven: the loop's second round after a round that skipped the pipeline
(off-screen, NULL element, inverted, zero-height or zero-width
intersection), a callee failing only in the second round, negative and
zero viewport origins, a scroll position apart from rViewPort's origin,
m_nSize 0 / negative / past the array (the exe reads the element pointer
and skips on NULL, 0x48b6df), m_nOpenPolygon 0 and 0xFFFF (the exe
zero-extends the WORD, 0x48b6af), and UTIL_ASSERT: pVidMode == NULL ends
both runs in UtilAssert (exe 0x48b647, line 2204, condition
"pInfinity != NULL && pVidMode != NULL"; ours' line number and file
name are its own build's and are masked).  Note the exe's first check
compares the ADDRESS pArea+0x4CC with 0 (0x48b620 lea / 0x48b628 cmp),
which can never be NULL -- only pVidMode is really tested; ours'
pInfinity = pArea->GetInfinity() is never NULL either, same behaviour.

Not driven: pArea == NULL.  The exe reads [pArea+0x4CC] through the
NULL pointer (0x48b652) and would fault; ours does not copy that.
Not compared: the stack CVidPoly's own bytes (stack lane) and the
bodies of the FX callees.  The only block never reached is 0x48b64c,
the `add esp,0x10` behind the never-returning UtilAssert.
Compiler-traffic asymmetries, excluded inline_ok:
exe calls ??1CVidPoly@@QAE@XZ (0x799CA0) at the epilogue while ours'
implicit CVidPoly dtor is trivial/inlined; ours calls the
CGameArea::GetInfinity accessor while the exe inlines +0x4CC.
"""

CASE = {
    'name': 'CGameDoor::FillOpenPoly',
    'short': 'FillOpenPoly',
    'exe': 0x48B600,
    'ours': ('map', '?FillOpenPoly@CGameDoor@@UAEXPAVCGameArea@@PAVCVidMode@@HI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameDoor',
    'this_size': 0x800,
    'members': ('m_pArea', 'field_6F2', 'field_706', 'm_nOpenPolygon'),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'fxprep_orig': 0x5CE130,
        'fxprep_ours': ('map', '?FXPrep@CInfinity@@QAEHAAVCRect@@IHABVCPoint@@1@Z'),
        'fxlock_orig': 0x5CE1F0,
        'fxlock_ours': ('map', '?FXLock@CInfinity@@QAEHAAVCRect@@I@Z'),
        'fxunl_orig': 0x5CE930,
        'fxunl_ours': ('map', '?FXUnlock@CInfinity@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
        'fxbft_orig': 0x5CE0A0,
        'fxbft_ours': ('map', '?FXBltFrom@CInfinity@@QAEHHAAVCRect@@HHHHI@Z'),
        'fxrdr_orig': 0x79D680,
        'fxrdr_ours': ('map', '?FXRender@CVidInf@@QAEHPAVCVidPoly@@ABVCRect@@IIABVCPoint@@H@Z'),
        'cvctor_orig': 0x7C0DB0,
        'cvctor_ours': ('map', '??0CVidPoly@@QAE@XZ'),
        'cvsetp_orig': 0x7C18B0,
        'cvsetp_ours': ('map', '?SetPoly@CVidPoly@@QAEXPAGG@Z'),
        # exe-only epilogue dtor call (ours' implicit dtor inlines away)
        'dtor_orig': 0x799CA0,
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        # ours-only accessor (exe inlines +0x4CC)
        'ginf_ours': ('map', '?GetInfinity@CGameArea@@QAEPAVCInfinity@@XZ'),
        # exe IAT slots; ours uses the compat inline shims
        # (compat/win_types.h:374 OffsetRect, :392 IntersectRect -- same
        # semantics as the real APIs: empty -> {0,0,0,0}+FALSE)
        'ixrct_orig': 0x8474D0,
        'offrct_orig': 0x8474C8,
    },
}

# exe viewport over this fixture: left 20, top 30, right 220, bottom 190
_VIEW = (20, 30, 220, 190)
_RECT1 = (40, 50, 200, 150)
_RECT2 = (100, 20, 300, 100)
_RECT_FAR = (1000, 1000, 1100, 1100)


def _ix(r, view=None):
    """What user32!IntersectRect really returns/writes for r vs the viewport."""
    if r is None:
        return None
    view = view or _VIEW
    l = max(r[0], view[0])
    t = max(r[1], view[1])
    rt = min(r[2], view[2])
    b = min(r[3], view[3])
    if rt <= l or b <= t:
        return (0, (0, 0, 0, 0))
    return (1, (l, t, rt, b))


def _iv(v):
    """A stack word as the signed int the callee's prototype declares."""
    return 'i:%d' % (v - 0x100000000 if v & 0x80000000 else v)


def _rc(m, addr):
    """The four LONGs of the CRect a compared pointer argument points to.

    The rects and points FillOpenPoly hands to the FX pipeline are stack
    locals, so their addresses only ever compare as 'STACK*' and their
    bytes drop out with the stack lane: the intersection, the clip copy,
    the (-left, -top) offset and the reference point would never be
    checked.  Reading them here puts ours' inline IntersectRect/OffsetRect
    arithmetic against the scripted API results."""
    import struct
    return 'rc:' + ','.join(str(v) for v in struct.unpack('<4i', m.uc.mem_read(addr, 16)))


def _pt(m, addr):
    import struct
    return 'pt:' + ','.join(str(v) for v in struct.unpack('<2i', m.uc.mem_read(addr, 8)))


def _s(v):
    return v - 0x100000000 if v & 0x80000000 else v


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, SENT, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    area = blk_alloc(0x900)
    vmode = blk_alloc(0x40)
    rects = blk_alloc(0x40)
    nsurf = blk_alloc(4)
    dcolor = blk_alloc(4)
    # a set that pins pVidMode itself ('vmode': 0 -> UTIL_ASSERT) passes the
    # word by value instead of the fixture block's address
    vkind = ('val', 4) if 'vmode' in inp else ('ref', 0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pArea', area, 0x900, 'ref'),
                 ('vmode', vmode, vkind[1], vkind[0]),
                 ('nsurf', nsurf, 4, 'val'),
                 ('dcolor', dcolor, 4, 'val')])
    m.set_arg('nsurf', 0, p('<i', inp.get('nsurf', 1)))
    m.set_arg('dcolor', 0, p('<I', inp.get('dcolor', 0xFF00FF00) & 0xFFFFFFFF))
    if 'vmode' in inp:
        m.set_arg('vmode', 0, p('<I', inp['vmode']))

    # the viewport the area's CInfinity reports: (nCurrentX, nCurrentY,
    # rViewPort.left, top, right, bottom).  'view' = (left, top, right,
    # bottom) with the scroll position on the rect's origin; 'view6' pins
    # all six words (scroll position apart from the rect's origin).
    view = inp.get('view', _VIEW)
    vals = inp.get('view6', (view[0], view[1], view[0], view[1], view[2], view[3]))
    # what the function builds: (X, Y, rViewPort.Width() + X, Height() + Y)
    vp = (vals[0], vals[1], vals[4] - vals[2] + vals[0], vals[5] - vals[3] + vals[1])

    # CGameArea fixture - identical VALUES, per-side offsets (exe embeds
    # CInfinity at +0x4CC, ours at +0x490).
    if side == 'orig':
        for off, v in zip((0x55C, 0x560, 0x514, 0x518, 0x51C, 0x520), vals):
            m.set_arg('pArea', off, p('<i', v))
    else:
        for off, v in zip((0x520, 0x524, 0x4D8, 0x4DC, 0x4E0, 0x4E4), vals):
            m.set_arg('pArea', off, p('<i', v))

    # CGameDoor fixture.
    off = ctx['off'][side]
    m.set_this(off['m_pArea'], p('<I', area))
    m.set_this(off['m_nOpenPolygon'], p('<H', inp['npoly']))
    m.set_this(off['field_706'], p('<I', SENT['shadow']))
    rl = list(inp['rects'])
    cnt = len(rl)
    f = off['field_6F2']
    # Both sides share the exe's MFC CArray<CRect*> shape now that ours'
    # CArray was laid out to match (compat/mfc_array.h): {vptr, m_pData @+4,
    # m_nSize @+8, m_nMaxSize @+0xc, m_nGrowBy}. m_nSize is a COUNT on both.
    # A set may pin m_nSize itself ('count': the loop bound GetSize()
    # returns; 0 or negative must skip the walk on both sides).
    m.set_this(f + 4, p('<I', rects))
    m.set_this(f + 8, p('<i', inp.get('count', cnt)))
    m.set_this(f + 0xC, p('<I', cnt))
    # the rect-pointer array is fixture memory behind field_6F2, NOT a
    # call argument -- write it directly (set_arg only knows arg blocks)
    for i in range(cnt):
        if rl[i] is not None:
            m.uc.mem_write(rects + 4 * i, p('<I', rects + 0x10 + 16 * i))
            m.uc.mem_write(rects + 0x10 + 16 * i, p('<iiii', *rl[i]))

    # Scripted IntersectRect: per-call return + out-rect writes for this
    # set's fixture (the stub cannot compute from memory).
    ix = [v for v in (_ix(r, vp) for r in rl) if v is not None]

    # FX pipeline stubs: this masked; the value args (flags 0x80, nSurface,
    # dwColor, 0x10, FALSE, ptPos.x/.y, ptReference 0/0, trailing 0) as
    # signed ints; every CRect*/CPoint* argument by CONTENT (_rc/_pt).
    # The returns come from the set -- a constant, or a list consumed one
    # entry per call so the second loop round can take the other arm.
    steps = {}
    for k in ('fxprep', 'fxlock', 'fxunlock'):
        if isinstance(inp[k], (list, tuple)):
            steps[k] = (list(inp[k]), inp[k][-1])
        else:
            steps[k] = (None, inp[k])

    def nxt(key):
        s, last = steps[key]
        return s.pop(0) if s else last

    def ret_tok(r):
        return 'ret:' + _iv(r)

    def fxprep(mm, raw):
        r = nxt('fxprep')
        return r, [mm._norm(0), _rc(mm, raw[1]), _iv(raw[2]), _iv(raw[3]),
                   _pt(mm, raw[4]), _pt(mm, raw[5]), ret_tok(r)]

    def fxlock(mm, raw):
        r = nxt('fxlock')
        return r, [mm._norm(0), _rc(mm, raw[1]), _iv(raw[2]), ret_tok(r)]

    def fxunl(mm, raw):
        r = nxt('fxunlock')
        return r, [mm._norm(0), _iv(raw[1]), mm._norm(raw[2]), _pt(mm, raw[3]),
                   ret_tok(r)]

    def fxrdr(mm, raw):
        return 1, [mm._norm(0), mm._norm(raw[1]), _rc(mm, raw[2]),
                   'u:0x%08x' % (raw[3] & 0xFFFFFFFF), _iv(raw[4]), _pt(mm, raw[5]),
                   _iv(raw[6]), 'ret:1']

    def fxbft(mm, raw):
        return 0, [mm._norm(0), _iv(raw[1]), _rc(mm, raw[2]), _iv(raw[3]),
                   _iv(raw[4]), _iv(raw[5]), _iv(raw[6]), _iv(raw[7]), 'ret:0']

    m.add_stub({'name': 'CInfinity::FXPrep', 'kind': 'code',
                'addr': addrs['fxprep_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 0x14, 'action': fxprep})
    m.add_stub({'name': 'CInfinity::FXLock', 'kind': 'code',
                'addr': addrs['fxlock_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': fxlock})
    m.add_stub({'name': 'CInfinity::FXUnlock', 'kind': 'code',
                'addr': addrs['fxunl_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 0xc, 'action': fxunl})
    m.add_stub({'name': 'CVidInf::FXRender', 'kind': 'code',
                'addr': addrs['fxrdr_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 0x18, 'action': fxrdr})
    m.add_stub({'name': 'CInfinity::FXBltFrom', 'kind': 'code',
                'addr': addrs['fxbft_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 0x1c, 'action': fxbft})
    m.add_stub({'name': 'CVidPoly::CVidPoly', 'kind': 'code',
                'addr': addrs['cvctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'ret': 'ecx'})
    m.add_stub({'name': 'CVidPoly::SetPoly', 'kind': 'code',
                'addr': addrs['cvsetp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [0] + [None] * 2,
                'default': {'ret': 0}})
    # UTIL_ASSERT(pInfinity != NULL && pVidMode != NULL): both sides end the
    # run in the assertion (exe UtilAssert 0x780C00 never returns).  The
    # condition text and the NULL message compare; line (exe 2204, ours'
    # own source line) and file name are each build's provenance and are
    # masked, as in every assert-firing case.
    m.add_stub({'name': 'UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0x10, 'noreturn': True,
                'arg_cstr': [False, False, True, False], 'arg_masks': [0, 0, None, 0]})
    if side == 'orig':
        # exe calls the rect APIs through the IAT; ours inlines the
        # compat shims -- feed the exe the exact API semantics and
        # exclude the call (ours' inline cmov arithmetic must then
        # produce the same pipeline through the compared FX args)
        m.add_stub({'name': 'IntersectRect', 'kind': 'iat',
                    'addr': addrs['ixrct_orig'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0xc,
                    'arg_masks': [None] * 3, 'inline_ok': True,
                    'rets': [v[0] for v in ix],
                    'rets_writes': [[(0, list(v[1]))] for v in ix]})
        def offrct(mm, raw):
            # what user32!OffsetRect does: left and right += dx, top and
            # bottom += dy (the caller pushes -left, -top), returns TRUE
            dx, dy = _s(raw[1]), _s(raw[2])
            l, t, r, b = struct.unpack('<4i', mm.uc.mem_read(raw[0], 16))
            mm.uc.mem_write(raw[0], p('<4i', l + dx, t + dy, r + dx, b + dy))
            return 1, None

        m.add_stub({'name': 'OffsetRect', 'kind': 'iat',
                    'addr': addrs['offrct_orig'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0xc,
                    'arg_masks': [None] * 3, 'inline_ok': True,
                    'action': offrct})
        # exe calls the CVidPoly dtor out of line; ours' implicit dtor
        # is trivial -- exclude the call, its stack writes drop anyway
        m.add_stub({'name': 'CVidPoly::~CVidPoly', 'kind': 'code',
                    'addr': addrs['dtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True})
    else:
        # ours goes through the accessor; exe inlines area+0x4CC
        m.add_stub({'name': 'CGameArea::GetInfinity', 'kind': 'code',
                    'addr': addrs['ginf_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': area + 0x490},
                    'inline_ok': True})
    return m


SETS = {
    'A-empty': dict(rects=[], npoly=3, fxprep=1, fxlock=1, fxunlock=1),
    'B-null-first': dict(rects=[None, _RECT1], npoly=3,
                         fxprep=1, fxlock=1, fxunlock=1),
    'C-offscreen': dict(rects=[_RECT_FAR], npoly=3,
                        fxprep=1, fxlock=1, fxunlock=1),
    'D-fxprep-false': dict(rects=[_RECT1], npoly=3,
                           fxprep=0, fxlock=1, fxunlock=1),
    'E-fxlock-false': dict(rects=[_RECT1], npoly=3,
                           fxprep=1, fxlock=0, fxunlock=1),
    'F-fxunlock-false': dict(rects=[_RECT1], npoly=3,
                             fxprep=1, fxlock=1, fxunlock=0),
    'G-happy': dict(rects=[_RECT1], npoly=3,
                    fxprep=1, fxlock=1, fxunlock=1),
    'H-two-good': dict(rects=[_RECT1, _RECT2], npoly=3,
                       fxprep=1, fxlock=1, fxunlock=1),
    # --- the second round after a round that skipped the pipeline
    'I-offscreen-then-good': dict(rects=[_RECT_FAR, _RECT1, _RECT2], npoly=3,
                                  fxprep=1, fxlock=1, fxunlock=1),
    'J-inverted-then-good': dict(rects=[(200, 150, 40, 50), _RECT1], npoly=3,
                                 fxprep=1, fxlock=1, fxunlock=1),
    'K-thin-then-good': dict(rects=[(-10, 35, 30, 30), (220, 30, 300, 190),
                                   (219, 189, 400, 400), (21, 31, 21, 31),
                                   _RECT2], npoly=3,
                             fxprep=1, fxlock=1, fxunlock=1),
    'L-mixed-five': dict(rects=[None, _RECT_FAR, _RECT2, None, _RECT1], npoly=7,
                         fxprep=[0, 1], fxlock=[1, 0], fxunlock=[1, 0, 1]),
    # --- a callee fails only in the second round
    'M-prep-fails-second': dict(rects=[_RECT1, _RECT2], npoly=3,
                                fxprep=[1, 0], fxlock=1, fxunlock=1),
    'N-lock-fails-second': dict(rects=[_RECT1, _RECT2], npoly=3,
                                fxprep=1, fxlock=[1, 0], fxunlock=1),
    'O-unlock-fails-second': dict(rects=[_RECT1, _RECT2], npoly=3,
                                  fxprep=1, fxlock=1, fxunlock=[1, 0]),
    'P-all-skip': dict(rects=[None, _RECT_FAR, (200, 150, 40, 50), None], npoly=3,
                       fxprep=1, fxlock=1, fxunlock=1),
    # --- the rect arithmetic itself: negative and zero coordinates
    'Q-negative-view': dict(view=(-50, -50, 50, 50),
                            rects=[(-30, -30, 70, 70), (-70, -70, -60, -60),
                                   (-50, -50, 50, 50), (-10, -10, 0, 0)],
                            npoly=3, fxprep=1, fxlock=1, fxunlock=1),
    'R-zero-origin': dict(view=(0, 0, 100, 100),
                          rects=[(0, 0, 40, 40), (5, 6, 7, 8), (-9, -9, 1, 1)],
                          npoly=3, fxprep=1, fxlock=1, fxunlock=1),
    'S-scrolled': dict(view6=(300, 400, 280, 380, 640, 480),
                       rects=[(280, 380, 640, 480), (295, 399, 645, 485),
                              (100, 100, 299, 880), (100, 100, 301, 880)],
                       npoly=3, fxprep=1, fxlock=1, fxunlock=1),
    'T-large-neg': dict(view=(-30000, -20000, 30000, 20000),
                        rects=[(-29000, -19000, -28000, -18000)], npoly=3,
                        fxprep=1, fxlock=1, fxunlock=1),
    # --- loop bound, arguments
    'U-count-zero': dict(rects=[_RECT1], count=0, npoly=3,
                         fxprep=1, fxlock=1, fxunlock=1),
    'V-count-negative': dict(rects=[_RECT1], count=-1, npoly=3,
                             fxprep=1, fxlock=1, fxunlock=1),
    'W-count-past-array': dict(rects=[_RECT1], count=3, npoly=3,
                               fxprep=1, fxlock=1, fxunlock=1),
    'X-npoly-none': dict(rects=[_RECT1], npoly=0, fxprep=1, fxlock=1, fxunlock=1),
    'Y-npoly-max': dict(rects=[_RECT1], npoly=0xFFFF, fxprep=1, fxlock=1, fxunlock=1),
    'Z-nsurf-neg-color-max': dict(rects=[_RECT1], npoly=3, nsurf=-1, dcolor=-1,
                                  fxprep=1, fxlock=1, fxunlock=1),
    'AA-prep-high-bit': dict(rects=[_RECT1, _RECT2], npoly=3, nsurf=0, dcolor=0,
                             fxprep=[0x100, -1], fxlock=0x8000, fxunlock=-1),
    # --- UTIL_ASSERT: pVidMode == NULL
    'AB-vmode-null': dict(rects=[_RECT1], npoly=3, vmode=0,
                          fxprep=1, fxlock=1, fxunlock=1),
}
