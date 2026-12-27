"""0x61D3E0 CUIControlButtonCharGenAppearanceLeft::OnLButtonClick, in a made-up world (tools/emu/world.py).

8 sets: the 6 seed draws found by the search in that module plus two steered
ones; together they reach 30 of the 32 basic blocks of the original.
- game-null: chitin.m_pObjectGame = 0, so the pGame != NULL condition fails
  and both sides `jcc` into the assert head 0x61D418 (`call 0x780C00`
  UtilAssert, id 0x352d) -- EQUAL(assert): the UtilAssert stub is noreturn
  and the termination record compares the stub name plus the prior call
  stream, which is empty on both sides (ours' own __LINE__ differs and does
  not matter).
- deny-retry: the GetDeny stub (CGameObjectArray::GetDeny, 0x599C70) runs a
  rets script [SHARED, SUCCESS], so the first call takes the loop head
  0x61D437 (`je 0x61D437` at 0x61D453 for SHARED, 0x61D45B for DENIED -- the
  block also executes by fall-through in every set, but a fall-through never
  fires the block hook) and the second exits into the portrait-resref path.
  A constant SHARED cannot drive it: GetDeny's ret never changes, so it
  would spin to the icount cap.
Still dark: 0x61D414 is fall-through-only (no jump targets it), 0x61D42E and
0x61D4C7 are dead tails behind the noreturn UtilAssert calls 0x61D41E/0x61D4C2
(the machine stops at the call, so the following add/jmp never execute).
"""
import world

CASE = world.case(0x61D3E0, 534, 'CUIControlButtonCharGenAppearanceLeft', 'CUIControlButtonCharGenAppearanceLeft::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 665},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 19},
    'draw-4': {'seed': 20},
    'draw-5': {'seed': 22},
    'game-null': {'seed': 10, 'set': {'chitin.m_pObjectGame': 0}},
    # The retry, driven once: GetDeny returns SHARED (4) on call 1 -- the
    # `cmp al,ds:0x851870; je 0x61D437` retry is taken -- and SUCCESS (0) on
    # call 2.  Gate constants are real image bytes: ds:0x851870 = 4 (SHARED),
    # ds:0x851871 = 5 (DENIED, never returned by GetDeny -- ours'
    # `rc == SHARED || rc == DENIED` keeps the arm for symmetry with the
    # exe's second je), ds:0x85186c = 0 (SUCCESS), requested level byte
    # ds:0x851873 = 0.  build() swaps the GetDeny stub's drawn ret for this
    # script.
    'deny-retry': {'seed': 10, 'set': {'deny-retry': 1}},
}


def build(side, inp, pe, addrs, ctx):
    m = world.build(CASE, side, inp, pe, addrs, ctx)
    if (inp.get('set') or {}).get('deny-retry'):
        # Swap the GetDeny closure (world stub, draws one constant ret) for a
        # scripted rets sequence [SHARED, SUCCESS]: call 1 returns 4 (the
        # `je 0x61D437` retry is taken), call 2 returns 0 (the loop exits).
        # The world.py callable returns before machine.py's rets machinery
        # runs, so the spec's 'action' must go; the recorded call lane keeps
        # the same _rec_args decode, and both sides consume the identical
        # script in lockstep, so call 1 vs call 2 can never desync.  Popping
        # the action also makes machine.py COMPARE the recorded args (a
        # callable action's record is excluded), which surfaces a benign ABI
        # artifact: both sides pass BYTE threadNum = THREAD_ASYNCH (0), but
        # the exe zero-extends (`xor ecx,ecx` 0x61D437 then
        # `mov cl,ds:0x851873` 0x61D439 before `push ecx` 0x61D447) while
        # ours loads the BYTE const into
        # an ECX that still holds a pointer and pushes the whole dword, so
        # only the declared BYTE width may be compared (arg_masks, idx2).
        for s in m.stubs.values():
            if s['name'] == 'CGameObjectArray::GetDeny':
                s.pop('action', None)
                s['rets'] = [4, 0]
                s['arg_masks'] = [None, None, 0xFF]
    return m
