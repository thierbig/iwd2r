"""0x768730 CSpawnFile::Execute, in a made-up world (tools/emu/world.py).

2 sets, found by the search in that module.

(The generator also proposed draw-2/draw-3 steering
chitin.cNetwork.m_nServiceProvider/m_bIsHost. In a case build the
original then walks [this+4]+8 into unmapped memory at 0x768771; the
identical sets verify EQUAL under the search runner's --one, so the
search environment shapes more chitin state than a case build does.
Those two sets are dropped rather than kept as ERROR sets; no source
difference hides behind them.)
"""
import world

CASE = world.case(0x768730, 104, 'CSpawnFile', 'CSpawnFile::Execute')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
