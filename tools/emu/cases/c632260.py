"""0x632260 CUIControlButtonInventoryColor::Render, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 35 of the 38
basic blocks of the original. draw-0/5/6/7 pin m_nID to 62/63/82/83 so
every arm of the jump table (byte table 0x63250C) runs: the exe reads
m_colors[2]/[1]/[6]/[3] off the shared sprite; ids 64..81 fall to the
default and UtilAssert 0x2609. draw-8 pins the decal vcall ret to 0 and
so reaches the second assertion at 0x6324D0. draw-1 (seed 16) takes the
valid-portrait branch of the inlined GetCharacterId and returns TRUE
through the rc-fail arm after a GetShare rc that is neither SUCCESS nor
SHARED/DENIED.

Not reached:
- 0x6323C5 is the dead fall-through behind the noreturn UtilAssert at
  0x6323AF, and 0x6324E5 is a phantom block start on the rc-fail jump,
  which lands directly at the 0x6324E8 epilogue (the path itself is
  covered: ret TRUE, no middle calls).
- 0x632295, the ret FALSE of the m_nRenderCount/bForce gate: the exe
  inlines that gate into this caller (0x632283-0x632295), while ours
  evaluates the identical gate inside CUIControlButton::Render
  (src/CUIControlButton.cpp:282), which this case stubs. A set that
  zeroes m_nRenderCount with bForce=0 therefore compares "no call at
  all" against "stub called" and DIFFs on the record alone (both sides
  really return FALSE with no side effects) -- the gate text is
  verified equal by reading both, so that path stays with the read,
  untested by the emulator.
"""
import world

CASE = world.case(0x632260, 663, 'CUIControlButtonInventoryColor', 'CUIControlButtonInventoryColor::Render')

SETS = {
    'draw-0': {'seed': 13, 'set': {'this.m_nID': 62}, 'fix': {}},
    'draw-1': {'seed': 16, 'fix': {}},
    'draw-2': {'seed': 13, 'fix': {}},
    'draw-3': {'seed': 0, 'fix': {}},
    'draw-4': {'seed': 1, 'fix': {}},
    'draw-5': {'seed': 13, 'set': {'this.m_nID': 63}, 'fix': {}},
    'draw-6': {'seed': 13, 'set': {'this.m_nID': 82}, 'fix': {}},
    'draw-7': {'seed': 13, 'set': {'this.m_nID': 83}, 'fix': {}},
    'draw-8': {'seed': 13, 'set': {'this.m_nID': 62, 'CVidCell->Render#0.ret': 0}, 'fix': {}},
    'draw-9': {'seed': 13, 'set': {'this.m_nID': 62}, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-10': {'seed': 13, 'set': {'this.m_nID': 63}, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
