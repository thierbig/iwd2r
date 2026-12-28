"""0x5D7F70 CScreenCharacter::UpdateCustomPortraitsPanel, in a made-up world (tools/emu/world.py).

8 sets, the five search draws plus three hand sets; they reach 34 of the 40
basic blocks of the original.  The search never NULLs a pointer, so its draws
always walk the happy path.  p-game-null sets chitin.m_pObjectGame to 0 so the
pGame assert at 0x5D7FD0 (line 2015) fires; portrait-small-null and
portrait-large-null answer `this+0x30.GetPanel(0x13).GetControl(0x1)` /
`...GetControl(0x0)` with 0 so the pPortrait asserts at 0x5D7FF9 (line 2019)
and 0x5D80A2 (line 2032) fire — each answer is only used after its assert
(SetPortrait/UpdateLabel), so nothing dangles.
Still unreached: the FindIndex-pos asserts at 0x5D804B (line 2024) and
0x5D80F4 (line 2037) already fire in search draws, but their `add esp,0x10`
continuations 0x5D8050/0x5D80F9 — like the tails 0x5D7FE5/0x5D800E/0x5D80B7
behind the other UtilAssert 0x780C00 calls — can never run.
0x5D816E is not unreachable at all - it is the shared SEH-restore
epilogue (mov ecx,[esp+0x14]; pop edi/esi; mov fs:0x0,ecx; add esp,0x18;
ret 0x4): every completing call falls into it from 0x5d816d (pop ebx)
with no branch in between, so the block hook never fires mid-TB - a
miss that means executed (it is the only path to the only ret, so every
EQUAL verdict proves it ran).  What no set can decide is the EARLY-EXIT
entry into it: `je 0x5d7fa9` targets 0x5d816e when GetPanel(0x13) returns
null, but the same result is already dereferenced unchecked by GetControl(4)
at 0x5d7f9c (CUIPanel::GetControl 0x4d2ca0 reads [ecx+0x8] as its first
instruction), so the null arm never runs in a real process.  Pinning
`this+0x30.GetPanel(0x13)` to 0 makes the original die inside the GetControl
stub on the null receiver, which the harness reports as ERROR (the guard
stop leaves EIP off the return magic, so run_case never reaches the
terminated check); ours is 1:1 (unguarded pPanel->GetControl(4) before the
pPanel != NULL check) and faults just the same in a real process.
"""
import world

CASE = world.case(0x5D7F70, 529, 'CScreenCharacter', 'CScreenCharacter::UpdateCustomPortraitsPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 8},
    'p-game-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    'portrait-small-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x13).GetControl(0x1)': 0}},
    'portrait-large-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x13).GetControl(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
