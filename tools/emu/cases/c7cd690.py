# Emu case: CVidBitmap::BltBmp24To32 (exe 0x7CD690).
#
# Body shape (exe, listing-verified 0x7CD690-0x7CD85C): frame setup;
# eax = [ebp+0x14] = &bmpSize 0x7CD69C; edi = cy [eax+4] 0x7CD69F;
# ecx = cx [eax] -> [ebp-8] 0x7CD6A1-A8; the ONLY global deref:
# g_pChitin [0x8CF6D8] 0x7CD6AA -> [+0x3C4] = pActiveEngine 0x7CD6AE
# (test/je NULL) -> [+4] = pVidMode 0x7CD6B8 -- the exe INLINED
# CChitin::GetCurrentVideoMode (ours keeps it out-of-line at
# src/CChitin.cpp:2437 and CALLS it; both shapes read the same chain,
# and ours' call runs real code that only READS, so no stub and no
# stream difference). Mode shift fields are read as BYTES: dl = byte
# [mode+0xAA] (r) -> [ebp-2], byte [mode+0xAE] (g) -> [ebp-1], byte
# [mode+0xB2] (b) -> [ebp+0x17]; ours reads the same fields as DWORDs
# (m_dwRBitShift/m_dwGBitShift/m_dwBBitShift) -- equivalent here: the
# seeded shift values are < 32 and x86 masks the cl of shl/shr to 5
# bits, so byte-read vs dword-read produce identical shifts. flags
# test al,1 at 0x7CD6DD splits the arms.
#
# KEYED ARM (dwFlags & 1): row advance precomputed
# [ebp+0xC] = sar eax,2 + cx = floor(lPitch/4) + cx 0x7CD6E8-0x7CD6EF
# (sar = FLOOR division, signed); loops are PRE-CHECKED (test
# edi,edi/jle cy 0x7CD702, test ecx,ecx/jle cx 0x7CD707) so cx=0 and
# cy=0 are drivable on this arm. Per pixel: r=data[2], g=data[1],
# b=data[0]; green-key skip when r==0 && g==0xFF && b==0 0x7CD70C-B
# (skip the write, still advance); shadow when (flags & 4) != 0 &&
# r==0 && g==0 && b==0 0x7CD731: a = byte [0x85E6F2] = 0x80 0x7CD743
# (static verified 0x80 in docs/evidence/7CD870.md; ours hardcodes
# 128 -- same value) and r/g/b = ((dest >> shift) >> 1) & 0x7F read
# from the CURRENT surface dword; else a = 0xFF. Store
# (a<<24)|(b<<bShift)|(g<<gShift)|(r<<rShift) 0x7CD77E-BC. Row tail
# 0x7CD7D1-DB: neg [ebp+0xC]; lea edi,[edi+edx*4] = edi -=
# 4*(floor(lPitch/4) + cx) bytes (the inner loop already added 4*cx).
#
# UNKEYED ARM (0x7CD7FE): row advance [ebp+0xC] = lea ecx,[eax+ecx*4]
# = lPitch + cx*4 BYTES (no division at all); loops are DO-WHILE (dec
# [ebp-8]/jne inner 0x7CD844-47, dec [ebp-0x1C]/jne outer 0x7CD84E),
# so cx=0 or cy=0 runs 2^32 iterations (un-drivable, would fault) --
# every unkeyed set below keeps cx>=1 AND cy>=1; ours compiles
# pre-checked loops for both arms, a documented dead-behavior seam.
# Store (r<<rShift)|(g<<gShift)|(b<<bShift), no alpha byte. Row tail
# 0x7CD849: sub edi,[ebp+0xC] = BYTE subtraction of lPitch + cx*4.
#
# FINDINGS (both fixed in src/CVidBitmap.cpp, confirmed by write-seq
# diff before the fix): ours had transcribed BOTH row tails as
# "pSurface += -bmpSize.cx - lPitch / 4;" -- DWORD-typed TRUNC
# division = -4*(cx + trunc(lPitch/4)) bytes.
# (1) unkeyed (FIXED): exe byte math means the per-row net is exactly
# -lPitch bytes for ANY lPitch; ours was -4*trunc(lPitch/4), wrong
# whenever lPitch%4 != 0. u2x2-pitch18 first ran EQUAL(state) with the
# write-seq diff showing orig row-1 dwords at P0-18/P0-14 (exe net
# -26/row) vs ours at P0-16/P0-12 (-24/row), same values. NOTE: the
# surface writes are region 'other', which final_state never replays,
# so this class of divergence surfaces ONLY in the write-seq diff
# (run --verbose), not as a DIFF verdict. Fixed per 0x7CD7FE (lea ecx,
# [eax + ecx*4] = lPitch + cx*4 bytes) + 0x7CD849 (sub edi, [ebp+0xC])
# -- the same byte-math form already fixed in BltBmp8To32.
# (2) keyed (FIXED): exe floor-divides the pitch (0x7CD6E8 sar eax, 2
# + tail 0x7CD7D1-0x7CD7DB steps -cx-floor dwords); ours truncated
# toward zero. EQUAL for lPitch >= 0 (incl. k2x2-pitch18) but differs
# for negative lPitch: u2x2-negpitch / k2x2-negpitch ran EQUAL(state)
# with orig row-1 at P0+20/P0+24 (net +20/row = -4*floor(-4.5)) vs
# ours at P0+16/P0+20. Fixed to the arithmetic shift lPitch >> 2
# (sar on MSVC/GCC x86 = floor for negative LONG).
# Sets u2x2-pitch18 / u2x2-negpitch / k2x2-negpitch pin both tails;
# the rest pin the equal bulk behavior.
#
# Surface reach: pSurface starts mid-buffer (sbuf+0x400); positive
# pitch rows walk backward, max reach (cy-1)*lPitch + 4*cx <= 48;
# negative-pitch sets (cy 2) walk forward, max reach (cy-1)*20 + 8
# <= 48 -- all inside the 0x800 block on both lanes. The buffer is
# pre-seeded with a deterministic pattern so the shadow arm halves
# real nonzero destination pixels on both lanes identically.
#
# No callees are stubbed: the exe makes zero calls in this function
# and ours makes exactly one (the real GetCurrentVideoMode). The
# g_pChitin chain is seeded per side: exe literals 0x8CF6D8 /
# +0x3C4 / +4 / +0xAA/+0xAE/+0xB2 (frozen listing addresses); ours
# map-resolves ?g_pChitin@@3PAVCChitin@@A and reads the offsets live
# via layout.nested_offset (CChitin.pActiveEngine, CWarp.pVidMode,
# CVidMode.m_dw*BitShift).

from pathlib import Path

EXE = {
    # exe literals (frozen, listing-verified this session)
    'gpchitin': 0x8CF6D8,  # CChitin* g_pChitin
    'eng': 0x3C4,          # CChitin::pActiveEngine (CWarp*)
    'pvm': 0x4,            # CWarp::pVidMode (CVidMode*)
    'rsh': 0xAA,           # CVidMode::m_dwRBitShift (byte-read)
    'gsh': 0xAE,           # CVidMode::m_dwGBitShift (byte-read)
    'bsh': 0xB2,           # CVidMode::m_dwBBitShift (byte-read)
}

OURS = {
    'gpchitin': ('map', '?g_pChitin@@3PAVCChitin@@A'),
}

_OFFS = {}


def _offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'orig':
        o = {k: EXE[k] for k in ('eng', 'pvm', 'rsh', 'gsh', 'bsh')}
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        o = {
            'eng': layout.nested_offset(pdb, 'CChitin', ('pActiveEngine',)),
            'pvm': layout.nested_offset(pdb, 'CWarp', ('pVidMode',)),
            'rsh': layout.nested_offset(pdb, 'CVidMode', ('m_dwRBitShift',)),
            'gsh': layout.nested_offset(pdb, 'CVidMode', ('m_dwGBitShift',)),
            'bsh': layout.nested_offset(pdb, 'CVidMode', ('m_dwBBitShift',)),
        }
    _OFFS[side] = o
    return o


CASE = {
    'name': 'CVidBitmap::BltBmp24To32',
    'short': 'CVidBitmap::BltBmp24To32',
    'exe': 0x7CD690,
    'ours': ('map', '?BltBmp24To32@CVidBitmap@@QAEHPAIHPAEABVCSize@@HI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xBA,        # CVidBitmap (never dereferenced here)
    'members': (),
    'field_mapped': False,
    'extra': {'gpchitin_orig': EXE['gpchitin'],
              'gpchitin_ours': OURS['gpchitin']},
    'returns': 'u32',         # eax = 1 both lanes (exe 0x7CD858)
    'vptr_norm': False,       # `this` never touched; no own-image writes
    'image': [],
}

# Keyed sets may use cx=0/cy=0 (exe keyed loops are pre-checked);
# unkeyed sets keep cx>=1 AND cy>=1 (exe unkeyed loops are do-while).
# pixels: list of (pixel_index, b, g, r) patches over the deterministic
# source fill; shifts are the seeded CVidMode values (< 32).
SETS = {
    'u2x2':          {'cx': 2, 'cy': 2, 'pitch': 8,   'jump': 0,
                      'flags': 0, 'rsh': 16, 'gsh': 8, 'bsh': 0},
    'u3x2-jump':     {'cx': 3, 'cy': 2, 'pitch': 12,  'jump': 3,
                      'flags': 0, 'rsh': 11, 'gsh': 5, 'bsh': 0},
    'u2x2-pitch18':  {'cx': 2, 'cy': 2, 'pitch': 18,  'jump': 0,
                      'flags': 0, 'rsh': 16, 'gsh': 8, 'bsh': 0},
    'u2x2-negpitch': {'cx': 2, 'cy': 2, 'pitch': -18, 'jump': 0,
                      'flags': 0, 'rsh': 16, 'gsh': 8, 'bsh': 0},
    'k2x2':          {'cx': 2, 'cy': 2, 'pitch': 8,   'jump': 0,
                      'flags': 1, 'rsh': 16, 'gsh': 8, 'bsh': 0,
                      'pixels': [(0, 0, 255, 0)]},       # green-key skip
    'k2x2-shadow':   {'cx': 2, 'cy': 2, 'pitch': 8,   'jump': 0,
                      'flags': 5, 'rsh': 16, 'gsh': 8, 'bsh': 0,
                      'pixels': [(0, 0, 0, 0),           # shadow arm
                                 (1, 0, 255, 0)]},       # green-key skip
    'k2x2-noshadow': {'cx': 2, 'cy': 2, 'pitch': 8,   'jump': 0,
                      'flags': 1, 'rsh': 16, 'gsh': 8, 'bsh': 0,
                      'pixels': [(0, 0, 0, 0)]},         # black, a=0xFF
    'k2x2-pitch18':  {'cx': 2, 'cy': 2, 'pitch': 18,  'jump': 0,
                      'flags': 1, 'rsh': 16, 'gsh': 8, 'bsh': 0},
    'k2x2-negpitch': {'cx': 2, 'cy': 2, 'pitch': -18, 'jump': 0,
                      'flags': 1, 'rsh': 16, 'gsh': 8, 'bsh': 0},
    'k-cx0':         {'cx': 0, 'cy': 1, 'pitch': 8,   'jump': 0,
                      'flags': 1, 'rsh': 16, 'gsh': 8, 'bsh': 0},
    'k-cy0':         {'cx': 2, 'cy': 0, 'pitch': 8,   'jump': 0,
                      'flags': 1, 'rsh': 16, 'gsh': 8, 'bsh': 0},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    suffix = '_orig' if side == 'orig' else '_ours'
    o = _offsets(side, pe)
    gpchitin = addrs['gpchitin' + suffix]

    chitin = blk_alloc(0x400)     # CChitin block (eng slot at ~0x3C4)
    eng = blk_alloc(0x10)         # CWarp block (pVidMode at +4)
    mode = blk_alloc(0x100)       # CVidMode block (shift fields <= +0xB5)
    this = blk_alloc(CASE['this_size'])
    sbuf = blk_alloc(0x800)       # surface span
    dbuf = blk_alloc(0x400)       # source bytes (3*cx + jump per row)
    surf_cell = blk_alloc(4)      # arg: pSurface (pointer cell, 'val')
    pitch_cell = blk_alloc(4)
    data_cell = blk_alloc(4)      # arg: pData (pointer cell, 'val')
    sz = blk_alloc(8)             # const CSize& bmpSize
    jump_cell = blk_alloc(4)
    flags_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('surface', surf_cell, 4, 'val'),
                 ('pitch', pitch_cell, 4, 'val'),
                 ('data', data_cell, 4, 'val'),
                 ('size', sz, 8, 'ref'),
                 ('jump', jump_cell, 4, 'val'),
                 ('flags', flags_cell, 4, 'val')])

    import struct

    # g_pChitin -> pActiveEngine -> pVidMode chain. The exe inlines the
    # reads (0x7CD6AA/0x7CD6AE/0x7CD6B8); ours calls its real
    # out-of-line GetCurrentVideoMode (src/CChitin.cpp:2437). Offsets
    # are per-side: exe literals above, ours live via layout.
    m.uc.mem_write(gpchitin, struct.pack('<I', chitin))
    m.uc.mem_write(chitin + o['eng'], struct.pack('<I', eng))
    m.uc.mem_write(eng + o['pvm'], struct.pack('<I', mode))
    # shift fields: DWORD seed so ours' dword reads and the exe's byte
    # reads see the same value (< 32)
    m.uc.mem_write(mode + o['rsh'], struct.pack('<I', inp['rsh']))
    m.uc.mem_write(mode + o['gsh'], struct.pack('<I', inp['gsh']))
    m.uc.mem_write(mode + o['bsh'], struct.pack('<I', inp['bsh']))

    m.uc.mem_write(surf_cell, struct.pack('<I', sbuf + 0x400))
    m.uc.mem_write(data_cell, struct.pack('<I', dbuf))
    m.uc.mem_write(sz, struct.pack('<ii', inp['cx'], inp['cy']))
    m.uc.mem_write(pitch_cell, struct.pack('<i', inp['pitch']))
    m.uc.mem_write(jump_cell, struct.pack('<i', inp['jump']))
    m.uc.mem_write(flags_cell, struct.pack('<I', inp['flags']))
    # deterministic source bytes -> BGR triples, then per-set patches
    data = bytearray((i * 37 + 11) & 0xFF for i in range(0x400))
    for idx, b, g, r in inp.get('pixels', ()):
        data[idx * 3:idx * 3 + 3] = bytes((b, g, r))
    m.uc.mem_write(dbuf, bytes(data))
    # deterministic destination pattern: the shadow arm halves real
    # nonzero pixels on both lanes identically
    m.uc.mem_write(sbuf, bytes((i * 13 + 5) & 0xFF for i in range(0x800)))

    return m
