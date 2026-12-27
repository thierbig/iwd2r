"""0x6931E0 CScreenWorld::StartMovieMultiplayerHost, in a made-up world (tools/emu/world.py).

6 sets; they reach all 28 basic blocks of the original.  The three movie
arms are driven by pinning arg0's buffer: "BGSUNRIS" (0x69330C field_145 +
0x69332F m_bSetDayOnActivate), "BGSUNSET" (0x693353 m_bSetNightOnActivate)
and "DEATH1" (0x693378 SelectEngine + 0x69338F m_bGameOverPanel).
"""
import world

CASE = world.case(0x6931E0, 514, 'CScreenWorld', 'CScreenWorld::StartMovieMultiplayerHost')


def _movie(s):
    return {'seed': 0, 'set': dict((f'arg0.0x{i}', c) for i, c in enumerate(s.encode() + b'\0'))}


SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 5},
    'movie-dawn': _movie('BGSUNRIS'),
    'movie-dusk': _movie('BGSUNSET'),
    'movie-death': _movie('DEATH1'),
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
