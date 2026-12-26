"""0x5D1750 CInfinity::SetCurrentWeather -- differential emu case.

exe: thiscall, ret 0x10, (COLORREF rgbOvercast, SHORT nWeather,
INT nWeatherLevel, INT nLightningFrequency).  Listing
/tmp/task113/5D1750.asm; ours src/CInfinity.cpp:3529-3558
`// 0x5D1750`.  Shape: [ecx+0x1AE] = rgbOvercast FIRST, then a
movsx (SHORT) + sub/dec switch on nWeather:

  case 0 (0x5D17BC): [ecx+0x11C] nCurrentLightningFrequency = 0;
      [ecx+0x140] nTimeToNextThunder = -1; [ecx+0x12C]
      nNextRainLevel = nWeatherLevel.
  case 1 (0x5D1778): [ecx+0x120] nNextLightningFrequency = freq;
      freq != 0 -> 0x5D17A3: [ecx+0x11C] = freq, [ecx+0x140] = 0;
      freq == 0 -> 0x5D1786: [ecx+0x11C] = 0, [ecx+0x1A0]
      m_bStopLightning = 1.  Both: [ecx+0x12C] nNextRainLevel =
      nWeatherLevel.
  case 2 (0x5D176B): [ecx+0x130] nCurrentSnowLevel =
      nWeatherLevel.
  default (nWeather not 0/1/2, incl. negatives via movsx):
      falls to 0x5D17D6 ret, nothing written.

All seven stores are CInfinity member writes (no globals, no
calls, no stubs needed).  Ours matches arm-for-arm and store-for-
store in the same order; ours' header pins the same offsets
(0x11C/0x120/0x12C/0x130/0x140/0x1A0/0x1AE) and the case reads
ours' live via the PDB layout with field_mapped translation.

Fixture: bare CInfinity this (0x2B0 bytes), no other state.

Sets:
  A-rain        w=0,  rgb=0x804020, level=5, freq=9
  B-lightning   w=1,  freq=7   (nNextLightningFrequency AND
                nCurrentLightningFrequency = 7, thunder = 0)
  C-lightning-stop w=1, freq=0 (stop flag 0x1A0 = 1, current = 0)
  D-snow        w=2,  level=3
  E-default     w=3   (rgb write only)
  F-negative    w=-1  (movsx keeps it negative -> default arm)
"""

CASE = {
    'name': 'CInfinity::SetCurrentWeather',
    'short': 'SetCurrentWeather: rgbOvercast store + nWeather '
             'switch (rain / lightning / lightning-stop / snow / '
             'default)',
    'exe': 0x5D1750,
    'ours': 'CInfinity::SetCurrentWeather',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x2B0,
    'members': ('m_rgbOverCastGlobalLighting',
                'nCurrentLightningFrequency', 'nNextLightningFrequency',
                'nNextRainLevel', 'nCurrentSnowLevel',
                'nTimeToNextThunder', 'm_bStopLightning'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {},        # no stubs: pure member-store body
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    rgb = blk_alloc(4)
    w = blk_alloc(4)
    lvl = blk_alloc(4)
    fr = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('rgbOvercast', rgb, 4, 'val'),
                 ('nWeather', w, 4, 'val'),
                 ('nWeatherLevel', lvl, 4, 'val'),
                 ('nLightningFrequency', fr, 4, 'val')])
    m.set_arg('rgbOvercast', 0, p('<I', inp['rgb']))
    m.set_arg('nWeather', 0, p('<i', inp['w']))
    m.set_arg('nWeatherLevel', 0, p('<i', inp['lvl']))
    m.set_arg('nLightningFrequency', 0, p('<i', inp['fr']))
    return m


SETS = {
    'A-rain': dict(rgb=0x804020, w=0, lvl=5, fr=9),
    'B-lightning': dict(rgb=0x010203, w=1, lvl=6, fr=7),
    'C-lightning-stop': dict(rgb=0x010203, w=1, lvl=6, fr=0),
    'D-snow': dict(rgb=0x404040, w=2, lvl=3, fr=1),
    'E-default': dict(rgb=0x112233, w=3, lvl=8, fr=4),
    'F-negative': dict(rgb=0x445566, w=-1, lvl=2, fr=0),
}
