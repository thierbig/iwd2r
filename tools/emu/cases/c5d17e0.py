"""0x5D17E0 CInfinity::SetDay() (differential emu), shape clone of the
SetDawn case c5d1890 (sibling fade, evidence docs/evidence/5D1890.md).

SetDay clears m_bMovieBroadcast and, when the area type says
day-night-capable (bit 0x2) but NOT a dawn/dusk window (bit 0x40),
snaps the time-of-day palette to the day extreme: m_dayLightIntensity =
0xFF, m_rgbTimeOfDayGlobalLighting = 0xFFFFFF (RGB 255,255,255),
m_rgbTimeOfDayRainColor = 0x6E6E6E (RGB 110,110,110), and switches both
day-night codes from the dusk/dawn bit to the day bit
(requestDayNightCode and renderDayNightCode: &= ~0x2, |= 0x1).

Leaf function, no calls on either side -- the whole compare is the
write sequence over `this` with field_mapped layout (exe dayLight 0x15C
/ global 0x1B6 / rain 0x1BA / areaType 0x158 / movieB 0x19B /
renderCode 0x15A / requestCode 0x15D).

Arm split: bit 0x40 set exits (movieB still cleared), bit 0x2 clear
exits, both set runs the palette tail.  Sets pre-seed every member the
tail overwrites (junk + all-ones code bytes) so the read-modify-write
masks on the two codes and the three absolute constants are visible;
one all-zero set checks the masks on zeroed codes, one set keeps
m_bMovieBroadcast = 1 to watch the unconditional clear.
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (SetDay 0x5D17E0 listing)
EXE_AREA_TYPE = 0x158      # CInfinity m_areaType (WORD)
EXE_MOVB = 0x19B           # CInfinity m_bMovieBroadcast

# exe tail constants (listing 0x5D1813/0x5D181D)
EXE_DAY_GLOBAL = 0xFFFFFF  # RGB(255,255,255)
EXE_DAY_RAIN = 0x6E6E6E    # RGB(110,110,110)


CASE = {
    'name': 'CInfinity::SetDay',
    'short': 'day palette snap + day-night code switch',
    'exe': 0x5D17E0,
    'ours': 'CInfinity::SetDay',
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
    # code bytes (masks must clear bit 1 / set bit 0), movieB=1 so the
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
    # ---- palette tail: bit 0x2 set, bit 0x40 clear ----
    'set1-tail2':    {'areaType': 0x2},
    'set2-tail6':    {'areaType': 0x6},
    'set3-tailffd':  {'areaType': 0xFFFD},   # bit 0x2 + high junk bits
    # ---- bit 0x40 gate: dawn/dusk window, exit (movieB still cleared) ----
    'set4-gate40':   {'areaType': 0x40},
    'set5-gate42':   {'areaType': 0x42},
    # ---- bit 0x2 clear: exit ----
    'set6-gate0':    {'areaType': 0x0},
    'set7-gate40x0': {'areaType': 0x40 | 0xFD},
    # ---- zeroed codes: masks must produce 0x01, not just "changed" ----
    'set8-zeros':    {'areaType': 0x2, 'daylight': 0, 'render': 0,
                      'request': 0, 'global': 0, 'rain': 0, 'movieB': 0},
}
