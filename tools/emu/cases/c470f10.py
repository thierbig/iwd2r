"""0x470F10 CGameArea::GetTintColor(this, const CPoint& pt, BYTE listType) -> COLORREF

Evidence docs/evidence/470F10.md; listing /tmp/task-89-t3b11/x470F10.txt
(end 0x471628; ours src/CGameArea.cpp:3504, body 0x52E260, `ret 8`).
Tint pipeline: white exits when listType's LOW BYTE == [0x84C50E]
(flight, byte value 2) or pRes == NULL (exe 0x470f4a/0x470f4f->
0x470f6e `mov eax,0xffffff`+`ret 8`; ours 0x52e29f/0x52e2ab->
0x52e6b3 `mov $0xffffff`).  Otherwise code = 1, overridden by
[this+0x626] when [this+0x624] & 0x40 (exe; ours CInfinity
m_renderDayNightCode/m_areaType, resolved live); the
DAY bit (code & [0x851930], value 1) drives 4 CVidBitmap::GetPixelColor
probes into a zeroed 16-byte corner array on the frame (c0..c3 at
esp+0x14/0x1c/0x24/0x2c), the NIGHT bit (code & [0x851931], value 2)
drives 4 more into a second array when m_pbmLumNight (exe [this+0x318];
ours m_pbmLumNight, resolved live) is non-NULL; call args are
[&RGBQUAD, trunc(pt.x/16),
trunc(pt.y/12), bLoaded=1] -- x via cdq/and 0xf/sar 4, y via the
0x2AAAAAAB magic (imul; sar edx,1 == 2^33/12, sign-fix = trunc toward
zero) -- identical on ours (cltd/idiv 0x10, idiv 0xc).  A probe miss
(ret 0) copies corner0 over the written corner (all 8 arms).  Blend:
with both bits, out = (night*(255-i) + day*i) >> 8 per channel, i =
[this+0x628] (ours +0x5EC); day-only returns day corners; night-only
returns the night corners -- the exe lerps the night slots directly in
its dedicated 0x4714cd tail (n0..n3 = esp+0x34/0x3c/0x44/0x4c), no
night->day copy; ours copies night[] over corners[] then shares the
lerp -- same math.  Night with a
NULL nightbm converges to the global-tint chain -- g_pBaldurChitin
(0x8CF6DC exe / mapped ours) -> engine ([this+pActiveEngine]; exe
+0x3C4, ours resolved live) -> [engine+4] vmode ->
CVidMode::GetGlobalTintColor ECX --
and returns its EAX directly (exe 0x4715ec `test al,al` re-converges the
night-bit-clear arm into the blend at 0x471372, the NULL arm falls
through to the chain at 0x471609; ours 0x52e362).  Bilinear touches only
corner bytes 0..2 on both sides, so scripted 4-byte stub writes fully
define every read.

Layout seams per binary: exe frozen from the listing (pRes 0x302,
areaType 0x624, code 0x626, nightbm 0x318, intensity 0x628, engine
+0x3C4); ours resolved live in build() from the build PDB (c509730
precedent) -- pRes = m_bmLum + CVidBitmap::pRes, areaType/code/
intensity = m_cInfinity + CInfinity m_areaType/m_renderDayNightCode/
m_dayLightIntensity, nightbm = m_pbmLumNight, engine = CBaldurChitin::
pActiveEngine, g_pBaldurChitin via the map -- so a main layout change
no longer rots the fixture (the pre-fix ours literals 0x2D0/0x5E8/
0x5EA/0x2E4/0x5EC/+0x1EC were build-specific and drifted).

Stubbed: GetPixelColor (thiscall, pop 16, raw = [this+m_bmLum, &RGBQUAD,
nX, nY, bLoaded]; idx0/idx1 masked, so the per-side m_bmLum this
pointer and frame addresses need no plant; bLoaded compared as a byte)
and GetGlobalTintColor
(nargs 0, ECX = the shared vmode block, full width).  Sampling sets
script EVERY call: 'rets' plus lockstep 'rets_writes' [(0, [b|g<<8|r<<16])]
-- the synthetic RGBQUAD write lands through the &corner stack arg on
both sides, and the miss arms overwrite it with corner0 symmetrically.

Not driven (documented divergence): (a) code byte with neither bit set
(incl. 0) -- the exe bilinearly reads uninitialized stack garbage, ours
reads the zero-initialized corners; (b) engine NULL -- the exe's ECX=0
GetGlobalTintColor arm (0x471618) faults too: 0x799F70 is
`mov eax,[ecx+0xa4]; ret`, so it derefs [0+0xa4]; ours faults at the
[0+4] pVidMode read -- both crash, ours a few instructions earlier;
(c) chitin NULL -- both sides fault on the unmapped read.
Day call1's result is used without a miss test on both sides (exe
0x470fcb; ours 0x52e2e6), so its rets entry is shape-only.

MEASURED (oracle emu, 2026-12-03): see docs/evidence/470F10.md.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameArea::GetTintColor',
    'short': 'GameArea::GetTint',
    'exe': 0x470F10,
    'ours': 'CGameArea::GetTintColor',
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0x640,
    'members': ('m_bmLum', 'm_pbmLumNight'),
    'field_mapped': True,
    'extra': {
        'getpixel_orig': 0x7B2F60,
        'getpixel_ours': ('map', '?GetPixelColor@CVidBitmap@@'
                          'QAEHAAURGBQUAD@@HHH@Z'),
        'tint_orig': 0x799F70,
        'tint_ours': ('map', '?GetGlobalTintColor@CVidMode@@QAEIXZ'),
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'u32',
}

# exe-side layout seams, frozen listing literals.
_OFF_EXE = {'pRes': 0x302, 'areaType': 0x624, 'code': 0x626,
            'nightbm': 0x318, 'intensity': 0x628}
_EXE_G_CHITIN = 0x8CF6DC                  # g_pBaldurChitin slot
_EXE_ENG_OFF = 0x3C4                      # chitin -> pActiveEngine

# distinct per-corner colors, X byte 0 (bilinear reads bytes 0..2 only)
_DAY = (0x010203, 0x040506, 0x070809, 0x0A0B0C)
_NIGHT = (0x101112, 0x131415, 0x161718, 0x191A1B)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same addresses on both sides
    # per-image layout seams: exe frozen, ours live from the build PDB
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ga = layout.our_offsets(pdb, 'CGameArea')
        inf = ga['m_cInfinity'][0]
        ci = layout.our_offsets(pdb, 'CInfinity')
        off = {'pRes': ga['m_bmLum'][0]
               + layout.our_offsets(pdb, 'CVidBitmap')['pRes'][0],
               'areaType': inf + ci['m_areaType'][0],
               'code': inf + ci['m_renderDayNightCode'][0],
               'nightbm': ga['m_pbmLumNight'][0],
               'intensity': inf + ci['m_dayLightIntensity'][0]}
        eng_off = layout.our_offsets(
            pdb, 'CBaldurChitin')['pActiveEngine'][0]
        g_chitin = addrs['chitin_ours']
    else:
        off = _OFF_EXE
        eng_off = _EXE_ENG_OFF
        g_chitin = _EXE_G_CHITIN
    this = blk_alloc(CASE['this_size'])
    pt = blk_alloc(8)
    lt = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pt', pt, 8, 'ref'), ('listType', lt, 4, 'val')])
    m.uc.mem_write(pt, struct.pack('<ii', inp.get('px', 8), inp.get('py', 6)))
    m.uc.mem_write(lt, struct.pack('<I', inp.get('listtype', 0)))
    m.uc.mem_write(this + off['areaType'],
                   struct.pack('<I', inp.get('area_type', 0)))
    m.uc.mem_write(this + off['intensity'],
                   struct.pack('<I', inp.get('intensity', 128) & 0xFF))
    pres = inp.get('pres', 1)
    if pres:
        m.uc.mem_write(this + off['pRes'], struct.pack('<I', pres))
    m.uc.mem_write(this + off['code'],
                   struct.pack('<I', inp.get('code', 1) & 0xFF))
    if not inp.get('night_null'):
        m.uc.mem_write(this + off['nightbm'],
                       struct.pack('<I', inp.get('nightbm', 1)))
    # night-NULL chain: g_pBaldurChitin -> engine -> vmode; both
    # chitin->engine offsets seeded so per-side reads converge
    chitin = blk_alloc(0x400)
    engine = blk_alloc(8)
    vmode = blk_alloc(0xC8)
    m.uc.mem_write(g_chitin, struct.pack('<I', chitin))
    m.uc.mem_write(chitin + eng_off, struct.pack('<I', engine))
    m.uc.mem_write(engine + 4, struct.pack('<I', vmode))

    gp = {'name': 'CVidBitmap::GetPixelColor', 'kind': 'code',
          'addr': addrs['getpixel_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # raw = [this+m_bmLum, &RGBQUAD, nX, nY, bLoaded]
          'arg_masks': [0, 0, None, None, 0xFF],
          'default': {'ret': 0}}
    gt = {'name': 'CVidMode::GetGlobalTintColor', 'kind': 'code',
          'addr': addrs['tint_' + side], 'conv': 'thiscall',
          'nargs': 0, 'pop': 0,
          'arg_masks': [None],
          'default': {'ret': inp.get('tint', 0xFFFFFF)}}
    day = inp.get('day')
    night = inp.get('night')
    if day is not None or night is not None:
        rets, writes = [], []
        for seq, pal in ((day, _DAY), (night, _NIGHT)):
            if seq is None:
                continue
            for i, r in enumerate(seq):
                rets.append(r)
                writes.append([(0, [pal[i]])])
        gp['rets'] = rets
        gp['rets_writes'] = writes
    m.add_stub(gp)
    m.add_stub(gt)
    return m


SETS = {
    # no pixel calls: flight byte match -> 0xFFFFFF
    'flight-white': dict(listtype=2),
    # listType 0x102: only the LOW byte reaches the flight compare
    'flight-byte-truncation': dict(listtype=0x102),
    # NULL pRes -> 0xFFFFFF, no calls
    'pres-null-white': dict(pres=0),
    # areaType bit clear -> code = global default 1 -> 4 day probes
    'default-code-day': dict(day=[1, 1, 1, 1]),
    # same with the bit set and the code byte explicitly 1
    'explicit-code-day': dict(area_type=0x40, code=1, day=[1, 1, 1, 1]),
    # night bit only -> 4 night probes
    'night-only': dict(area_type=0x40, code=2, night=[1, 1, 1, 1]),
    # both bits -> 8 probes + intensity blend
    'daynight-blend': dict(area_type=0x40, code=3,
                           day=[1, 1, 1, 1], night=[1, 1, 1, 1]),
    # blend edges: i=0 -> night corners, i=255 -> day corners
    'blend-intensity-0': dict(area_type=0x40, code=3, intensity=0,
                              day=[1, 1, 1, 1], night=[1, 1, 1, 1]),
    'blend-intensity-255': dict(area_type=0x40, code=3, intensity=255,
                                day=[1, 1, 1, 1], night=[1, 1, 1, 1]),
    # miss arms: a 0 ret copies corner0 over the written corner
    'day-miss-fallback': dict(day=[1, 0, 1, 1]),
    'night-miss-fallback': dict(area_type=0x40, code=2, night=[0, 1, 0, 1]),
    # every probe misses -> all corners = corner0 of their array
    'all-miss-blend': dict(area_type=0x40, code=3,
                           day=[0, 0, 0, 0], night=[0, 0, 0, 0]),
    # NULL nightbm with the night bit -> global-tint chain, 0 GPC calls
    'tint-night-null': dict(area_type=0x40, code=2, night_null=1,
                            tint=0x1E3779),
    # NULL nightbm with BOTH bits: 4 day probes then the tint chain
    'tint-night-null-blend': dict(area_type=0x40, code=3, night_null=1,
                                  day=[1, 1, 1, 1], tint=0x2C4A88),
    # pt edges through the day path (x/16, y/12 truncation)
    'pt-origin': dict(px=0, py=0, day=[1, 1, 1, 1]),
    'pt-negative': dict(px=-5, py=-3, day=[1, 1, 1, 1]),
    'pt-fraction-max': dict(px=15, py=11, day=[1, 1, 1, 1]),
    'pt-fraction-min': dict(px=16, py=12, day=[1, 1, 1, 1]),
    'pt-large': dict(px=1000, py=600, day=[1, 1, 1, 1]),
    # bilinear mid-point through the full blend (8 distinct corners)
    'bilinear-mid-blend': dict(area_type=0x40, code=3, px=8, py=6,
                               day=[1, 1, 1, 1], night=[1, 1, 1, 1]),
}
