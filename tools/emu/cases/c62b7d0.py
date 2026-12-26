"""0x62B7D0 CScreenInventory::PlaySwapSound, in a made-up world (tools/emu/world.py).

94 sets, found by the search in that module; they reach 195 of the 260
basic blocks of the original.
No set reaches 0x62B827, 0x62B835, 0x62B838, 0x62B84F
(CBaldurEngine::PlayGUISound), 0x62B85B, 0x62B863
(CBaldurEngine::PlayGUISound), 0x62B86F, 0x62B877
(CBaldurEngine::PlayGUISound), 0x62B883, 0x62B8B3
(CBaldurEngine::PlayGUISound), 0x62B8BF, 0x62B967
(CBaldurEngine::PlayGUISound), 0x62B973, 0x62B97B (CBaldurEngine::PlayGUISound)
and 51 further blocks.

Without the fix (0x62C1F7, the sound of the other items) the set type-58
differs.
"""
import world

CASE = world.case(0x62B7D0, 2619, 'CScreenInventory', 'CScreenInventory::PlaySwapSound')

SETS = {
    'draw-0': {'seed': 89, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 68,
    }},
    'draw-1': {'seed': 9, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 60,
        'new1.GetItemType()': 38,
    }},
    'draw-2': {'seed': 0, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 38,
        'new1.GetItemType()': 59,
    }},
    'draw-3': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 17,
    }},
    'draw-4': {'seed': 3, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 57,
        'new1.GetItemType()': 9,
    }},
    'draw-5': {'seed': 4, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 28,
        'new1.GetItemType()': 24,
    }},
    'draw-6': {'seed': 6, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 55,
        'new1.GetItemType()': 27,
    }},
    'draw-7': {'seed': 7, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 56,
        'new1.GetItemType()': 15,
    }},
    'draw-8': {'seed': 9, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 32,
        'new1.GetItemType()': 38,
    }},
    'draw-9': {'seed': 10, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 13,
        'new1.GetItemType()': 16,
    }},
    'draw-10': {'seed': 11, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 19,
        'new1.GetItemType()': 55,
    }},
    'draw-11': {'seed': 12, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 51,
        'new1.GetItemType()': 65,
    }},
    'draw-12': {'seed': 13, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 46,
        'new1.GetItemType()': 1,
    }},
    'draw-13': {'seed': 14, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 53,
        'new1.GetItemType()': 63,
    }},
    'draw-14': {'seed': 18, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 25,
        'new1.GetItemType()': 49,
    }},
    'draw-15': {'seed': 22, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 44,
        'new1.GetItemType()': 66,
    }},
    'draw-16': {'seed': 25, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 3,
        'new1.GetItemType()': 29,
    }},
    'draw-17': {'seed': 26, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 50,
        'new1.GetItemType()': 22,
    }},
    'draw-18': {'seed': 29, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 46,
        'new1.GetItemType()': 15,
    }},
    'draw-19': {'seed': 30, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 49,
        'new1.GetItemType()': 54,
    }},
    'draw-20': {'seed': 33, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 16,
        'new1.GetItemType()': 13,
    }},
    'draw-21': {'seed': 34, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 42,
        'new1.GetItemType()': 27,
    }},
    'draw-22': {'seed': 36, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 4,
        'new1.GetItemType()': 60,
    }},
    'draw-23': {'seed': 38, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 5,
        'new1.GetItemType()': 25,
    }},
    'draw-24': {'seed': 41, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 8,
        'new1.GetItemType()': 31,
    }},
    'draw-25': {'seed': 42, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 17,
        'new1.GetItemType()': 52,
    }},
    'draw-26': {'seed': 44, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 23,
        'new1.GetItemType()': 28,
    }},
    'draw-27': {'seed': 46, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 30,
        'new1.GetItemType()': 11,
    }},
    'draw-28': {'seed': 48, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 17,
        'new1.GetItemType()': 44,
    }},
    'draw-29': {'seed': 49, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 14,
        'new1.GetItemType()': 9,
    }},
    'draw-30': {'seed': 50, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 24,
        'new1.GetItemType()': 56,
    }},
    'draw-31': {'seed': 52, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 32,
        'new1.GetItemType()': 9,
    }},
    'draw-32': {'seed': 53, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 48,
        'new1.GetItemType()': 9,
    }},
    'draw-33': {'seed': 57, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 19,
        'new1.GetItemType()': 71,
    }},
    'draw-34': {'seed': 60, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 39,
    }},
    'draw-35': {'seed': 64, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 33,
        'new1.GetItemType()': 6,
    }},
    'draw-36': {'seed': 67, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 45,
        'new1.GetItemType()': 18,
    }},
    'draw-37': {'seed': 69, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 41,
        'new1.GetItemType()': 1,
    }},
    'draw-38': {'seed': 70, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 1,
        'new1.GetItemType()': 26,
    }},
    'draw-39': {'seed': 71, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 71,
        'new1.GetItemType()': 30,
    }},
    'draw-40': {'seed': 72, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 34,
        'new1.GetItemType()': 9,
    }},
    'draw-41': {'seed': 74, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 3,
        'new1.GetItemType()': 40,
    }},
    'draw-42': {'seed': 76, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 52,
        'new1.GetItemType()': 52,
    }},
    'draw-43': {'seed': 78, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 0,
        'new1.GetItemType()': 42,
    }},
    'draw-44': {'seed': 80, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 54,
        'new1.GetItemType()': 34,
    }},
    'draw-45': {'seed': 82, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 54,
        'new1.GetItemType()': 69,
    }},
    'draw-46': {'seed': 85, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 47,
        'new1.GetItemType()': 35,
    }},
    'draw-47': {'seed': 90, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 50,
        'new1.GetItemType()': 33,
    }},
    'draw-48': {'seed': 91, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 49,
        'new1.GetItemType()': 7,
    }},
    'draw-49': {'seed': 95, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 26,
        'new1.GetItemType()': 7,
    }},
    'draw-50': {'seed': 98, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 0,
        'new1.GetItemType()': 56,
    }},
    'draw-51': {'seed': 0, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 11,
        'new1.GetItemType()': 59,
    }},
    'draw-52': {'seed': 0, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 43,
        'new1.GetItemType()': 59,
    }},
    'draw-53': {'seed': 0, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 42,
        'new1.GetItemType()': 59,
    }},
    'draw-54': {'seed': 0, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 59,
        'new1.GetItemType()': 59,
    }},
    'draw-55': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 54,
    }},
    'draw-56': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 20,
    }},
    'draw-57': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 21,
    }},
    'draw-58': {'seed': 3, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 6,
        'new1.GetItemType()': 9,
    }},
    'draw-59': {'seed': 3, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 35,
        'new1.GetItemType()': 9,
    }},
    'draw-60': {'seed': 3, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 73,
        'new1.GetItemType()': 9,
    }},
    'draw-61': {'seed': 4, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 28,
        'new1.GetItemType()': 72,
    }},
    'draw-62': {'seed': 6, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 40,
        'new1.GetItemType()': 27,
    }},
    'draw-63': {'seed': 0, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 72,
        'new1.GetItemType()': 59,
    }},
    'draw-64': {'seed': 0, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 10,
        'new1.GetItemType()': 59,
    }},
    'draw-65': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 73,
    }},
    'draw-66': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 5,
    }},
    'draw-67': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 43,
    }},
    'draw-68': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 3,
    }},
    'draw-69': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 38,
    }},
    'draw-70': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 55,
    }},
    'draw-71': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 53,
    }},
    'draw-72': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 6,
    }},
    'draw-73': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 25,
    }},
    'draw-74': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 10,
    }},
    'draw-75': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 4,
    }},
    'draw-76': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 50,
    }},
    'draw-77': {'seed': 2, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 18,
        'new1.GetItemType()': 49,
    }},
    'draw-78': {'seed': 3, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 7,
        'new1.GetItemType()': 9,
    }},
    'draw-79': {'seed': 3, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 9,
        'new1.GetItemType()': 9,
    }},
    'draw-80': {'seed': 3, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 41,
        'new1.GetItemType()': 9,
    }},
    'draw-81': {'seed': 4, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 28,
        'new1.GetItemType()': 51,
    }},
    'draw-82': {'seed': 4, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 28,
        'new1.GetItemType()': 26,
    }},
    'draw-83': {'seed': 4, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 28,
        'new1.GetItemType()': 47,
    }},
    'draw-84': {'seed': 4, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 28,
        'new1.GetItemType()': 40,
    }},
    'draw-85': {'seed': 6, 'set': {
        'arg0': '&old:CItem*',
        'arg1': 0,
        'old.GetItemType()': 21,
        'new1.GetItemType()': 27,
    }},
    'draw-86': {'seed': 10, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 13,
        'new1.GetItemType()': 30,
    }},
    'draw-87': {'seed': 10, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 13,
        'new1.GetItemType()': 41,
    }},
    'draw-88': {'seed': 10, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 13,
        'new1.GetItemType()': 46,
    }},
    'draw-89': {'seed': 11, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 37,
        'new1.GetItemType()': 55,
    }},
    'draw-90': {'seed': 13, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 22,
        'new1.GetItemType()': 1,
    }},
    'draw-91': {'seed': 16, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 68,
        'new1.GetItemType()': 70,
    }},
    'draw-92': {'seed': 23, 'set': {
        'arg0': '&old:CItem*',
        'arg1': '&new1:CItem*',
        'old.GetItemType()': 64,
        'new1.GetItemType()': 29,
    }},
    'type-58': {'seed': 7, 'set': {
        'arg0': 0,
        'arg1': '&new1:CItem*',
        'new1.GetItemType()': 58,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
