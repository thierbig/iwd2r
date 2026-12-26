"""0x6050B0 CUIControlButtonConnectionLobbyMenu::CUIControlButtonConnectionLobbyMenu, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 13 of the 15
basic blocks of the original.
No set reaches the assertion at 0x605105.

Without the fix (commit 250b5cc7e) the sets draw-0, draw-4, draw-5 differ.
"""
import world

CASE = world.case(0x6050B0, 207, 'CUIControlButtonConnectionLobbyMenu', 'CUIControlButtonConnectionLobbyMenu::CUIControlButtonConnectionLobbyMenu')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 23},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
