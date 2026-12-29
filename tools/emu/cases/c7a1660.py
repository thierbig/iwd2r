"""0x7A1660 CVidFont::RenderCharacters(sText, x, y, node, rClip)
(thiscall, ret 0x14, void) -- draws one text line as textured GL quads
out of a CVidFontRegistryEntry atlas node; the per-character loop of
TextOut3d.  Exe body 0x7A1660-0x7A1B99:

- nScale = m_bDoubleSize [this+0xD6] ? 2 : 1 @0x7a1670-0x7a1687;
- y -= node->m_nBaseLineHeight * nScale @0x7a1699-0x7a16aa;
- early-outs: y > rClip.bottom -> epilogue 0x7a1b99 / y +
  m_nFontHeight*nScale < rClip.top -> 0x7a1b99 (both plain ret);
- sText length read at [data-8] @0x7a16ec (VC6 CString header);
- skip-left loop 0x7a1703-0x7a1754: while nIndex < len and x +
  widths[raw-1]*nScale < rClip.left: x += widths[raw-1]*nScale,
  ++nIndex (RAW-byte index, widths via [ecx+edx*4-4]; break
  `cmp/jge` = x+w*scale >= rClip.left);
- main loop per char: ch = raw-1; break @0x7a1781-0x7a1787 when
  x >= rClip.right (`cmp ebp,edx; jge 0x7a1b99` -- FINDING A);
  bad-char test @0x7a178d-0x7a17a5 `and edi,0xff; dec edi; cmp
  edi,0xff; ja 0x7a1b3e` -- unsigned (raw-1) > 0xFF, i.e. fires ONLY
  for the raw NUL byte (FINDING B);
- crop lanes 0x7a17ab-0x7a19bf compute the clipped quad rect;
- texture scan 0x7a19c9-0x7a19db: while i < 8 and ch >
  node->m_aFirstGlyph[i]: ++i; when node->m_aTextureIds[i] differs
  from the previous texture, the bind lane 0x7a19df-0x7a1a21 stores
  the id at [chitin+0x928] (= cVideo.field_13E), calls glBindTexture
  through slot [0x907528], then CheckResults3d 0x7BEA80 (receiver via
  the row-5 xor-NULL seam @0x7a1a07-0x7a1a1b);
- draw lane 0x7a1a2f-0x7a1ad5: glBegin(GL_QUADS) slot [0x907524],
  glTexCoord2f slot [0x907940], glVertex3f slot [0x907a14] with the
  sub-pixel shift `fadd [0x848398]` (= 0.2f -- ours' constant
  CVideo3d::SUB_PIXEL_SHIFT carries the same value natively, no
  planting), glEnd slot [0x90763c], shared CheckResults3d arm
  @0x7a1ae1-0x7a1af5;
- advance 0x7a1b00-0x7a1b36: x += (widths[ch] + SWORD [0x85DD3C]) *
  nScale -- the exe word constant is 0 (file bytes read via pefile),
  so ours' plain width advance is identical (recorded non-finding);
- bad-char lane 0x7a1b3e-0x7a1b76: default-ctor the message CString
  INLINED from static 0x8C1758, Format 0x7FAEE8 (variadic thiscall,
  caller cleans with `add esp,0x10`), dtor 0x7FCC1A, then the loop
  tail WITHOUT advancing x;
- tail 0x7a1b85-0x7a1b93: ++nIndex vs [data-8], loop; epilogue
  0x7a1b99 `ret 0x14`.

FINDINGS fixed against the exe before this case (the fix commit cites
the addresses): (A) ours broke the main loop on `x > rClip.right`
(src/CVidFont.cpp) where the exe breaks on x >= rClip.right (`jge`
@0x7a1787) -- a glyph whose left edge sits exactly on the clip right
edge is drawn (degenerate-width) by the exe and skipped by pre-fix
ours; (B) ours' bad-char test `BYTE ch = raw - 1; if (ch <= 0xFF)` is
always-true on a BYTE, so every raw byte renders through the atlas
(raw 0 -> glyph 0xFF with a texture-0 rebind); the exe's dec/ja
@0x7a179f-0x7a17a5 formats the "bad character" message ONLY for raw 0
and never touches the atlas or x for it.

Fixture mechanics (c7a1210 GL/CR lanes + row-5 receiver seam):
- GL lowered through .data fn pointers both sides (exe slots
  glBindTexture 0x907528 / glBegin 0x907524 / glTexCoord2f 0x907940 /
  glVertex3f 0x907a14 / glEnd 0x90763c; ours the CVideo3d::gl* statics
  from the build map) onto shared stdcall stubs on STUB_PAGE, compared
  arg-for-arg (None masks) -- quad coords exercise the crop lanes and
  the SUB_PIXEL_SHIFT read bit-for-bit.
- The registry node is a planted 0x54 buffer; widths/coords are
  POINTERS in node+0x4C/+0x50 on both sides (exe loads the pointers;
  ours' CVidFontRegistryEntry members are pointers too), so the case
  allocates separate 256-entry widths/coords blocks and stores their
  addresses into the node; ours-side node offsets asserted against the
  exe pins via layout.
- The CString arg is planted VC6-style: object block holds the data
  pointer, data block = {nRefs=-1, nDataLength, nAllocLength, bytes};
  exe reads the length at [data-8] @0x7a16ec and ours' compat
  GetLength reads the same header field.
- Callees compared: CheckResults3d (fires once per bind + once per
  quad).  No stub ret drives control flow in this function -- the
  fixture-sensitivity proof is behavioral: pre-fix s5/s6 DIFF on the
  GL call sequences (findings A/B), post-fix all sets EQUAL.
- ours-only inline_ok stubs: GetCurrentVideoMode (exe inlines it),
  __security_check_cookie, and the bad-char lane's out-of-line
  CString ctor/dtor/FormatPrintf (exe inlines the ctor and calls
  variadic caller-cleaned Format + dtor; ours calls ctor + private
  FormatPrintf + dtor -- the lane shapes differ, so all lane calls
  are inline_ok and the lane is compared through its GL/write
  effects alone).

TASK 260 re-read (exe listing vs src/CVidFont.cpp:1043, set by set):
every store, call and branch ticked off; one DIFF found and fixed.
- FIXED 00f7c3f41: the texture scan 0x7a19c9-0x7a19db can end with the
  index at 8 (ch above all eight m_aFirstGlyph bytes).  The exe goes
  0x7a19dd -> 0x7a1a26 `cmp esi,8; je 0x7a1b7d`: no texture id read,
  no bind, no quad, only the x advance.  Ours compared
  m_aTextureIds[8] first -- one INT past the eight-element array (it
  reads the packed m_aFirstGlyph bytes: 0x01010101 / 0x02024100 in the
  sets) -- stored it into cVideo.field_13E and called glBindTexture +
  CheckResults3d with it.  DIFF sets s8-idx8, s9-idx8-mid,
  s9b-idx8-dbl (call lists 24/28, 28/32); EQUAL after the guard.
  Unreachable with the shipped fonts (unused slots hold 0xFF and ch
  stops there; index 8 needs eight overflowed 256x256 textures).
- Non-finding, re-proven: the advance 0x7a1b00-0x7a1b36 adds
  SWORD [0x85DD3C].  The vanilla image holds 0 there and the only
  code referencing the address exists: a byte search of the file for
  the little-endian address gives exactly five hits and all five are
  movsx readers (0x4D6FAA, 0x4D9224, 0x4D9309, 0x7A1B1E, 0x7A1DD8),
  so the term is a constant 0 and ours' plain width advance is right.
- Shaped on purpose: s14-nul-skip runs the skip-left loop on a raw NUL.
  The exe reads widths[-1] @0x7a1720 ([table - 4]); the case plants a
  zero block right before the widths table, the one value under which
  ours' DEVIATION (NUL width 0, no out-of-bounds read) agrees.  In the
  game a CString never carries a NUL below its length.
- Seam: s26-vmode plants an active engine at chitin+0x3c4 so the exe's
  inlined CChitin::GetCurrentVideoMode takes `mov eax,[eax+4]`
  (0x7a1a16 / 0x7a1af0); ours' stubbed getter rets the planted
  CVidMode pointer (the getter's own case is c597e00), so the
  CheckResults3d receiver is compared non-zero.
New sets (7 -> 32): s8/s9/s9b index 8; s10 second texture id in one
line (rebind + third slot with the same id); s11 id -1 == initial
nTextureId (je 0x7a19e9, draw unbound); s12/s13 skip-left loop,
second round and count exit (0x7a1703/0x7a172d/0x7a1750/0x7a1766 never
ran before); s14 NUL in the skip-left loop; s15 empty string; s16
zero-width glyph skipped; s17 double size with all four crops (odd
quotients 9/2, 7/2, 4/2, 18/2); s18* early-outs and their equal edges
(jg/jl); s19* y+height == top / y == bottom drawn; s20 x == right
before the first glyph; s21* negative x with and without skipping; s22
zero-width quad; s23 bad char between double-size glyphs; s24 ten
glyphs (nine main-loop rounds); s25 font height 40 / baseline 30
through the vertical crop; s26 active engine.
Exe blocks 51/62 with the old seven sets (the whole skip-left loop,
the index-8 join 0x7a1b7d and the getter's non-NULL arms were never
reached) -> 62/62 over 32 sets.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CVidFont::RenderCharacters',
    'short': 'VidFont::RenderCharacters',
    'exe': 0x7A1660,
    'ours': ('map',
             '?RenderCharacters@CVidFont@@QAEXABVCString@@HHPAVCVidFontRegistryEntry@@ABVCRect@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidFont',
    'this_size': 0xE0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gcv_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'check_ours': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
        'scc_ours': ('map', '@__security_check_cookie@4'),
        'ctor_ours': ('map', '??0CString@@QAE@XZ'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'fmt_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
    },
}

# GL hook offsets on STUB_PAGE (c7a1210 used 0x200-0x250 for its own
# slots; separate case file, same page is fine).
_HK = {
    'glBindTexture': 0x200,
    'glBegin': 0x210,
    'glTexCoord2f': 0x220,
    'glVertex3f': 0x230,
    'glEnd': 0x240,
}

_GL_ORIG = {
    'glBindTexture': 0x907528,  # call [0x907528]  bind lane 0x7A19DF-0x7A1A21
    'glBegin': 0x907524,        # call [0x907524]  draw lane 0x7A1A2F+
    'glTexCoord2f': 0x907940,   # call [0x907940]  draw lane
    'glVertex3f': 0x907A14,     # call [0x907A14]  draw lane
    'glEnd': 0x90763C,          # call [0x90763C]  draw lane
}

_GL_OURS_MAP = {
    'glBindTexture': '?glBindTexture@CVideo3d@@2P6GXII@ZA',
    'glBegin': '?glBegin@CVideo3d@@2P6GXI@ZA',
    'glTexCoord2f': '?glTexCoord2f@CVideo3d@@2P6GXMM@ZA',
    'glVertex3f': '?glVertex3f@CVideo3d@@2P6GXMMM@ZA',
    'glEnd': '?glEnd@CVideo3d@@2P6GXXZA',
}

_GL_CONV = {  # (nargs, pop) -- GL is __stdcall (P6G), callee pops
    'glBindTexture': (2, 8),
    'glBegin': (1, 4),
    'glTexCoord2f': (2, 8),
    'glVertex3f': (3, 12),
    'glEnd': (0, 0),
}

CASE['extra'].update(
    {('gl_%s_ours' % k): ('map', v) for k, v in _GL_OURS_MAP.items()})

# exe pins (disasm 0x7A1660-0x7A1B99)
EXE_CR = 0x7BEA80        # call 0x7bea80  CheckResults3d (bind + draw arms)
EXE_FIELD13E = 0x928     # [chitin+0x928] = cVideo.field_13E store, bind lane
EXE_FMT = 0x7FAEE8       # CString::Format (variadic, caller cleans 0x10)
EXE_DTOR = 0x7FCC1A      # CString dtor, bad-char lane 0x7a1b3e-0x7a1b76
EXE_OFF = {              # CVidFont receiver
    'dbl': 0xD6,         # m_bDoubleSize @0x7a1670
}
_TEX = (7, 0, 0, 0, 0, 0, 0, 0)               # m_aTextureIds[8]
_FG = (0x00, 0x41, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF)  # m_aFirstGlyph[8]
EXE_NODE = {             # CVidFontRegistryEntry (pointer-planted buffer)
    'tex': 0x10,         # m_aTextureIds[8]
    'fglyph': 0x30,      # m_aFirstGlyph[8]
    'tcx': 0x38,         # m_texSize.cx (cy at +4)
    'fh': 0x40,          # m_nFontHeight
    'bl': 0x44,          # m_nBaseLineHeight
    'seq': 0x48,         # m_nSequences
    'wptr': 0x4C,        # m_aGlyphWidths (int*)
    'cptr': 0x50,        # m_aGlyphCoords (CPoint*, stride 8)
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    p = struct.pack

    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x1000)  # fake CChitin (cVideo.field_13E + 0x3c4 seam)
    sblk = blk_alloc(4)         # sText CString object {data ptr}
    strb = blk_alloc(0x20)      # VC6 CStringData header + bytes
    xb = blk_alloc(4)
    yb = blk_alloc(4)
    rblk = blk_alloc(0x10)      # rClip CRect
    node = blk_alloc(0x54)      # CVidFontRegistryEntry
    wguard = blk_alloc(0x10)    # zero block; its last dword = widths[-1]
    widths = blk_alloc(0x400)   # int[256]
    coords = blk_alloc(0x800)   # CPoint[256]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('sText', sblk, 4, 'ref'),
        ('x', xb, 4, 'val'),
        ('y', yb, 4, 'val'),
        ('node', node, 0x54, 'ref'),   # arg block IS the planted registry entry
        ('rClip', rblk, 0x10, 'ref'),
    ])
    m.set_arg('x', 0, p('<i', inp['x']))
    m.set_arg('y', 0, p('<i', inp['y']))

    if side == 'orig':
        off = EXE_OFF
        noff = EXE_NODE
        f13e = EXE_FIELD13E
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {'dbl': layout.nested_offset(pdb, 'CVidCell',
                                           ('m_bDoubleSize',))}
        assert off['dbl'] == EXE_OFF['dbl'], hex(off['dbl'])
        fo = layout.our_offsets(pdb, 'CVidFontRegistryEntry')
        noff = {
            'tex': fo['m_aTextureIds'][0],
            'fglyph': fo['m_aFirstGlyph'][0],
            'tcx': fo['m_texSize'][0],
            'fh': fo['m_nFontHeight'][0],
            'bl': fo['m_nBaseLineHeight'][0],
            'seq': fo['m_nSequences'][0],
            'wptr': fo['m_aGlyphWidths'][0],
            'cptr': fo['m_aGlyphCoords'][0],
        }
        noff['tcy'] = noff['tcx'] + 4
        for k in EXE_NODE:
            assert noff[k] == EXE_NODE[k], (k, hex(noff[k]))
        f13e = layout.nested_offset(pdb, 'CChitin', ('cVideo', 'field_13E'))
        assert f13e == EXE_FIELD13E, hex(f13e)

    m.set_this(off['dbl'], p('<I', inp['dbl']))
    text = inp['s']
    m.uc.mem_write(sblk, p('<I', strb + 0x0C))
    m.uc.mem_write(strb, p('<iii', -1, len(text), len(text)) + text +
                   b'\x00' * (0x20 - 0x0C - len(text)))
    l, t, r, b = inp['clip']
    m.uc.mem_write(rblk, p('<iiii', l, t, r, b))
    # Atlas: firstGlyph = [0x00, 0x41, 0xFF...], so ch 0x00 sits in slot
    # 0 (id 7) and ch 0x01..0x41 in slot 1 (id 0): chars 0x40/0x41
    # ('@','B' minus 1) both land in slot 1, id 0, so plain sets bind
    # exactly once (the first bind; nTextureId starts at -1).  widths
    # [0x40]=[0x41]=8, [0xFF]=0; coords [0x40]=(64,16), [0x41]=(72,16),
    # [0xFF]=(248,240).  Everything dyadic over texSize 256 so the
    # compared float args carry exact bit patterns.
    m.uc.mem_write(node + noff['tex'], p('<8I', *inp.get('tex', _TEX)))
    m.uc.mem_write(node + noff['fglyph'], p('<8B', *inp.get('fg', _FG)))
    m.uc.mem_write(node + noff['tcx'], p('<ii', 256, 256))
    m.uc.mem_write(node + noff['fh'], p('<i', inp.get('fh', 16)))
    m.uc.mem_write(node + noff['bl'], p('<i', inp.get('bl', 12)))
    m.uc.mem_write(node + noff['seq'], p('<i', 1))
    wv = [4] * 256
    wv[0x40] = 8
    wv[0x41] = 8
    wv[0xFF] = 0
    for k, v in inp.get('w', {}).items():
        wv[k] = v
    # wguard (zero, its own block right before the table) is the dword the
    # exe's skip-left loop reads for a raw NUL: widths[raw - 1] with raw 0
    # @0x7a1720 is [table - 4].  Planted 0 = the one value under which
    # ours' DEVIATION (NUL width 0, src/CVidFont.cpp) agrees.
    assert wguard + 0x10 == widths
    m.uc.mem_write(widths - 4, p('<i', inp.get('wminus1', 0)))
    m.uc.mem_write(node + noff['wptr'], p('<I', widths))
    m.uc.mem_write(widths, p('<256i', *wv))
    cv = [(0, 0)] * 256
    cv[0x40] = (64, 16)
    cv[0x41] = (72, 16)
    cv[0xFF] = (248, 240)
    for k, v in inp.get('c', {}).items():
        cv[k] = v
    m.uc.mem_write(node + noff['cptr'], p('<I', coords))
    m.uc.mem_write(coords, b''.join(p('<ii', *pt) for pt in cv))
    # g_pChitin -> chitin; chitin+0x3c4 stays 0: every exe CR consumer
    # xor-arms to receiver 0 and ours' stubbed getter rets 0 (row-5
    # seam).  The bind lane's [chitin+0x928] texture-id store lands in
    # the block on both sides.
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))
    # Optional active engine (chitin+0x3c4 -> [engine+4] = CVidMode*) so
    # the exe's inlined CChitin::GetCurrentVideoMode takes its non-NULL
    # arm (0x7a1a16 / 0x7a1af0); ours' stubbed getter rets the same
    # pointer (the getter's own case is c597e00).
    vidmode = blk_alloc(4)
    if inp.get('vm'):
        engine = blk_alloc(8)
        m.uc.mem_write(engine, p('<II', 0x11111111, vidmode))
        m.uc.mem_write(chitin + 0x3C4, p('<I', engine))

    def gl_slot(name):
        ptr = _GL_ORIG[name] if side == 'orig' else addrs['gl_%s_ours' % name]
        m.uc.mem_write(ptr, p('<I', STUB_PAGE + _HK[name]))

    # GL entry points -- __stdcall (callee pops), compared arg-for-arg
    # including the float bit patterns of the quad coords.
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

    # CVidMode::CheckResults3d -- __thiscall(int), callee pops 4.
    # Receiver 0 both sides (unplanted +0x3c4 xor arm / stubbed getter).
    m.add_stub({
        'name': 'CVidMode::CheckResults3d',
        'kind': 'code',
        'addr': EXE_CR if side == 'orig' else addrs['check_ours'],
        'conv': 'thiscall',
        'nargs': 1,
        'pop': 4,
        'arg_masks': [None] * 2,
        'default': {'ret': 0},
    })

    # Bad-char lane (reachable only on a raw NUL byte): exe inlines
    # the message CString default ctor (static 0x8C1758) and calls
    # variadic caller-cleaned Format + dtor; ours calls out-of-line
    # ctor + private FormatPrintf + dtor.  Shapes differ -> all lane
    # stubs inline_ok, compared via GL/write effects alone.
    m.add_stub({
        'name': 'CString::Format',
        'kind': 'code',
        'addr': EXE_FMT if side == 'orig' else addrs['fmt_ours'],
        'conv': 'thiscall',
        'nargs': 3,
        'pop': 0,
        'arg_masks': [None] * 4,
        'default': {'ret': 0},
        'inline_ok': True,
    })
    m.add_stub({
        'name': 'CString::~CString',
        'kind': 'code',
        'addr': EXE_DTOR if side == 'orig' else addrs['dtor_ours'],
        'conv': 'thiscall',
        'nargs': 0,
        'pop': 0,
        'arg_masks': [None],
        'default': {'ret': 0},
        'inline_ok': True,
    })
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gcv_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': vidmode if inp.get('vm') else 0},
                    'inline_ok': True})
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': addrs['scc_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'rets': [0], 'keep_eax': True, 'inline_ok': True})
    return m


def _s(**kw):
    d = {
        's': b'A',
        'x': 100,
        'y': 200,
        'dbl': 0,
        'clip': (0, 0, 1000, 1000),
    }
    d.update(kw)
    return d


SETS = {
    # Atlas: firstGlyph=[0x00,0x41,0xFF...], texIds=[7,0,...]; chars
    # 0x40/0x41 both take slot 1, id 0 (first char only binds), widths
    # 8, coords exact dyads over texSize 256.
    's1-plain': _s(),
    's2-clip-left': _s(clip=(108, 0, 1000, 1000)),
    's3-clip-right': _s(clip=(0, 0, 105, 1000)),
    's4-dblsize': _s(s=b'AA', dbl=1),
    # FINDING A: second glyph's left edge == rClip.right -- exe breaks
    # (jge @0x7a1787), pre-fix ours renders a second (degenerate) quad.
    's5-x-eq-right': _s(s=b'AA', x=0, clip=(0, 0, 8, 1000)),
    # FINDING B: raw NUL -- exe formats the bad-char message (no quad,
    # no x advance); pre-fix ours renders glyph 0xFF with a texture-0
    # rebind (extra glBindTexture + field_13E write + CR).
    's6-nul-badchar': _s(s=b'A\x00B'),
    's7-clip-vert': _s(clip=(0, 190, 1000, 196)),
    # --- task 260: the arms the first seven sets never ran ---
    # Texture scan runs off the end: every m_aFirstGlyph below ch -> index
    # 8.  Exe @0x7a19dd -> 0x7a1a26 `cmp esi,8; je 0x7a1b7d`: no bind,
    # no draw, only the x advance.  Pre-fix ours tested
    # m_aTextureIds[8] (one int past the array) -> field_13E store +
    # glBindTexture + CheckResults3d with the packed first-glyph bytes.
    's8-idx8': _s(s=b'C', fg=(1,) * 8),
    's9-idx8-mid': _s(s=b'A\x43A', fg=(0x00, 0x41) + (2,) * 6),
    's9b-idx8-dbl': _s(s=b'A\x43A', fg=(0x00, 0x41) + (2,) * 6, dbl=1),
    # Second texture id in one line: rebind + a second bind-lane
    # CheckResults3d (@0x7a19e9 `je` not taken); same id behind another
    # first-glyph slot -> no rebind.
    's10-rebind': _s(s=b'A\x42\x43A', tex=(7, 3, 5, 0, 0, 0, 0, 0)),
    # Texture id -1 equals the initial nTextureId: the exe skips the
    # bind for the first glyph (@0x7a19e9 `je`) and draws unbound.
    's11-tex-m1': _s(s=b'AA', tex=(0xFFFFFFFF,) * 8),  # id -1
    # Skip-left loop, second round and its count exit.
    's12-skip2': _s(s=b'AAAAA', clip=(117, 0, 1000, 1000)),
    's13-skip-all': _s(s=b'AA', clip=(117, 0, 1000, 1000)),
    's14-nul-skip': _s(s=b'\x00AA', clip=(108, 0, 1000, 1000)),
    's15-empty': _s(s=b''),
    's16-skip-zero-w': _s(s=b'\x43AA', clip=(108, 0, 1000, 1000),
                         w={0x42: 0}),
    # Double size with all four crops in one line (odd quotients 9/2,
    # 7/2, 4/2, 18/2).
    's17-dbl-clip4': _s(s=b'AA', dbl=1, clip=(109, 180, 125, 190)),
    # Early-outs and their edges (jg / jl: equal is drawn).
    's18-out-bottom': _s(clip=(0, 0, 1000, 187)),
    's18b-out-top': _s(clip=(0, 205, 1000, 1000)),
    's18c-dbl-out-bottom': _s(dbl=1, clip=(0, 0, 1000, 175)),
    's18d-dbl-out-top': _s(dbl=1, clip=(0, 209, 1000, 1000)),
    's19-top-eq': _s(clip=(0, 204, 1000, 204)),
    's19b-bottom-eq': _s(clip=(0, 0, 1000, 188)),
    # Main loop break before the first glyph (x == rClip.right).
    's20-right-eq-entry': _s(clip=(0, 0, 100, 1000)),
    's21-x-neg': _s(x=-5, clip=(-3, 0, 1000, 1000)),
    's21b-x-neg-skip': _s(s=b'AAA', x=-5, clip=(-1, 0, 1000, 1000)),
    # Zero-width glyph: x2 == x1, no advance, next glyph on the same x.
    's22-width0': _s(s=b'AC\x43A', w={0x42: 0}),
    's23-nul-dbl': _s(s=b'A\x00A', dbl=1),
    # Ten glyphs: skip-left once, nine rounds of the main loop.
    's24-many': _s(s=b'ABCDEFGHIJ'),
    # Other font metrics through the vertical crop (odd quotient).
    's25-tall': _s(fh=40, bl=30, clip=(0, 0, 1000, 195)),
    # Active engine planted: both CheckResults3d calls go through the
    # inlined getter's non-NULL arm (receiver = pActiveEngine->pVidMode).
    's26-vmode': _s(s=b'AA', vm=1),
}
