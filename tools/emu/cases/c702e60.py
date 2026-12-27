"""0x702E60 CGameSprite::GetLength, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; the official tally of the
case-corpus union is 43 of the 50 basic blocks of the original.  draw-5/
draw-6 pin verbalConstant out of range (<0 / >=64): both sides take the
exe tail at 0x70311f (dtor + `xor eax` return 0).

Missed blocks, all unreachable (verified against ours' source):
- 0x702fe8/0x702ff6/0x702ffa/0x703002: the CancelRequest arm of the
  inlined cSound.SetResRef — needs `pRes && cResRef != "" && bLoading`,
  but CTlkTable::Fetch (src/CTlkTable.cpp:91) always calls
  SetResRef(..., FALSE, TRUE) so bLoading stays FALSE on a fresh STR_RES.
- 0x70301d/0x703038: the `cNewResRef == ""` arm — CRuleTables::
  GetCustomSound (src/CRuleTables.cpp:3198) always formats "01".."64",
  so the concat result is never empty.
- 0x702fd2: high dword of the `cResRef != cNewResRef` compare — needs
  the tlk sound ref and the soundset-derived resref to agree on their
  first 4 bytes, which no seed produces.
"""
import world

CASE = world.case(0x702E60, 770, 'CGameSprite', 'CGameSprite::GetLength')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 10},
    'draw-5': {'seed': 5, 'args': [-1]},
    'draw-6': {'seed': 5, 'args': [64]},
    'draw-7': {'seed': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
