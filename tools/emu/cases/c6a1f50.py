"""0x6A1F50 CGameAnimationTypeEffect::CGameAnimationTypeEffect ctor.

animationID & 0xF00 switch over 0x000 (SPFLAMES seq/frame), 0x100
(SPCHUNKS+SPSHADOW, palette ranges, GetNumberSequences/rand,
GetSequenceLength/rand, body+shadow SequenceSet/FrameSet), 0x200
(SPBLOOD, nibble 0x00..0x40 sequence 0..4 + default assert), 0x300
(SPSMPUFF, translucent, seq = low nibble), 0x400 (SKLH/GLPHWRDH +
SPSHADOW, nibble 00/10 + assert), 0x500/0x600 (STNKCLDD nibbles),
0x700 (GREASEH/D), 0x800 (WEBENTH/D) + default assert; then
ChangeDirection(facing).  Fixture: anim_ctor.py (m_palette anchor)."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': 'CGameAnimationTypeEffect::CGameAnimationTypeEffect',
    'short': 'Effect::ctor',
    'exe': 0x6A1F50,
    'ours': 'CGameAnimationTypeEffect::CGameAnimationTypeEffect',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeEffect',
    'this_size': 0x600,
    'members': ('m_animationID', 'm_currentVidCell',
                'm_currentVidCellShadow', 'm_g1VidCell',
                'm_g1VidCellShadow', 'm_palette', 'field_5DE',
                'm_translucent', 'm_bRender', 'field_5E1',
                'm_currentBamSequence', 'm_currentBamDirection',
                'm_extendDirectionTest', 'field_5E7'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {},
    'anchor': 'm_g1VidCell',
    'palette_member': 'm_palette',
    'returns': 'ptr',
})


def build(side, inp, pe, addrs, ctx):
    return anim_ctor.build_anim(CASE, side, inp, pe, addrs, ctx)


_RAND = dict(nseq=5, seqlen=4, rnd=7)

SETS = {
    'g000': dict(id=0x000, facing=2),
    'g000-facing10': dict(id=0x000, facing=10),
    # deciding set for the 0x6a2223 zero-store: plants 0xFFFF into
    # m_currentBamSequence so the exe's `mov WORD PTR [edi+0x5e2],bx` shows
    # (zero-filled fixture otherwise hides it); ours' bare 0x000 arm left the
    # planted garbage -> DIFF pre-fix. Also the tail ChangeDirection reads
    # the member (SequenceSet(9*seq +- dir)), so the SequenceSet arg diffs too.
    'g000-seq-plant': dict(id=0x000, facing=2, seq=0xFFFF),
    # plant mechanic control: family 0x700 stores 0 at 0x6a2d79 on BOTH
    # sides, so the same plant must stay EQUAL (proves the hook fires).
    'g700-seq-plant': dict(id=0x700, facing=2, seq=0xFFFF),
    'g100-rand': dict(id=0x100, facing=3, **_RAND),
    'g100-nseq0': dict(id=0x100, facing=3, nseq=0, seqlen=4, rnd=7),
    'g100-seqlen0': dict(id=0x100, facing=3, nseq=5, seqlen=0, rnd=7),
    'g200-n0': dict(id=0x200, facing=3, **_RAND),
    'g200-n1': dict(id=0x210, facing=3, **_RAND),
    'g200-n2': dict(id=0x220, facing=3, **_RAND),
    'g200-n3': dict(id=0x230, facing=3, **_RAND),
    'g200-n4': dict(id=0x240, facing=3, **_RAND),
    'g200-seqlen0': dict(id=0x200, facing=3, nseq=5, seqlen=0, rnd=7),
    'g200-n5-assert': dict(id=0x250, facing=3, **_RAND),
    'g300-n0': dict(id=0x300, facing=3),
    'g300-n5': dict(id=0x305, facing=10),
    'g400-n0': dict(id=0x400, facing=3, **_RAND),
    'g400-n1': dict(id=0x410, facing=3, **_RAND),
    'g400-n2-assert': dict(id=0x420, facing=3, **_RAND),
    'g500-n0': dict(id=0x500, facing=3),
    'g500-n1': dict(id=0x510, facing=3),
    'g500-n2-assert': dict(id=0x520, facing=3),
    'g600-n0': dict(id=0x600, facing=3),
    'g600-n1': dict(id=0x610, facing=3),
    'g600-n2-assert': dict(id=0x620, facing=3),
    'g700-n0': dict(id=0x700, facing=3),
    'g700-n1': dict(id=0x710, facing=3),
    'g700-n2-assert': dict(id=0x720, facing=3),
    'g800-n0': dict(id=0x800, facing=3),
    'g800-n1': dict(id=0x810, facing=3),
    'g800-n2-assert': dict(id=0x820, facing=3),
    'g900-default-assert': dict(id=0x900, facing=3),
}
