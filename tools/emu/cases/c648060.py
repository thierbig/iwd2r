"""0x648060 CUIControlButtonMoviesDone::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets: the 3 seed draws plus three NULL-guard fires -- NULL
m_pEngineMovies (assert 648071, line 1170), NULL CScreenMovies::m_pMovies
(assert 648093, line 941, StopMovies inlined by the exe), NULL
m_pEngineOptions (assert 6480d6, line 838, OnDoneButtonClick inlined).
Together they reach 10 of the 13 basic blocks; the unreached 648086,
6480a9, 6480eb are the add esp tails behind the noreturn UtilAsserts.
"""
import world

CASE = world.case(0x648060, 155, 'CUIControlButtonMoviesDone', 'CUIControlButtonMoviesDone::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # NULL m_pEngineMovies -> the UTIL_ASSERT at 648071 (line 1170).
    'assert-null-movies': {'seed': 0, 'set': {'chitin.m_pEngineMovies': 0}},
    # NULL m_pMovies -> the UTIL_ASSERT at 648093 (line 941, StopMovies).
    'assert-null-mpmovies': {'seed': 0, 'set': {
        'chitin.m_pEngineMovies.m_pMovies': 0}},
    # NULL m_pEngineOptions -> the UTIL_ASSERT at 6480d6 (line 838).
    'assert-null-options': {'seed': 0, 'set': {'chitin.m_pEngineOptions': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
