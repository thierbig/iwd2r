"""Case 0x555850 -- CWeather::Unmarshal(WORD wWeatherFlags).

Exe disasm 0x555850-0x55588D:
  [this+0x166] = 1                                   ; m_bReInitialize
  [this+0x002] = (WORD)(AL & 0xC0)                   ; m_nLightningFreq
  [this+0x004] = (WORD)(AL & 0x03)                   ; m_nCurrentWeather
  [this+0x006] = (WORD)(AL & 0x0C)                   ; m_nWeatherLevel
  [this+0x159] = (AH & 1)                            ; m_bUpgrading
  mov ax,[esp+4] ... ret 4
Only the low 16 bits of the pushed DWORD are read. Ours src/CWeather.cpp:134
writes the same five fields. Whole this starts 0x5A so every struck byte
and every untouched byte is checked; sets include high-junk upper words.
Returns void.
"""
import struct

CASE = {
    'name': 'CWeather::Unmarshal',
    'short': 'CWeather::Unmarshal',
    'exe': 0x555850,
    'ours': '?Unmarshal@CWeather@@QAEXG@Z',
    'convention': 'thiscall',
    'this_class': 'CWeather',
    'this_size': 0x168,
    'members': ('m_bReInitialize', 'm_nLightningFreq', 'm_nCurrentWeather',
                'm_nWeatherLevel', 'm_bUpgrading'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('wWeatherFlags', arg, 4, 'val')])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_arg('wWeatherFlags', 0,
              struct.pack('<I', inp['flags'] & 0xFFFFFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'zero': dict(flags=0x00000000),
    'mask-c0': dict(flags=0x000000C0),
    'mask-03': dict(flags=0x00000003),
    'mask-0c': dict(flags=0x0000000C),
    'upgrade-bit': dict(flags=0x00000100),
    'all-low16': dict(flags=0x0000FFFF),
    'combined': dict(flags=0x000001C5),
    'high-junk': dict(flags=0xDEAD01C5),
    'high-junk-ffff': dict(flags=0x1234FFFF),
}
