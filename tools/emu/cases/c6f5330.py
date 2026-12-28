"""0x6F5330 CGameSprite::sub_6F5330, in a made-up world (tools/emu/world.py).

11 sets: 7 found by the search in that module and four that pin the sprite's
m_baseStats.field_295 bytes (element keys 'this.m_baseStats.field_295[N]',
one int byte each, both sides draw the same).  They reach 170 of the 179
basic blocks of the original.  The 9 true misses: seven failed-new guards
-- every message/CVariable allocation is `call operator_new 0x7fc95b; cmp
esi,ebx(NULL); je <X> xor esi,esi; AddMessage(NULL, FALSE)` with X in
0x6f5548 (found message), 0x6f558f (the 0x54-byte heap CVariable), 0x6f5644
(_DEAD-missing message), 0x6f584d (KILL-missing message), 0x6f5a37
(death-var-missing message), 0x6f5d01 (sFirst-missing message), 0x6f5eeb
(sSecond-missing message) -- and the two guest-tail blocks 0x6f5f76/0x6f5f86
(dead in the exe itself: `m_bIsHost == FALSE` is tested at 0x6f5f6e behind
the `m_bIsHost == 1` host gate at 0x6f53b7, which ours keeps as a NOTE'd
deliberate port, unrunnable on both sides).

dead-missing drives the first arm's heap-CVariable missing path (field_295[0]
set, FindKey#0 -> 0): the exe news a 0x54-byte CVariable (operator_new
0x7fc95b at 0x6f556a), builds it, AddKeys the copy and deletes it after
AddMessage (operator_delete 0x7fc984 at 0x6f5662) -- ours did that with a
stack var for every arm until the dead-missing call-sequence DIFF (16 vs 14
records: m_new/CVariable::CVariable/m_delete with no ours counterpart) fixed
the lambda to heap-allocate just this arm (5ba8f8d17); split-colon-found /
split-colon-missing drive the MakeUpper + Find(":") + Left/Right arms with
field_295[45..] = 'k illogre:troll' (FindKey found vs #0/#1 -> 0);
split-nocolon drives the sFirst = sUpper arm with no colon in the string.
"""
import world

CASE = world.case(0x6F5330, 3259, 'CGameSprite', 'CGameSprite::sub_6F5330', clean=True, range={'\\.nArea[XY]$': (0, 5, 320, 640, 1200, 5120), '\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})


def strpins(base, text):
    """The 32-byte field_295 window at [base]: text + zero fill."""
    d = {f'this.m_baseStats.field_295[{base+i}]': ord(c) for i, c in enumerate(text)}
    d.update({f'this.m_baseStats.field_295[{base+i}]': 0 for i in range(len(text), 32)})
    return d


SETS = {
    'draw-0': {'seed': 164, 'set': {'CVariableHash->FindKey#2.ret': 0}},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 939, 'set': {'CVariableHash->FindKey#1.ret': 0}},
    'draw-3': {'seed': 268, 'set': {'CVariableHash->FindKey#0.ret': 0}},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 6},
    'draw-6': {'seed': 12},
    'dead-missing': {'seed': 4, 'set': {
        'this.m_baseStats.field_295[0]': 1, 'CVariableHash->FindKey#0.ret': 0}},
    'split-colon-found': {'seed': 4, 'set': {
        'this.m_baseStats.field_295[0]': 0, 'this.m_baseStats.field_295[1]': 0,
        'this.m_baseStats.field_295[13]': 0,
        **strpins(45, 'k illogre:troll')}},
    'split-colon-missing': {'seed': 4, 'set': {
        'this.m_baseStats.field_295[0]': 0, 'this.m_baseStats.field_295[1]': 0,
        'this.m_baseStats.field_295[13]': 0,
        **strpins(45, 'k illogre:troll'),
        'CVariableHash->FindKey#0.ret': 0, 'CVariableHash->FindKey#1.ret': 0}},
    'split-nocolon': {'seed': 4, 'set': {
        'this.m_baseStats.field_295[0]': 0, 'this.m_baseStats.field_295[1]': 0,
        'this.m_baseStats.field_295[13]': 0,
        **strpins(45, 'k illogre')}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
