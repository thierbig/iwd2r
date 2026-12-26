"""Case 0x555890 -- CWeather::Marshal().

Exe disasm 0x555890-0x5558AB:
  al = m_bUpgrading [+0x159] != 0 ? 0x100 : 0
  ax |= m_nWeatherLevel [+6] | m_nCurrentWeather [+4] | m_nLightningFreq [+2]
  ret
returns WORD. Ours src/CWeather.cpp:144 is the same OR with
(m_bUpgrading ? 0x100 : 0). Fields are planted directly (including
non-canonical values and nonzero non-1 m_bUpgrading); returns 'u16'.
"""
import struct

CASE = {
    'name': 'CWeather::Marshal',
    'short': 'CWeather::Marshal',
    'exe': 0x555890,
    'ours': '?Marshal@CWeather@@QAEGXZ',
    'convention': 'thiscall',
    'this_class': 'CWeather',
    'this_size': 0x168,
    'members': ('m_nLightningFreq', 'm_nCurrentWeather', 'm_nWeatherLevel',
                'm_bUpgrading'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_this(off['m_nLightningFreq'],
               struct.pack('<H', inp['lf'] & 0xFFFF))
    m.set_this(off['m_nCurrentWeather'],
               struct.pack('<H', inp['cur'] & 0xFFFF))
    m.set_this(off['m_nWeatherLevel'],
               struct.pack('<H', inp['lvl'] & 0xFFFF))
    m.set_this(off['m_bUpgrading'],
               struct.pack('<B', inp['up'] & 0xFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'zero': dict(lf=0, cur=0, lvl=0, up=0),
    'typical': dict(lf=0xC0, cur=1, lvl=8, up=1),
    'all-bits': dict(lf=0xFFFF, cur=0xFFFF, lvl=0xFFFF, up=0),
    'upgrade-2': dict(lf=0xC0, cur=0, lvl=0, up=2),
    'upgrade-ff': dict(lf=0, cur=3, lvl=0xC, up=0xFF),
    'arbitrary': dict(lf=0x1234, cur=0x8001, lvl=0x4002, up=1),
    'lightning-only': dict(lf=0xC0, cur=0, lvl=0, up=0),
}
