"""0x4D5070 CUIControlButton::Render, in a made-up world (tools/emu/world.py).

24 sets: 80 of the 83 basic blocks, all EQUAL. The tint arms
0x4D5297/0x4D52A1/0x4D52AE/0x4D52B3/0x4D52CA/0x4D52CF (fixed 0xb4b4b4 then
0x505050 through the shared setter 0x7ACD60) are reached by the
field_64C==0 + m_bEnabled==0 pins (draw-1 and the flags-* base pins); the
grey-arm answer only works because world.py TWINS 0x7ACD60 as
CVidImage::SetTintColor — the exe serves CVidImage::SetTintColor and
CAIObjectType::SetRadius with that one function, and the signature
database binds the address to the latter.

The flags-* sets drive the whole per-line text loop (BKTextOut 0x79E340
at 0x4D564C fires once per line): the 4-bit alignment tree at
0x4D5311..0x4D53EF (0x4D5323 width-mult, 0x4D5332 width+0x65c,
0x4D534F/0x4D53D1 centre halves, 0x4D5372/0x4D5394 vtable-mult arms) and
the in-loop arms 0x4D5426/0x4D5435/0x4D544A/0x4D5460/0x4D547F/0x4D54A7/
0x4D54AF/0x4D553E/0x4D558A. They all use seed 0 — with seed 5 the planted
m_cVidCell.pRes Demands NULL and Render returns 0 before the VidCell
draw, so the loop never runs.

draw-13 is the witness for the BYTE line count: the exe reads
BYTE [esi+0x64a] (0x4D5334/0x4D5351/0x4D53BA/0x4D53EF/0x4D5655), so 256
lines wrap to 0; ours read the full SHORT (fixed in src).

Missed 3: 0x4D50A7 (dead store, [esp+0xc] written twice at 0x4D50A1/
0x4D50A7, never read), 0x4D5250 (dead tail after the noreturn UtilAssert
0x780C00, live path jne 0x4D5253 skips it), 0x4D5516 (fallthrough of
jle 0x4D5514 — a value-gated duplicate of the sibling arm 0x4D553E, same
vtable-mult formula recomputed; 0x4D553E is covered EQUAL on every input).
"""
import world

CASE = world.case(0x4D5070, 1584, 'CUIControlButton', 'CUIControlButton::Render', skip=('m_delete', 'm_delete'))

SETS = {
    'draw-0': {'seed': 8, 'fix': {}},
    'draw-1': {'seed': 3, 'set': {'this.field_64C': 0}, 'fix': {}},
    'draw-2': {'seed': 0, 'set': {'this.m_bActive': 1, 'this.m_nTextFlags': 17}, 'fix': {}},
    'draw-3': {'seed': 30, 'fix': {}},
    'draw-4': {'seed': 5, 'set': {'BKLock#0.ret': 1}, 'fix': {}},
    'draw-5': {'seed': 0, 'fix': {}},
    'draw-6': {'seed': 1, 'fix': {}},
    'draw-7': {'seed': 4, 'fix': {}},
    'draw-8': {'seed': 5, 'fix': {}},
    'draw-9': {'seed': 39, 'fix': {}},
    'draw-10': {'seed': 0, 'set': {'this.m_bInactiveRender': 1}, 'fix': {}},
    'draw-11': {'seed': 8, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-12': {'seed': 0, 'set': {
        'this.m_bInactiveRender': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    # The text path needs the receiver armed: m_bActive takes the 0x4D50AB
    # gate, m_bPressed the 0x4D5261 inset arm, field_64C==0 + m_bEnabled==0
    # the tint arm at 0x4D5297. flags then picks the alignment arms; 2
    # lines drive the per-line loop body.
    'flags-18': {'seed': 0, 'set': {
        'this.m_bActive': 1, 'this.m_bPressed': 1, 'this.field_64C': 0,
        'this.m_bEnabled': 0, 'this.m_nTextFlags': 24, 'this.m_nTextLines': 2}},
    'flags-14': {'seed': 0, 'set': {
        'this.m_bActive': 1, 'this.m_bPressed': 1, 'this.field_64C': 0,
        'this.m_bEnabled': 0, 'this.m_nTextFlags': 20, 'this.m_nTextLines': 2}},
    'flags-1b': {'seed': 0, 'set': {
        'this.m_bActive': 1, 'this.m_bPressed': 1, 'this.field_64C': 0,
        'this.m_bEnabled': 0, 'this.m_nTextFlags': 27, 'this.m_nTextLines': 2}},
    'flags-10': {'seed': 0, 'set': {
        'this.m_bActive': 1, 'this.m_bPressed': 1, 'this.field_64C': 0,
        'this.m_bEnabled': 0, 'this.m_nTextFlags': 16, 'this.m_nTextLines': 1}},
    'flags-08': {'seed': 0, 'set': {
        'this.m_bActive': 1, 'this.m_bPressed': 1, 'this.field_64C': 0,
        'this.m_bEnabled': 0, 'this.m_nTextFlags': 8, 'this.m_nTextLines': 1}},
    # 0x12: 0x10-set + the other align bit — turns the 0x4D544A width-extent
    # arm (the last text-tree block short of the dead tails)
    'flags-12': {'seed': 0, 'set': {
        'this.m_bActive': 1, 'this.m_bPressed': 1, 'this.field_64C': 0,
        'this.m_bEnabled': 0, 'this.m_nTextFlags': 18, 'this.m_nTextLines': 1}},
    'flags-05': {'seed': 0, 'set': {
        'this.m_bActive': 1, 'this.m_bPressed': 1, 'this.field_64C': 0,
        'this.m_bEnabled': 0, 'this.m_nTextFlags': 5, 'this.m_nTextLines': 1}},
    'flags-06': {'seed': 0, 'set': {
        'this.m_bActive': 1, 'this.m_bPressed': 1, 'this.field_64C': 0,
        'this.m_bEnabled': 0, 'this.m_nTextFlags': 6, 'this.m_nTextLines': 1}},
    'flags-02': {'seed': 0, 'set': {
        'this.m_bActive': 1, 'this.m_bPressed': 1, 'this.field_64C': 0,
        'this.m_bEnabled': 0, 'this.m_nTextFlags': 2, 'this.m_nTextLines': 2}},
    'flags-00': {'seed': 0, 'set': {
        'this.m_bActive': 1, 'this.m_bPressed': 1, 'this.field_64C': 0,
        'this.m_bEnabled': 0, 'this.m_nTextFlags': 0, 'this.m_nTextLines': 1}},
    # the line count is a BYTE at [esi+0x64a]: 256 wraps to 0 lines drawn
    'draw-13': {'seed': 30, 'set': {'this.m_nTextLines': 256}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
