"""0x61D3E0 CUIControlButtonCharGenAppearanceLeft::OnLButtonClick, in a made-up world (tools/emu/world.py).

8 sets: the 6 seed draws found by the search in that module plus two steered
ones; together they reach 30 of the 32 basic blocks of the original.
- game-null: chitin.m_pObjectGame = 0, so the pGame != NULL condition fails
  and both sides `jcc` into the assert head 0x61D418 (`call 0x780C00`
  UtilAssert, id 0x352d) -- EQUAL(assert): the UtilAssert stub is noreturn
  and the termination record compares the stub name plus the prior call
  stream, which is empty on both sides (ours' own __LINE__ differs and does
  not matter).
- deny-retry: GetDeny is world.py's ERROR_CODES family, so its ret draws
  from the seed -- unless the set plants per-call tags.  Here the first call
  (`GetDeny#0.ret`) returns SHARED (4), so `cmp al,ds:0x851870; je 0x61D437`
  at 0x61D453 TAKES the loop head 0x61D437 (the block also executes by
  fall-through in every set, but a fall-through never fires the block hook),
  and the second call (`GetDeny#1.ret`) returns SUCCESS (0) and exits into
  the portrait-resref path.  The default stub action stays, so the out
  param still gets its heap object and the caller's `mov dl,[ecx+0x3e4a]`
  at 0x61D498 reads mapped memory (a rets-scripted build() hook that pops
  the action leaves *ptr unwritten and errors exactly there).  A constant
  SHARED cannot drive the loop: GetDeny's ret would never change, so it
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
    # ds:0x851873 = 0.
    'deny-retry': {'seed': 10, 'set': {'GetDeny#0.ret': 4, 'GetDeny#1.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
