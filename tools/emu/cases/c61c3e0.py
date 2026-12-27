"""0x61C3E0 CUIControlButtonCharGenRaceSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

11 sets (9 search draws + pinned race ids 4 and 8) reach 37 of the 42 basic
blocks of the original.  The race switches read m_nID (CUIControlBase+0xA):
switch1 maps it to the CAIOBJECTTYPE race code, switch2 to the description
STRREF (9550..9555, 25); the elf button (m_nID 4 -> race ELF=2 at 0x61C4A6,
STRREF 9552 at 0x61C50A) was the arm no seed took.

The 5 unreached blocks are statically dead, not steerability gaps:
- 0x61C4D4 is the add esp,0x10 tail behind the noreturn UtilAssert 0x780C00
  (assert 0x3261, the GetRace default for m_nID outside 2..8) - the emu
  machine stops at the assert, so the tail never runs.
- 0x61C534/0x61C54A and 0x61C598/0x61C5AE are the defaults of the second
  (STRREF) and third (panel-update) switches, asserts 0x3214 and 0x322B.
  All three switches test the identical condition (m_nID-2 > 6 unsigned,
  tables at 0x61C5F8/0x61C614/0x61C630), so any m_nID that would take a
  default is stopped by the first switch's assert; the later defaults are
  unreachable after it.
"""
import world

CASE = world.case(0x61C3E0, 536, 'CUIControlButtonCharGenRaceSelection', 'CUIControlButtonCharGenRaceSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 12, 'set': {'GetDeny#0.ret': 5}},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 20},
    'draw-4': {'seed': 23},
    'draw-5': {'seed': 582},
    'draw-6': {'seed': 0},
    'draw-7': {'seed': 13},
    'draw-8': {'seed': 25},
}

# The race switches read m_nID (CUIControlBase+0xA): switch1 maps it to the
# CAIOBJECTTYPE race code, switch2 to the description STRREF.  No seed draw
# takes the elf button (m_nID 4 -> race ELF=2 at 0x61C4A6, STRREF 9552 at
# 0x61C50A); pin it directly.
SETS['race-id4'] = {'seed': 3, 'set': {'arg0.m_nID': 4}}
# Halfing (m_nID 8) as a second uncovered-arm candidate.
SETS['race-id8'] = {'seed': 3, 'set': {'arg0.m_nID': 8}}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
