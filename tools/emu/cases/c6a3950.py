"""0x6A3950 CGameAnimationTypeFlying::CGameAnimationTypeFlying ctor.

animationID & 0xF00 switch over 0x000 (AEAG), 0x100 (AGUL), 0x200 (AVUL),
0x300/0x400 (ABIR), default UtilAssert; a false-color setup then
ChangeDirection(facing) (left real on both sides so the SequenceSet
receives the per-arm sequence; m_falseColor is cleared before the
palette SetPaletteEntry branch, so the transparent-color path is not
taken).  Fixture: tools/emu/anim_ctor.py (c55cd70 Explosion2 shape).

Sets: the five id arms plus the default-assert arm, then two ChangeDirection
shapes.  The tail re-read against 6a3bdb..6a3c35: movzx dx,[esi+0x50c]
(m_extendDirectionTest = 8 from ds:0x85bb3c), cmp ax,dx, jle 0x6a3c25 ->
else arm SequenceSet(facing + 9*seq) with the raw dword; the then arm does
movsx eax,ax / edx = 0x10 - eax / and edx,0x8000000f / jns 0x6a3c16 (skip
fixup) else dec/or/inc (VC6 C-style negative modulo) / + 9*seq.  Sets
id-000/100/300 walk the else arm, id-200/400 the then arm's positive
modulo (16-10 = 6), and face17-negmod turns the fixup: 16-17 = -1, jns
0x6a3c0f NOT taken, dec/or/inc 0x6a3c11..0x6a3c15 -> -1, + 9*seq -> the
same SequenceSet(8) ours' C++ (16 - 17) % 16 = -1 computes.  No smaller
facing can reach the fixup: facing <= 8 takes the else arm and facing
9..16 leaves 16-facing non-negative.  NOTE: world.py search/--one cannot
steer these cases -- its generic settle/assemble never calls the module
build(), so it re-derives the stack args from seed/immediates and the
pins (id/facing) are ignored (a --one run showed facing 5-ish garbage
while id=0 stuck); committed-set runs for anim_ctor fixtures go through
run.py (oracle.py emu), which hands each SETS value straight to build()."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': 'CGameAnimationTypeFlying::CGameAnimationTypeFlying',
    'short': 'Flying::ctor',
    'exe': 0x6A3950,
    'ours': 'CGameAnimationTypeFlying::CGameAnimationTypeFlying',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeFlying',
    'this_size': 0x520,
    'members': ('m_animationID', 'm_currentVidCell', 'm_currentVidCellBase',
                'm_g1VidCellBase', 'm_charPalette', 'm_currentBamSequence',
                'm_currentBamDirection', 'm_falseColor',
                'm_extendDirectionTest'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {},
    'anchor': 'm_g1VidCellBase',
    'returns': 'ptr',
})


def build(side, inp, pe, addrs, ctx):
    return anim_ctor.build_anim(CASE, side, inp, pe, addrs, ctx)


SETS = {
    'id-000': dict(id=0x000, facing=3),
    'id-100': dict(id=0x100, facing=5),
    'id-200': dict(id=0x200, facing=10),
    'id-300': dict(id=0x300, facing=3),
    'id-400': dict(id=0x400, facing=10),
    'id-500-default-assert': dict(id=0x500, facing=3),
    # facing=17 > m_extendDirectionTest(8) takes the then arm and 16-17 < 0
    # turns the VC6 negative-modulo fixup (jns 0x6a3c0f not taken; dec/or/
    # inc at 0x6a3c11..0x6a3c15) -> SequenceSet(-1 + 9*seq); no committed
    # set with facing <= 16 can reach it.
    'face17-negmod': dict(id=0x000, facing=17),
}
