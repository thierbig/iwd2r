"""0x7A1210 CVidFont::TextOut3d(sText, x, y, rClip, dwFlags, bDemanded)
(thiscall, ret 0x18) -- locks the registry critsec, draws one line of
text as textured GL quads through the font atlas.  Exe body
0x7A1210-0x7A15FE + TextOutEx3d tail 0x7A1601-0x7A1650:

- CSingleLock ctor 0x7e6cbb (&REGISTRY_CRITICAL_SECTION 0x8fb9a0,
  bInitialFlag=0 -> skips Lock); Is3dAccelerated INLINED as
  [[g_pChitin]+0x91c] test (early-out: Unlock wrapper 0x7a1291 + ret
  FALSE); Lock wrapper 0x7e6ce2 (push -1) -- ret 0 hits the cold
  UtilAssert 0x780c00 (line 861) and stops there (s15: Lock rets 0,
  both sides terminate at the assert; every other set Lock rets 1);
- m_posRegistryList [this+0x4f4] == 0 -> bTemporary=1 (CONTINUES);
  CheckIfLoaded runs in between and the caller reads the member AGAIN
  after it (0x7a12dd) -- the node comes from the position the callee
  left.  s8: a temporary font (NULL on entry) gets the position the
  callee planted and the tail store [this+0x4f4]=0 @0x7a15c5 clears
  it again; s9: entry position 'a', the callee plants 'b',
  RenderCharacters is given b's node;
- fork: m_bDoubleSize [this+0xd6] or CheckIfLoaded(bDemanded) != 3 ->
  TextOutEx3d 0x7a1bb0 (same 6 args), explicit Unlock 0x7a1628 +
  dtor-skip Unlock 0x7a1639, ret its eax;
- GL lane: glEnable(GL_TEXTURE_2D) -> CheckResults3d 0x7bea80 ->
  glPixelStorei(GL_UNPACK_ALIGNMENT, 1) -> CR; fork on
  m_bPaletteChanged [this+0xcc] | dwFlags & 0x20000:
  NEITHER -> glTexEnvf(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE,
  GL_REPLACE 0x45f00800 bits) -> shared CR (6 CR calls total, no
  glColor4f); EITHER -> glTexEnvf(... GL_MODULATE 0x46040000 bits) ->
  CR, color block: m_bPaletteChanged ? ebx =
  ApplyBrightnessContrast(foregroundColor [this+0x4ec]) KEEPING THE
  RETURN (mov ebx,eax @0x7a13ea) : ebx = 0xffffff; dwFlags & 0x20000
  -> tint ebx through GetTintColor [this+4] three times
  ((tintC*ebxC)>>8 per channel, imul/sar); glColor4f(r/255, g/255,
  b/255, 1.0f) via fild/fdiv [0x84edf4]=255.0f (7 CR calls);
  glEnable(GL_BLEND) -> CR, glBlendFunc(GL_SRC_ALPHA,
  GL_ONE_MINUS_SRC_ALPHA) -> CR, RenderCharacters 0x7a1660(sText, x,
  y, node, rClip), glDisable(GL_BLEND) -> CR; two Unlock wrappers
  0x7a15d3/0x7a15e4 (dtor skips), eax=1, ret 0x18.
- Every [g_pChitin]->+0x3c4 consumer has a xor-NULL arm (CR/ABC
  receivers 0 when unplanted) -> row-5 receiver seam verbatim (every
  set but s10); s10 plants engine -> video mode and ours'
  GetCurrentVideoMode runs NATIVE (the exe inlines it): the
  CheckResults3d / ApplyBrightnessContrast receivers are real pointers.

FINDING fixed against the exe before this case (fix commit cites the
addresses): ours discarded ApplyBrightnessContrast's return
(statement call at src/CVidFont.cpp:1001) -- the exe keeps it in ebx
(@0x7a13ea) and tints/colors with the ADJUSTED color, so pre-fix
ours built glColor4f from the raw foreground color.  (The extra
explicit Unlock before ours' happy-path return that the exe performs
@0x7a15d3 is behaviorally identical through the dtor's single
conditional unlock -- one Unlock vcall on every path both sides --
so it is recorded here as an idiom note, not a fix.)

Fixture mechanics (c7c64f0 GL lane + c405e00 CSingleLock pattern):
- GL lowered through .data fn pointers both sides (exe slots
  glEnable 0x907634 / glDisable 0x907610 / glPixelStorei 0x907820 /
  glTexEnvf 0x90799c / glBlendFunc 0x907530 / glColor4f 0x9075a8;
  ours the CVideo3d::gl* statics from the build map) onto shared
  stdcall stubs on STUB_PAGE, compared arg-for-arg incl. float bits.
- CSingleLock: the exe wrappers 0x7e6cbb/0x7e6ce2/0x7e6cf7 run
  NATIVE unwatched (their vcall/skip logic decides how many vcalls
  happen); ours inlines the compat CSingleLock to the same shape.
  Both sides' critsec object gets a planted fake vtable whose Lock/
  Unlock slots point at shared vstubs LOCKV/UNLOCKV (exe MFC slots
  +0x0c/+0x14, ours compat slots +0x04/+0x08); the vstub receivers
  (stack CSingleLock locals) are masked -- exactly one Lock vcall +
  one Unlock vcall compared per path.
- REGISTRY.GetAt: INLINED both sides ([pos+8]) -- no stub.
- Is3dAccelerated: INLINED both sides ([chitin+0x91c]; ours via
  cVideo.m_bIs3dAccelerated nested offset, asserted == 0x91c).
- Callees compared: CheckIfLoaded, TextOutEx3d (fork sets), void
  RenderCharacters, GetTintColor, ApplyBrightnessContrast,
  CheckResults3d (per-set ret flip in s4).  TextOutEx3d's six arguments
  and RenderCharacters' sText / rClip references are compared unmasked
  (both sides build their argument blocks at the same addresses).
  ours-only inline_ok: GetCurrentVideoMode (exe inlines it) +
  __security_check_cookie.
- this_init is taken again after the members are seeded (a store of 0
  over a seeded member would else read as EQUAL(state)); the position
  CheckIfLoaded plants is logged with _rec_write_bytes, as the CPU
  store of a real callee would be.

Sets: s1 neither / s2 palette / s3 tint / s4 both, s5 m_bDoubleSize
fork, s6 CheckIfLoaded != 3 fork, s7 not 3d, s8 temporary font (tail
store), s9 position moved by the callee, s10 video mode planted,
s11/s12 dwFlags bit 0x20000 against noise (0x82005 / 0x10000), s13/s14
fork with every argument distinct (negative x/y, bDemanded through
CheckIfLoaded), s15 Lock rets 0, s16 m_bPaletteChanged odd value and
a full foreground colour.

One-sided changes of ours, scratch runs (not part of the case): tail
store removed -> s8 DIFF; tail store always -> 9 GL sets DIFF; the
TextOutEx3d tail's dwFlags slot <- bDemanded, or x <- sText -> the 4
fork sets DIFF; RenderCharacters sText <- x -> 10 DIFF; the callee
plants nothing -> s8 ERROR (NULL node) + s9 DIFF; CheckIfLoaded rets
2 -> 9 DIFF; another video mode -> s10 DIFF; Lock rets 1 in s15 ->
DIFF.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CVidFont::TextOut3d',
    'short': 'VidFont::TextOut3d',
    'exe': 0x7A1210,
    'ours': ('map', '?TextOut3d@CVidFont@@QAEHABVCString@@HHABVCRect@@IH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidFont',
    'this_size': 0x500,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gcv_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'check_ours': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
        'scc_ours': ('map', '@__security_check_cookie@4'),
        'critsec_ours': ('map',
                         '?REGISTRY_CRITICAL_SECTION@CVidFont@@2VCCriticalSection@@A'),
        'gil_ours': ('map', '?CheckIfLoaded@CVidFont@@QAEHH@Z'),
        'toex_ours': ('map', '?TextOutEx3d@CVidFont@@QAEHABVCString@@HHABVCRect@@IH@Z'),
        'rc_ours': ('map',
                    '?RenderCharacters@CVidFont@@QAEXABVCString@@HHPAVCVidFontRegistryEntry@@ABVCRect@@@Z'),
        'gtint_ours': ('map', '?GetTintColor@CVidImage@@QAEIXZ'),
        'abc_ours': ('map', '?ApplyBrightnessContrast@CVidMode@@QAEII@Z'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

# CSingleLock vstub hooks (c405e00 addresses) + GL hook offsets -- all
# on STUB_PAGE, no overlaps.
LOCKV = 0x61000000 + 0x160
UNLOCKV = 0x61000000 + 0x180

_HK = {
    'glEnable': 0x200,
    'glDisable': 0x210,
    'glPixelStorei': 0x220,
    'glTexEnvf': 0x230,
    'glBlendFunc': 0x240,
    'glColor4f': 0x250,
}

_GL_ORIG = {
    'glEnable': 0x907634,       # call [0x907634]  @0x7A12EF, 0x7A1520
    'glDisable': 0x907610,      # call [0x907610]  @0x7A1598
    'glPixelStorei': 0x907820,  # call [0x907820]  @0x7A131C
    'glTexEnvf': 0x90799c,      # call [0x90799c]  @0x7A1366, 0x7A139D
    'glBlendFunc': 0x907530,    # call [0x907530]  @0x7A1550
    'glColor4f': 0x9075a8,      # call [0x9075a8]  @0x7A14F4
}

_GL_OURS_MAP = {
    'glEnable': '?glEnable@CVideo3d@@2P6GXI@ZA',
    'glDisable': '?glDisable@CVideo3d@@2P6GXI@ZA',
    'glPixelStorei': '?glPixelStorei@CVideo3d@@2P6GXIH@ZA',
    'glTexEnvf': '?glTexEnvf@CVideo3d@@2P6GXIIM@ZA',
    'glBlendFunc': '?glBlendFunc@CVideo3d@@2P6GXII@ZA',
    'glColor4f': '?glColor4f@CVideo3d@@2P6GXMMMM@ZA',
}

_GL_CONV = {  # (nargs, pop) -- GL is __stdcall (P6G), callee pops
    'glEnable': (1, 4),
    'glDisable': (1, 4),
    'glPixelStorei': (2, 8),
    'glTexEnvf': (3, 12),
    'glBlendFunc': (2, 8),
    'glColor4f': (4, 16),
}

CASE['extra'].update(
    {('gl_%s_ours' % k): ('map', v) for k, v in _GL_OURS_MAP.items()})

# exe pins (disasm 0x7A1210-0x7A1650)
EXE_IS3D = 0x91C        # mov ecx,[eax+0x91c]      inline Is3dAccelerated
EXE_VM = 0x3C4          # [chitin+0x3c4] -> engine, [engine+4] = video mode
                        # (inline GetCurrentVideoMode)
EXE_CRITSEC = 0x8FB9A0  # CSingleLock ctor arg     REGISTRY critsec object
EXE_GIL = 0x7A0770      # call 0x7a0770            CheckIfLoaded
EXE_TOEX = 0x7A1BB0     # call 0x7a1bb0   @0x7A161D TextOutEx3d
EXE_RC = 0x7A1660       # call 0x7a1660   @0x7A158E RenderCharacters
EXE_GTINT = 0x7ACD40    # call 0x7acd40 x3         GetTintColor
EXE_ABC = 0x795E00      # call 0x795e00   @0x7A13E5 ApplyBrightnessContrast
EXE_OFF = {             # CVidFont members
    'pos': 0x4F4,       # m_posRegistryList
    'dbl': 0xD6,        # m_bDoubleSize
    'pal': 0xCC,        # m_bPaletteChanged
    'fg': 0x4EC,        # m_rgbForegroundColor
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    p = struct.pack

    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x1000)  # fake CChitin (Is3dAccelerated byte)
    sblk = blk_alloc(4)         # sText CString object {data ptr}
    strb = blk_alloc(8)         # (unread) CString data
    xb = blk_alloc(4)
    yb = blk_alloc(4)
    rblk = blk_alloc(0x10)      # rClip CRect
    fb = blk_alloc(4)
    bb = blk_alloc(4)
    posb = blk_alloc(0x10)      # registry POSITION {0, 0, node}
    node = blk_alloc(0x54)      # CVidFontRegistryEntry (stub-fed only)
    posb2 = blk_alloc(0x10)     # a second POSITION CheckIfLoaded may plant
    node2 = blk_alloc(0x54)
    eng = blk_alloc(8)          # pActiveEngine {?, pVidMode}
    vmode = blk_alloc(0x40)     # CVidMode (stub-fed only)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    critvt = blk_alloc(0x20)    # fake CCriticalSection vtable
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('sText', sblk, 4, 'ref'),
        ('x', xb, 4, 'val'),
        ('y', yb, 4, 'val'),
        ('rClip', rblk, 0x10, 'ref'),
        ('dwFlags', fb, 4, 'val'),
        ('bDemanded', bb, 4, 'val'),
    ])
    m.set_arg('x', 0, p('<i', inp['x']))
    m.set_arg('y', 0, p('<i', inp['y']))
    m.set_arg('dwFlags', 0, p('<I', inp['flags']))
    m.set_arg('bDemanded', 0, p('<I', inp['dem']))

    if side == 'orig':
        off = EXE_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        fo = layout.our_offsets(pdb, 'CVidFont')
        off = {
            'pos': fo['m_posRegistryList'][0],
            'dbl': layout.nested_offset(pdb, 'CVidCell',
                                        ('m_bDoubleSize',)),
            'pal': layout.nested_offset(pdb, 'CVidCell',
                                        ('m_bPaletteChanged',)),
            'fg': fo['m_rgbForegroundColor'][0],
        }
        is3d = layout.nested_offset(pdb, 'CChitin',
                                    ('cVideo', 'm_bIs3dAccelerated'))
        assert is3d == EXE_IS3D, hex(is3d)
        for k in EXE_OFF:
            assert off[k] == EXE_OFF[k], (k, hex(off[k]))

    # pos0 = 0: m_posRegistryList NULL on entry (a temporary font).
    m.set_this(off['pos'], p('<I', posb if inp.get('pos0', 1) else 0))
    m.set_this(off['dbl'], p('<I', inp['dbl']))
    m.set_this(off['pal'], p('<I', inp['pal']))
    m.set_this(off['fg'], p('<I', inp['fgcol']))
    # seeded after Machine() took its snapshot: take it again, so the
    # compared final state starts from the members the function saw
    # (without it a store of 0 over a member reads as EQUAL(state))
    m.this_init = bytes(m.uc.mem_read(this, size))
    m.uc.mem_write(sblk, p('<I', strb))
    m.uc.mem_write(strb, b'Ab\x00\x00\x00\x00\x00\x00')
    m.uc.mem_write(rblk, p('<iiii', inp['x'], inp['y'],
                           inp['x'] + 64, inp['y'] + 64))
    m.uc.mem_write(posb, p('<III', 0, 0, node))
    m.uc.mem_write(posb2, p('<III', 0, 0, node2))
    # g_pChitin -> chitin block; chitin+0x91c = Is3dAccelerated.
    # chitin+0x3c4 stays 0 unless vm=1: every exe consumer xor-arms to
    # receiver 0 and ours' stubbed getter rets 0 (row-5 seam).  vm=1
    # plants engine -> video mode and leaves ours' GetCurrentVideoMode
    # NATIVE (the exe inlines it), so the receivers are real pointers.
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))
    m.uc.mem_write(chitin + EXE_IS3D, p('<I', inp['is3d']))
    if inp.get('vm'):
        m.uc.mem_write(chitin + EXE_VM, p('<I', eng))
        m.uc.mem_write(eng + 4, p('<I', vmode))

    # CSingleLock: fake vtable in each side's critsec object; Lock/
    # Unlock slots point at shared vstubs (exe MFC +0x0c/+0x14, ours
    # compat +0x04/+0x08).  The wrappers themselves run native
    # unwatched on both sides (c405e00 pattern).
    critsec = EXE_CRITSEC if side == 'orig' else addrs['critsec_ours']
    m.uc.mem_write(critsec, p('<I', critvt))
    m.uc.mem_write(critvt + (0x0C if side == 'orig' else 0x04),
                   p('<I', LOCKV))
    m.uc.mem_write(critvt + (0x14 if side == 'orig' else 0x08),
                   p('<I', UNLOCKV))
    m.add_stub({'name': 'CSingleLock::Lock', 'kind': 'code',
                'addr': LOCKV, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': inp.get('lock_ret', 1)}})
    m.add_stub({'name': 'CSingleLock::Unlock', 'addr': UNLOCKV,
                'kind': 'code', 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 1}})

    def gl_slot(name):
        ptr = _GL_ORIG[name] if side == 'orig' else addrs['gl_%s_ours' % name]
        m.uc.mem_write(ptr, p('<I', STUB_PAGE + _HK[name]))

    # GL entry points -- __stdcall (callee pops), compared arg-for-arg
    # both sides, including the float bit patterns glColor4f receives.
    for name in _GL_ORIG:
        nargs, pop = _GL_CONV[name]
        m.add_stub({
            'name': 'CVideo3d::%s' % name,
            'kind': 'func',
            'addr': STUB_PAGE + _HK[name],
            'conv': 'stdcall',
            'nargs': nargs,
            'pop': pop,
            'arg_masks': [None] * (nargs + 1),
            'default': {'ret': 0},
        })
        gl_slot(name)

    # Compared callees at their real addresses (exe) / map bodies (ours).
    # TextOutEx3d gets all six arguments of TextOut3d again and
    # RenderCharacters the sText / rClip REFERENCES: both sides build their
    # argument blocks at the same addresses, so every argument is compared
    # unmasked -- dwFlags handed to TextOutEx3d (not bDemanded), the
    # references passed on untouched (not a copy).
    gil = {
        'name': 'CVidFont::CheckIfLoaded',
        'kind': 'code',
        'addr': EXE_GIL if side == 'orig' else addrs['gil_ours'],
        'conv': 'thiscall',
        'nargs': 1,
        'pop': 4,
        'arg_masks': [None, None],
        'default': {'ret': inp['cild']},
    }
    # A loaded font's CheckIfLoaded leaves a registry POSITION in
    # m_posRegistryList and the caller re-reads the member AFTER the call
    # (0x7a12dd).  cild_pos names the position block the stub plants there,
    # as the real callee would: 'a' = the entry position (the temporary-font
    # set starts with NULL), 'b' = a second one (the node must follow).
    # The store is logged like the CPU store a real callee would make
    # (_rec_write_bytes), so the member's value behind the call is part of
    # the compared stream and the tail store clears something.
    plant = {'a': posb, 'b': posb2}.get(inp.get('cild_pos'))
    if plant is not None:
        def cild(machine, raw, _plant=plant):
            data = p('<I', _plant)
            machine.uc.mem_write(raw[0] + off['pos'], data)
            machine._rec_write_bytes(raw[0] + off['pos'], data)
            return inp['cild'] & 0xFFFFFFFF, [machine._norm(a) for a in raw]
        gil['action'] = cild
    m.add_stub(gil)
    m.add_stub({
        'name': 'CVidFont::TextOutEx3d',
        'kind': 'code',
        'addr': EXE_TOEX if side == 'orig' else addrs['toex_ours'],
        'conv': 'thiscall',
        'nargs': 6,
        'pop': 0x18,
        'arg_masks': [None] * 7,
        'default': {'ret': inp['toex_ret']},
    })
    m.add_stub({
        'name': 'CVidFont::RenderCharacters',
        'kind': 'code',
        'addr': EXE_RC if side == 'orig' else addrs['rc_ours'],
        'conv': 'thiscall',
        'nargs': 5,
        'pop': 0x14,
        'arg_masks': [None] * 6,
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CVidImage::GetTintColor',
        'kind': 'code',
        'addr': EXE_GTINT if side == 'orig' else addrs['gtint_ours'],
        'conv': 'thiscall',
        'nargs': 0,
        'pop': 0,
        'arg_masks': [None],
        'default': {'ret': inp['tint']},
    })
    m.add_stub({
        'name': 'CVidMode::ApplyBrightnessContrast',
        'kind': 'code',
        'addr': EXE_ABC if side == 'orig' else addrs['abc_ours'],
        'conv': 'thiscall',
        'nargs': 1,
        'pop': 4,
        'arg_masks': [None, None],
        'default': {'ret': inp['abc_ret']},
    })
    # CVidMode::CheckResults3d -- __thiscall(int), callee pops 4.
    # Receiver 0 both sides (unplanted +0x3c4 xor arm / stubbed getter);
    # the planted video mode with vm=1.
    m.add_stub({
        'name': 'CVidMode::CheckResults3d',
        'kind': 'code',
        'addr': 0x7BEA80 if side == 'orig' else addrs['check_ours'],
        'conv': 'thiscall',
        'nargs': 1,
        'pop': 4,
        'arg_masks': [None] * 2,
        'default': {'ret': inp['check_ret']},
    })
    # Lock answering 0 runs into the inline assert (line 861), a noreturn
    # callee on both sides.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})   # line/file/expr RVAs drift
    # ours-only: CChitin::GetCurrentVideoMode (exe inlines it) and /GS.
    # With vm=1 the getter runs native: no stub.
    if side == 'ours':
        if not inp.get('vm'):
            m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                        'addr': addrs['gcv_ours'], 'conv': 'thiscall',
                        'nargs': 0, 'pop': 0, 'arg_masks': [None],
                        'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': addrs['scc_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'rets': [0], 'keep_eax': True, 'inline_ok': True})
    return m


def _s(**kw):
    base = dict(x=100, y=200, pal=0, flags=0, is3d=1, cild=3, dbl=0,
                dem=1, fgcol=0x1A2B3C4D, abc_ret=0x7E5D3C1A,
                tint=0x80402010, toex_ret=1, check_ret=0)
    base.update(kw)
    return base


SETS = {
    's1-replace': _s(x=100, y=200),
    's2-modulate-palchg': _s(x=300, y=400, pal=1),
    's3-modulate-tint': _s(x=16, y=24, flags=0x20000),
    's4-modulate-both': _s(x=0x41, y=0x7F, pal=1, flags=0x20000,
                           check_ret=1),
    's5-dblsize-fork': _s(x=500, y=600, dbl=1, toex_ret=1),
    's6-notloaded-fork': _s(x=8, y=9, cild=2, toex_ret=0),
    's7-not3d-out': _s(x=77, y=88, is3d=0),
    # m_posRegistryList NULL on entry (a temporary font): CheckIfLoaded
    # plants the position, the GL lane runs, the member is cleared again
    # (0x7a15c5) -- the one store into the font this function makes.
    's8-temp-font': _s(pos0=0, cild_pos='a'),
    # CheckIfLoaded moves m_posRegistryList to another entry: the node
    # handed to RenderCharacters is read AFTER the call (node b, not a)
    's9-cild-moves-pos': _s(cild_pos='b', pal=1, flags=0x20000),
    # video mode planted: ours' GetCurrentVideoMode runs native, the
    # CheckResults3d / ApplyBrightnessContrast receivers are real pointers
    's10-vm-planted': _s(vm=1, pal=1, flags=0x20000),
    # the tint bit tested, not compared: other bits around it, bit below
    's11-flags-noise': _s(flags=0x82005),
    's12-flags-lowbit': _s(flags=0x10000),
    # the fork with every argument distinct (dwFlags now compared)
    's13-fork-dbl-args': _s(x=-5, y=-7, dbl=1, flags=0x13579BDF,
                            dem=0x7FFFFFFF, toex_ret=0xDEADBEEF),
    's14-fork-cild-args': _s(x=0x7FFFFFBF, y=-0x80000000, cild=0x7FFFFFFF,
                             flags=0xFFFFFFFF, dem=0x80000000, toex_ret=0),
    # Lock answers 0: the inline assert (line 861) ends both sides
    's15-lock-fail-assert': _s(lock_ret=0),
    # m_bPaletteChanged tested, not compared with 1
    's16-pal-odd': _s(pal=0x80000000, fgcol=0x00FF00FF, abc_ret=0xFFFFFFFF),
}
