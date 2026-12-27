"""0x519920 CBlood::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 30 of the 32
basic blocks of the original.
The draw-* sets cover the m_lstSplashParticles loop, the FX pipeline
tail (0x5CE350/0x5CE930/0x5CE0A0) and the exits.
The two hand-added sets open the m_particleList loop, which the
search never entered: the drawn CParticle::m_nRenderTime (a SHORT
drawn over the full range) almost always beats the drawn
CBlood::m_nTimeStamp, so the signed jg at 0x519B02 always broke out
of the loop before the body.  Pinning m_nTimeStamp to 32767 makes
that compare unconditionally fall through; the loop then runs over
the two planted particles and hits the back edge at 0x519ACA.
particle-direct drives the 0x519B91 arm (CBlood::m_particleType !=
CParticle::BLOB, size pushed as 5) and particle-blob the 0x519B79
arm (m_particleType == BLOB, size drawn from rand % 5 + 1, which
also pulls the stubbed rand at 0x7E8160).
The two remaining blocks are unreachable: 0x519AEB is the
add esp,0x10 behind the noreturn UtilAssert 0x780C00 (the assert
fired at 0x519AE6 with line 0x1a3), and 0x519AD5 is the head!=NULL
&& count==0 assert arm, which cannot be expressed in this world --
list_head (tools/emu/world.py) packs the whole CTypedPtrList as one
<7I struct and only honors the '.count' key, fabricating the nodes
from that same count, so head and count cannot be decoupled.
"""
import world

CASE = world.case(0x519920, 797, 'CBlood', 'CBlood::Render')

SETS = {
    'draw-0': {'seed': 707},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'particle-direct': {'seed': 707, 'set': {'this.m_particleList.count': 2, 'this.m_nTimeStamp': 32767, 'this.m_particleType': 3}},
    'particle-blob': {'seed': 707, 'set': {'this.m_particleList.count': 2, 'this.m_nTimeStamp': 32767, 'this.m_particleType': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
