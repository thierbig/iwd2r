"""0x464200 CGameAIBase::TakeItemListParty, in a made-up world (tools/emu/world.py).

Read again against ours (src/CGameAIBase.cpp:4162): no code difference.
20 sets, 99 of the 126 basic blocks of the original, the same 99 the 7 sets
of the search reached; the missed blocks are failed new, the heap arm of an
inlined CString destructor, bounds arms and the unwind arms of the cleanup.

What was never compared: the CAbilityId handed to CheckQuickLists was a stack
pointer, so the sweep key (item type 2, the slot, ability 0, 1, 2) was
masked; build() now records it by its fields.  The CMessageRemoveItem was
already compared (the world's 'changed' record of the new block) and the
resrefs by their text.  The world's C2DArray::Load plants no default cell, so
the default item was nameless in every set: 'Load#0.default' (bytes) is the
text a wrapper plants in m_default (+0x1C) after Load.

The 13 hand sets have every answer pinned (seed 6): two rows; three items of
one row spending one count; the count running out (done before the second
row); both portraits taking out of one count; the second portrait takes; the
share lost by the second portrait (ACTION_NORMAL, no ReleaseShare); the share
retried on SHARED and DENIED; the count whole (default item placed); a
negative count; no key for the default (no item); no rows; the default by
name, and cut to 8 letters.

13 flips of ours are each caught: item type, slot, ability 2, ability 3, the
took flag, the count gate, the early done, both loop bounds, both action ids,
the default test, the SHARED retry and the SUCCESS test.
"""
import struct
import world

CASE = world.case(0x464200, 1866, 'CGameAIBase', 'CGameAIBase::TakeItemListParty', range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6), 'FindItemPersonal#\\d+\\.ret$': (4294967295, 11, 15, 18, 20, 41)})

# What the callees answer (the low BYTE is their result, the rest tells them
# apart): GetShare SUCCESS / TIMEOUT / SHARED / DENIED, FindItemPersonal -1.
OK, TIMEOUT, SHARED, DENIED, NONE = 3435973632, 3435973633, 3435973636, 3435973637, 4294967295
ONE = {'chitin.m_pObjectGame.m_nCharacters': 1, 'GetShare#0.ret': OK, 'GetShare#1.ret': OK}
TWO = {'chitin.m_pObjectGame.m_nCharacters': 2, 'GetShare#0.ret': OK, 'GetShare#1.ret': OK}
LIST = {'Load#0.rows.count': 1, 'FindItemPersonal#0.ret': NONE, 'TakeItemBags#0.ret': 0}

SETS = {
    'draw-0': {'seed': 471, 'set': {'Load#0.rows.count': 1, 'GetShare#0.ret': DENIED}},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 6, 'set': {'Load#0.rows.count': 1, 'this.m_curAction.m_actionID': 226}},
    'draw-3': {'seed': 6, 'set': {
        'Load#0.rows.count': 1,
        'this.m_curAction.m_actionID': 226,
        'GetShare#0.ret': TIMEOUT,
    }},
    'draw-4': {'seed': 6, 'set': {'Load#0.rows.count': 1, 'chitin.m_pObjectGame.m_nCharacters': 0}},
    'draw-5': {'seed': 22},
    'draw-6': {'seed': 5, 'set': {'FindKey#0.ret': 226}},
    # Two rows with one portrait each: the second round of the rows loop.
    'rows-twice': {'seed': 6, 'set': {**ONE, **{
        'Load#0.rows.count': 2, 'this.m_curAction.m_actionID': 200, 'this.m_curAction.m_specificID': 0,
        'FindItemPersonal#0.ret': 11, 'FindItemPersonal#1.ret': NONE,
        'FindItemPersonal#2.ret': 15, 'FindItemPersonal#3.ret': NONE,
        'TakeItemBags#0.ret': 0, 'TakeItemBags#1.ret': 0}}},
    # Take N of a list: every item of a row together spend ONE of the count.
    'count-per-row': {'seed': 6, 'set': {**ONE, **{
        'Load#0.rows.count': 2, 'this.m_curAction.m_actionID': 226, 'this.m_curAction.m_specificID': 2,
        'FindItemPersonal#0.ret': 3, 'FindItemPersonal#1.ret': 9, 'FindItemPersonal#2.ret': NONE,
        'FindItemPersonal#3.ret': NONE, 'TakeItemBags#0.ret': 2, 'TakeItemBags#1.ret': 0}}},
    # The count runs out on the first row: done at once, the second row is never read.
    'count-runs-out': {'seed': 6, 'set': {**ONE, **{
        'Load#0.rows.count': 2, 'this.m_curAction.m_actionID': 226, 'this.m_curAction.m_specificID': 1,
        'FindItemPersonal#0.ret': NONE, 'TakeItemBags#0.ret': 3}}},
    # Nothing found and the count still whole: the default item, when the key is there.
    'count-zero': {'seed': 6, 'set': {**ONE, **LIST, **{
        'this.m_curAction.m_actionID': 226, 'this.m_curAction.m_specificID': 0, 'FindKey#0.ret': 226}}},
    # Nothing found and the default has no key in the game: no item is placed.
    'fallback-missing': {'seed': 6, 'set': {**ONE, **LIST, **{
        'this.m_curAction.m_actionID': 226, 'this.m_curAction.m_specificID': 3, 'FindKey#0.ret': 0}}},
    # A negative count that nothing will change: the default item is placed all the same.
    'negative-count': {'seed': 6, 'set': {**ONE, **LIST, **{
        'this.m_curAction.m_actionID': 226, 'this.m_curAction.m_specificID': -1, 'FindKey#0.ret': 226}}},
    # The first portrait gets the share and takes; the second loses it: ACTION_NORMAL.
    'share-lost-midway': {'seed': 6, 'set': {**TWO, **LIST, **{
        'GetShare#1.ret': TIMEOUT, 'FindItemPersonal#0.ret': 11, 'FindItemPersonal#1.ret': NONE,
        'TakeItemBags#0.ret': 2}}},
    # Row 0, portrait 0 finds nothing, portrait 1 takes the last one: done, row 1 is never read.
    'second-portrait': {'seed': 6, 'set': {**TWO, **{
        'Load#0.rows.count': 2, 'this.m_curAction.m_actionID': 226, 'this.m_curAction.m_specificID': 1,
        'FindItemPersonal#0.ret': NONE, 'TakeItemBags#0.ret': 0, 'FindItemPersonal#1.ret': 20,
        'FindItemPersonal#2.ret': NONE, 'TakeItemBags#1.ret': 0}}},
    # The share is SHARED, then DENIED, then SHARED again before it is given.
    'retry-denied': {'seed': 6, 'set': {**ONE, **LIST, **{
        'GetShare#0.ret': SHARED, 'GetShare#1.ret': DENIED, 'GetShare#2.ret': SHARED, 'GetShare#3.ret': OK,
        'FindItemPersonal#0.ret': 11, 'FindItemPersonal#1.ret': NONE}}},
    # Both portraits take out of ONE count: the count is looked at when the row is over.
    'both-portraits': {'seed': 6, 'set': {**TWO, **{
        'Load#0.rows.count': 1, 'this.m_curAction.m_actionID': 226, 'this.m_curAction.m_specificID': 1,
        'FindItemPersonal#0.ret': 5, 'FindItemPersonal#1.ret': NONE, 'TakeItemBags#0.ret': 0,
        'FindItemPersonal#2.ret': 7, 'FindItemPersonal#3.ret': NONE, 'TakeItemBags#1.ret': 0}}},
    # A list without rows: nothing is read, the default item is placed at once.
    'no-rows': {'seed': 6, 'set': {**ONE, **{
        'Load#0.rows.count': 0, 'this.m_curAction.m_actionID': 226, 'this.m_curAction.m_specificID': 0,
        'FindKey#0.ret': 226}}},
    # The default item by name (made upper by the code under test).
    'fallback-named': {'seed': 6, 'set': {**ONE, **LIST, **{
        'this.m_curAction.m_actionID': 226, 'this.m_curAction.m_specificID': 0,
        'FindKey#0.ret': 226, 'Load#0.default': b'potion'}}},
    # A default name longer than a resref: cut to 8 letters, spaces included.
    'fallback-long': {'seed': 6, 'set': {**ONE, **LIST, **{
        'this.m_curAction.m_actionID': 226, 'this.m_curAction.m_specificID': 0,
        'FindKey#0.ret': 226, 'Load#0.default': b'wand of fear k9'}}},
}


def build(side, inp, pe, addrs, ctx):
    m = world.build(CASE, side, inp, pe, addrs, ctx)
    # What the callees are HANDED, not only where it lives: the world records
    # a stack pointer as 'stack' and no stack write is compared, so the
    # CAbilityId of CheckQuickLists (built on the stack) is recorded by its
    # fields (the CMessageRemoveItem of AddMessage already is, by the world's
    # 'changed' record of the new block; the CResRef arguments by their text).
    def ability(machine, at):
        t, n, a, res, target, f10, f14, f18, cls, f1d, f1e = struct.unpack(
            '<hhh8shiiiBBh', machine.uc.mem_read(at, 0x20))
        return ('item %d/%d/%d res %s target %d %d,%d,%d %d,%d,%d' %
                (t, n, a, res.hex(), target, f10, f14, f18, cls, f1d, f1e))

    default = inp.get('set', {}).get('Load#0.default')
    maps = world.field_maps('C2DArray', ctx['pdb']) if isinstance(default, bytes) else None
    for spec in m.stubs.values():
        if spec.get('name') == 'CGameSprite::CheckQuickLists':
            act = spec['action']

            def quick(machine, raw, _act=act):
                at = raw[1]                  # read before the world's action runs
                retval, _ = _act(machine, raw)
                return retval, [ability(machine, at)] if at else ['NULL']
            spec['action'] = quick
        elif isinstance(default, bytes) and spec.get('name') == 'C2DArray::Load':
            # The world plants cells but no default cell, so every fallback item
            # was nameless: 'Load#0.default' is the text Load leaves in m_default.
            act = spec['action']
            at = 0x1C if side == 'orig' or not maps or 0x1C not in maps[0] else maps[0][0x1C]

            def load(machine, raw, _act=act, _at=at, _text=default):
                table = raw[0]
                retval, rec = _act(machine, raw)
                ptr = world.REG.text(_text)       # one text for both sides; copied in whole
                machine.uc.mem_write(world.STR_LO, bytes(world.REG.blob))
                machine.uc.mem_write(table + _at, struct.pack('<I', ptr))
                return retval, rec
            spec['action'] = load
    return m
