"""0x581520 CProjectile8515DC::Render (item 00RING23's beam): the original's
body is the Scorcher's Render 0x57B780 once more (its assert says line 3167), so
this drives it with the fixture of c57b780, plus sets of its own.

The eight sets of the fixture are shared as they are (S1-S8).  The sets below
were added by the second read (whole listing 0x581520-0x5818E6 against
src/CProjectile.cpp:6865 and our compiled 0x70AC60):

* the direction word is compared SIGNED in the original (cmp ax,cx / jle at
  0x581559-0x581570, 0x58158A-0x58158D, 0x581597-0x58159A for the flags, and
  again per segment at 0x5816AA, 0x5816D7, 0x5816EC for gcBounds); ours
  compared the WORD unsigned (cmp cx,di / jae at 0x70ACA8-0x70ACAB ...) so a
  negative direction (>= 0x8000) mirrored and flipped the frame in ours and
  not in the original: S9 (0xFFFF) and S10 (0x8000) were DIFF before the fix
  (dwFlags and the FXRenderClippingPolys rect differ), and the DIR_N / DIR_W+1
  / DIR_E+1 edges S11-S13 bound it;
* S14: the point outside the viewport (fx 5000 > right 2000): the original's
  USER32::IsRectEmpty is fed the 1 it gives there ('ire') and must skip the FX
  chain (jne 0x5818C0) like ours' inline check;
* S15/S16: the deltaZ drift clamp taken (step >= m_deltaZ: cmp/jge at
  0x5818A0-0x5818A2; step >= -m_deltaZ: cmp/jge at 0x5818B2-0x5818B4) --
  every earlier set had |deltaZ| above the number of segments, or equal
  values on both arms;
* S17: a real walk (m_deltaX = -15 << EXACT_SCALE(10), so x goes 585/570/555/
  540 instead of collapsing to 0) and a negative y product whose *3/4 is not
  exact (-1366 * 3 = -4098: / 4 truncates toward zero at 0x581882-0x581888,
  -1024 >> 10 = -1 where a floor would give -2);
* S18: negative point and negative walk inside a viewport set around the
  origin (nCurrentX/Y -2000): the tile goes -33, -34, -35 through idiv at
  0x581667/0x581680 and movsx at 0x58168A, and the three segments render;
* S19: 255 segments (BYTE index against the BYTE count, jb 0x5818D6), the
  viewport tall enough (rViewPort 2000 x 4000 from y -2000) to hold the whole
  trail, which drifts from y 702 down to -38 and from x 600 to -3;
* S20: a trail that leaves the viewport midway (x 1700, 1900 inside; 2100,
  2300 past right 2000): IsRectEmpty is fed 0, 0, 1, 1 per call
  ('ire_seq').  A skipped segment neither renders nor walks: je 0x581695 and
  jne 0x58176D both land on 0x5818C0, past the walk at 0x581827-0x5818BE,
  like ours' continue;
* S21: m_deltaZ = INT_MIN: neg eax at 0x5818B0 leaves INT_MIN, the SIGNED
  cmp edi,eax / jge at 0x5818B2-0x5818B4 lets it through, and both sides add
  INT_MIN (the y word wraps; round 2 asks for tile 0x20 where round 1 asked
  for 0x2B2) and then skip it as outside the viewport ('ire_seq' 0, 1);
* S22: the tile wraps in 16 bits (imul bp, m_nWidth at 0x581677, movsx at
  0x58168A): y/32 * 32 = 200000 -> 3392, tile 3410 = 0xD52.

NOT TESTED: the assert arm (pVidMode == NULL); the bodies of every callee
(all stubs; GetHeightOffset answers one value per set); ours' inline
IntersectRect / IsRectEmpty are never compared against USER32 itself -- the
original's three USER32 calls are stubs that the set feeds 'ire' / 'ire_seq',
i.e. the answer the set's geometry gives, so only ours' inline check is
driven by the real rects.
"""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('c57b780_for_581520', Path(__file__).with_name('c57b780.py'))
_scorcher = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_scorcher)
_s = _scorcher._s

CASE = _scorcher.CASE
CASE.update({
    'name': 'CProjectile8515DC::Render',
    'short': '8515DC::Render',
    'exe': 0x581520,
    'ours': ('map', '?Render@CProjectile8515DC@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z'),
    'this_class': 'CProjectile8515DC',
    'this_size': 0x2B6,
})
build = _scorcher.build
SETS = dict(_scorcher.SETS)
SETS.update({
    'S9-dir-negative': _s(dir=0xFFFF, seg=2),
    'S10-dir-8000': _s(dir=0x8000, seg=1),
    'S11-dir-n-edge': _s(dir=8, seg=2),
    'S12-dir-w-plus-1': _s(dir=5, seg=2),
    'S13-dir-e-plus-1': _s(dir=13, seg=2),
    'S14-point-outside-viewport': _s(px=5000, seg=3, ire=1),
    'S15-dz-up-clamp': _s(dz=3, seg=5),
    'S16-dz-down-clamp': _s(dz=-2, seg=4),
    'S17-real-walk-trunc-y': _s(dx=-15360, dy=0, ex=614700, ey=-1366, seg=4),
    'S18-negative-point-walk': _s(px=-40, py=-30, gho=-5, dir=12, dx=-40960,
                                  dy=-10240, ex=-40960, ey=-30720, seg=3,
                                  ncx=-2000, ncy=-2000, vr=4000, vb=4000),
    'S19-255-segments': _s(seg=255, ncy=-2000, vb=4000),
    'S20-leaves-viewport-midway': _s(px=1700, ex=1700 << 10, dx=200 << 10,
                                     dy=0, ey=0, dz=0, seg=4,
                                     ire_seq=(0, 0, 1, 1)),
    'S21-dz-int-min': _s(dz=-0x80000000, seg=2, ire_seq=(0, 1)),
    'S22-tile-wrap': _s(py=200000, vb=300000),
})
