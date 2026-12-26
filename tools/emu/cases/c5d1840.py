"""0x5D1840 CInfinity::SetNight() (differential emu), shape clone of the
SetDay case c5d17e0 (sibling palette snap, evidence docs/evidence/5D17E0.md).

SetNight clears m_bMovieBroadcast and, when the area type is
day-night-capable (bit 0x2 -- and unlike SetDay there is NO dawn/dusk
0x40 gate: the exe reads the low byte of m_areaType and tests only
0x2, listing 0x5D1848), snaps the time-of-day palette to the night
extreme: m_dayLightIntensity = 0, m_rgbTimeOfDayGlobalLighting =
0xC86464 (RGB 200,100,100... stored little-endian so the bytes are
0x64,0x64,0xC8 = RGB 100,100,200), m_rgbTimeOfDayRainColor = 0x5A4646
(bytes 0x46,0x46,0x5A = RGB 70,70,90), and switches both day-night
codes from the day bit to the night bit (requestDayNightCode and
renderDayNightCode: &= ~0x1, |= 0x2).

Leaf function, no calls on either side -- the whole compare is the
write sequence over `this` with field_mapped layout (exe dayLight 0x15C
/ global 0x1B6 / rain 0x1BA / areaType 0x158 / movieB 0x19B /
renderCode 0x15A / requestCode 0x15D).

Sets pre-seed every member the tail overwrites (junk + all-ones code
bytes) so the read-modify-write masks and the absolute constants are
visible; the 0x40 set proves the missing gate (palette tail RUNS with
the dawn/dusk bit set), the zeros set proves the masks on zeroed
codes.
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (SetNight 0x5D1840 listing)
EXE_AREA_TYPE = 0x158      # CInfinity m_areaType (WORD; exe reads low byte)
EXE_MOVB = 0x19B           # CInfinity m_bMovieBroadcast

# exe tail constants (listing 0x5D186F/0x5D1879): immediates the tail
# stores into members, not addresses
EXE_NIGHT_GLOBAL = 0xC86464  # lint: ok exe tail immediate (mov [ecx+0x1B6], 0xC86464 @0x5D186F), not an address
EXE_NIGHT_RAIN = 0x5A4646


CASE = {
    'name': 'CInfinity::SetNight',
    'short': 'night palette snap + day-night code switch (no 0x40 gate)',
    'exe': 0x5D1840,
    'ours': 'CInfinity::SetNight',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': (),
    'field_mapped': True,   # exe 0x158/0x15A/0x15C/0x15D/0x19B/0x1B6/0x1BA -> ours
    'returns': 'void',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        co = layout.our_offsets(pdb, 'CInfinity')
        area_off = co['m_areaType'][0]
        movb_off = co['m_bMovieBroadcast'][0]
        render_off = co['m_renderDayNightCode'][0]
        request_off = co['m_requestDayNightCode'][0]
        daylight_off = co['m_dayLightIntensity'][0]
        global_off = co['m_rgbTimeOfDayGlobalLighting'][0]
        rain_off = co['m_rgbTimeOfDayRainColor'][0]
    else:
        area_off = EXE_AREA_TYPE
        movb_off = EXE_MOVB
        render_off = 0x15A
        request_off = 0x15D
        daylight_off = 0x15C
        global_off = 0x1B6
        rain_off = 0x1BA

    # pre-seed every member the tail touches: junk palette values, all-ones
    # code bytes (masks must clear bit 0 / set bit 1), movieB=1 so the
    # unconditional clear is visible
    m.uc.mem_write(this + area_off, pack('<H', inp['areaType']))
    m.uc.mem_write(this + movb_off, bytes([inp.get('movieB', 1)]))
    m.uc.mem_write(this + daylight_off, bytes([inp.get('daylight', 0x55)]))
    m.uc.mem_write(this + render_off, bytes([inp.get('render', 0xF7)]))
    m.uc.mem_write(this + request_off, bytes([inp.get('request', 0xEB)]))
    m.uc.mem_write(this + global_off, pack('<I', inp.get('global', 0xAAAAAA)))  # lint: ok sentinel fill value, not an address
    m.uc.mem_write(this + rain_off, pack('<I', inp.get('rain', 0xBBBBBB)))  # lint: ok sentinel fill value, not an address

    return m


SETS = {
    # ---- palette tail: bit 0x2 set ----
    'set1-tail2':    {'areaType': 0x2},
    'set2-tail6':    {'areaType': 0x6},
    'set3-tailffff': {'areaType': 0xFFFF},
    # ---- NO 0x40 gate: tail runs with the dawn/dusk bit set ----
    'set4-nogate40': {'areaType': 0x40 | 0x2},
    # ---- bit 0x2 clear: exit (movieB still cleared) ----
    'set5-gate0':    {'areaType': 0x0},
    'set6-gate40':   {'areaType': 0x40},
    # ---- zeroed codes: masks must produce 0x02, not just "changed" ----
    'set7-zeros':    {'areaType': 0x2, 'daylight': 0, 'render': 0,
                      'request': 0, 'global': 0, 'rain': 0, 'movieB': 0},
    # ---- movieB=1 clear is visible even on the exit arm ----
    'set8-exit-movb': {'areaType': 0x0, 'movieB': 1},
}
