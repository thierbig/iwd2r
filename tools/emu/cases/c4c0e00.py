"""0x4C0E00 CGameEffectList::Unmarshal, in a made-up world (tools/emu/world.py).

17 sets: the 6 search-found draw sets plus 11 hand sets for the two
unmarshal loops.  The draw sets only reach the version dispatch and the
two assert traps; every loop body block needs numEffects > 0, which the
seed draws never produce, and the skip/AddTail decision needs the fields
of the node the DecodeEffect stub returns.  Those are planted per call:
the stub tags each call `DecodeEffect#k` and its result object is placed
under `DecodeEffect#k.ret`, so `<label>.m_effectID` and
`<label>.m_targetType` land at node +0xC/+0x10, the two dwords the loop
checks.

- version 0 (`arg3` 0), ITEM_EFFECT path: `arg1` 48 or 96 gives
  numEffects 1 or 2 (48 bytes each) and passes the nSize % 48 assert.
  effectID 54/9 or 166/9 takes the skip arm, anything else takes
  AddTail + OnLoad (a vtable call at slot +0x14 on the planted node,
  which is virtual and so carries our vtable).
- version != 0 (`arg3` 1), CGameEffectBase path: `arg1` 264 or 528
  (0x108 bytes each).  Here targetType 1 skips too, so both 54 and 166
  get a 9 set and a 1 set; AddTail alone, no OnLoad.

The two blocks no set reaches are the `add esp,0x10` fall-throughs right
after the assert calls: 0x4C0E4C (nSize % 48 assert at 0x4C0E47) and
0x4C0F02 (nSize % 264 assert at 0x4C0EFD).  The assert helper 0x780C00
stops the machine, so those blocks never run in-emulator.
"""
import world

CASE = world.case(0x4C0E00, 407, 'CGameEffectList', 'CGameEffectList::Unmarshal', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 9},
    'draw-4': {'seed': 6},
    'draw-5': {'seed': 8},
    # version 0: one ITEM_EFFECT (48 bytes) that is neither skipped effect:
    # AddTail, then OnLoad through the planted node's vtable.
    'v0-addtail': {'seed': 3, 'set': {
        'arg1': 48, 'arg3': 0,
        'DecodeEffect#0.ret.m_effectID': 7, 'DecodeEffect#0.ret.m_targetType': 2,
    }},
    # version 0: BASEATTACKBONUS (54) to target type 9 is dropped silently.
    'v0-skip-bab': {'seed': 4, 'set': {
        'arg1': 48, 'arg3': 0,
        'DecodeEffect#0.ret.m_effectID': 54, 'DecodeEffect#0.ret.m_targetType': 9,
    }},
    # version 0: RESISTANCETOMAGIC (166) to target type 9 likewise.
    'v0-skip-rtm': {'seed': 5, 'set': {
        'arg1': 48, 'arg3': 0,
        'DecodeEffect#0.ret.m_effectID': 166, 'DecodeEffect#0.ret.m_targetType': 9,
    }},
    # version 0: two effects, first skipped, second kept - the loop-back
    # edge and both arms in one set.
    'v0-2fx-skip-add': {'seed': 6, 'set': {
        'arg1': 96, 'arg3': 0,
        'DecodeEffect#0.ret.m_effectID': 54, 'DecodeEffect#0.ret.m_targetType': 9,
        'DecodeEffect#1.ret.m_effectID': 7, 'DecodeEffect#1.ret.m_targetType': 2,
    }},
    # version 0: two kept effects, so the list holds two nodes and the
    # count lands at 2.
    'v0-2fx-add-add': {'seed': 7, 'set': {
        'arg1': 96, 'arg3': 0,
        'DecodeEffect#0.ret.m_effectID': 7, 'DecodeEffect#0.ret.m_targetType': 2,
        'DecodeEffect#1.ret.m_effectID': 21, 'DecodeEffect#1.ret.m_targetType': 0,
    }},
    # version != 0: one CGameEffectBase (0x108 bytes), kept via AddTail
    # only - no OnLoad on this path.
    'v1-addtail': {'seed': 3, 'set': {
        'arg1': 264, 'arg3': 1,
        'DecodeEffect#0.ret.m_effectID': 7, 'DecodeEffect#0.ret.m_targetType': 2,
    }},
    # version != 0 drops the same two effect ids, but target type 1 is
    # skipped here as well, so each id gets a 9 set and a 1 set.
    'v1-skip-bab9': {'seed': 4, 'set': {
        'arg1': 264, 'arg3': 1,
        'DecodeEffect#0.ret.m_effectID': 54, 'DecodeEffect#0.ret.m_targetType': 9,
    }},
    'v1-skip-bab1': {'seed': 5, 'set': {
        'arg1': 264, 'arg3': 1,
        'DecodeEffect#0.ret.m_effectID': 54, 'DecodeEffect#0.ret.m_targetType': 1,
    }},
    'v1-skip-rtm9': {'seed': 6, 'set': {
        'arg1': 264, 'arg3': 1,
        'DecodeEffect#0.ret.m_effectID': 166, 'DecodeEffect#0.ret.m_targetType': 9,
    }},
    'v1-skip-rtm1': {'seed': 7, 'set': {
        'arg1': 264, 'arg3': 1,
        'DecodeEffect#0.ret.m_effectID': 166, 'DecodeEffect#0.ret.m_targetType': 1,
    }},
    # version != 0: two effects, first skipped (target type 1), second kept.
    'v1-2fx-mix': {'seed': 8, 'set': {
        'arg1': 528, 'arg3': 1,
        'DecodeEffect#0.ret.m_effectID': 54, 'DecodeEffect#0.ret.m_targetType': 1,
        'DecodeEffect#1.ret.m_effectID': 7, 'DecodeEffect#1.ret.m_targetType': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
