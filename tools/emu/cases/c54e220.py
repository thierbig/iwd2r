"""0x54E220 CSwitchCDStatus::DrawTextBlock, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 42 of the 46
basic blocks of the original.
"""
import world

CASE = world.case(0x54E220, 866, 'CSwitchCDStatus', 'CSwitchCDStatus::DrawTextBlock')

SETS = {
    'draw-0': {'seed': 4, 'set': {
        'arg3.0x0': 200,
        'arg3.0x4': 64,
        'GetFontHeight#0.ret': 16,
        'GetBaseLineHeight#0.ret': 12,
        'SplitString#0.ret': 2,
        'arg7': 132,
    }},
    'draw-1': {'seed': 19, 'set': {
        'arg3.0x0': 200,
        'arg3.0x4': 64,
        'GetFontHeight#0.ret': 16,
        'GetBaseLineHeight#0.ret': 12,
        'SplitString#0.ret': 2,
        'arg7': 48,
    }},
    'draw-2': {'seed': 6, 'set': {
        'arg3.0x0': 200,
        'arg3.0x4': 64,
        'GetFontHeight#0.ret': 16,
        'GetBaseLineHeight#0.ret': 12,
        'SplitString#0.ret': 2,
        'arg7': 260,
    }},
    'draw-3': {'seed': 0, 'set': {
        'arg3.0x0': 200,
        'arg3.0x4': 64,
        'GetFontHeight#0.ret': 16,
        'GetBaseLineHeight#0.ret': 12,
        'SplitString#0.ret': 2,
        'arg7': 168,
    }},
    'draw-4': {'seed': 9, 'set': {
        'arg3.0x0': 200,
        'arg3.0x4': 64,
        'GetFontHeight#0.ret': 16,
        'GetBaseLineHeight#0.ret': 12,
        'SplitString#0.ret': 2,
        'arg7': 260,
    }},
    'draw-5': {'seed': 11, 'set': {
        'arg3.0x0': 200,
        'arg3.0x4': 64,
        'GetFontHeight#0.ret': 16,
        'GetBaseLineHeight#0.ret': 12,
        'SplitString#0.ret': 2,
        'arg7': 272,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
