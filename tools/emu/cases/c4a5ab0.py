"""0x4A5AB0 CGameEffectBerserk::OnRemove, in a made-up world (tools/emu/world.py).

5 sets; they reach 16 of the 16 basic blocks of the original.  Everything
missed hangs off `m_dwFlags == 2` (exe `cmp [edi+0x1c],2; jne 0x4a5bba`
4a5ad0-4a5ad6): the draw corpus never hit 2 on a dword.  With it pinned,
IcewindMisc::GetSpellResrefEffects (0x586220) is stubbed sret; the seeds
make its drawn list empty (loop skipped, just the destroy walk + tail) or
3 nodes (the copy loop runs 3x: m_target +0x84/+0x88, m_sourceRes
+0x90 via CResRef::operator= 0x78ac30, m_casterLevel +0xc4, then
CGameSprite::AddEffect via vtable+0x78 -- 4a5b12..4a5b6f), and the tail
is CGameEffect::PlaySound("EFF_E05") on both paths.  4a5bba itself is
the flags != 2 jne target (on the flags == 2 path it is entered by
fall-through mid-block), which the three draws cover.
"""
import world

CASE = world.case(0x4A5AB0, 308, 'CGameEffectBerserk', 'CGameEffectBerserk::OnRemove', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'flags2-empty': {'seed': 1, 'set': {'this.m_dwFlags': 2}},
    'flags2-3effects': {'seed': 2, 'set': {'this.m_dwFlags': 2, 'this.m_casterLevel': 7}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
