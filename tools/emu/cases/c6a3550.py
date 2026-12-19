"""0x6A3550 CGameAnimationTypeEffect::IncrementFrame().

Survey-337 batch 7 row — the larger group-switch body (323 B).  Body (exe
0x6A3550): UTIL_ASSERT(m_currentVidCell != NULL); switch (m_animationID &
0xF00):
- 0x000: if (m_currentBamSequence == 0 && CVidCell::IsEndOfSequence(FALSE))
  ++sequence, SequenceSet(seq), FrameSet(0); else FrameAdvance virtual;
- 0x100/0x200/0x300/0x400: FrameAdvance current; if shadow != NULL shadow
  FrameAdvance;
- 0x500..0x800: switch (m_animationID & 0xF0): 0x00/0x10 FrameAdvance current;
  default UtilAssert(FALSE);
- default UtilAssert(FALSE).
Ours (src/CGameAnimationTypeEffect.cpp:382) matches.  Direct CVidCell calls
are stubbed by address/map names (IsEndOfSequence 0x7AE010, SequenceSet
0x7AE290, FrameSet 0x7ADFF0); FrameAdvance is a fake-vtable slot-0 stub (exe
0x7ADFE0); UtilAssert is noreturn on both sides with all args masked so both
stop at the same assert call (c6eda20 precedent — the exe's returns in the
live image, ours never continues; the assert arms pin WHERE each side stops).
The group-000 seq!=0 set pins the short-circuit (IsEndOfSequence is not
called when the sequence is already non-zero).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeEffect::IncrementFrame',
    'short': 'AnimTypeEffect::IncrementFrame',
    'exe': 0x6A3550,
    'ours': ('map', '?IncrementFrame@CGameAnimationTypeEffect@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeEffect',
    'this_size': 0x600,
    'members': ('m_currentVidCell', 'm_currentVidCellShadow',
                'm_animationID', 'm_currentBamSequence'),
    'field_mapped': True,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'fa_orig': 0x7ADFE0,
        'fa_ours': ('map', '?FrameAdvance@CVidCell@@UAEHXZ'),
        'eos_orig': 0x7AE010,
        'eos_ours': ('map', '?IsEndOfSequence@CVidCell@@QAEHE@Z'),
        'seqset_orig': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frameset_orig': 0x7ADFF0,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    body = blk_alloc(0x100)
    shadow = blk_alloc(0x100)
    vt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(vt, struct.pack('<I', addrs['fa_' + side]))
    for blk in (body, shadow):
        m.uc.mem_write(blk, struct.pack('<I', vt))
    m.set_this(off['m_currentVidCell'],
               struct.pack('<I', 0 if inp['gate_null'] else body))
    m.set_this(off['m_currentVidCellShadow'],
               struct.pack('<I', shadow if inp['shadow'] else 0))
    m.set_this(off['m_animationID'], struct.pack('<H', inp['anim'] & 0xFFFF))
    m.set_this(off['m_currentBamSequence'],
               struct.pack('<H', inp['seq'] & 0xFFFF))
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': addrs['fa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    m.add_stub({'name': 'CVidCell::IsEndOfSequence', 'kind': 'code',
                'addr': addrs['eos_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': inp['eos']}})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['frameset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                'default': {'ret': 1}})
    return m


def _s(**kw):
    base = dict(anim=0x0000, seq=0, eos=0, shadow=0, gate_null=0)
    base.update(kw)
    return base


SETS = {
    'g000-seq0-eos1': _s(anim=0x0000, seq=0, eos=1),
    'g000-seq0-eos0': _s(anim=0x0000, seq=0, eos=0),
    'g000-seq1-eos1-shadow': _s(anim=0x0000, seq=1, eos=1, shadow=1),
    'g000-seq5-eos0-shadow': _s(anim=0x0000, seq=5, eos=0, shadow=1),
    'g100-eos0-shadow': _s(anim=0x0100, seq=0, eos=0, shadow=1),
    'g100-eos1-shadow': _s(anim=0x0100, seq=0, eos=1, shadow=1),
    'g200-noshadow': _s(anim=0x0200, shadow=0),
    'g200-shadow': _s(anim=0x0200, shadow=1),
    'g300-shadow': _s(anim=0x0300, shadow=1),
    'g400-noshadow': _s(anim=0x0400, shadow=0),
    'g400-shadow': _s(anim=0x04F0, shadow=1),
    'g500-nib0': _s(anim=0x0500),
    'g500-nib10': _s(anim=0x0510),
    'g600-nib0': _s(anim=0x0600),
    'g610-nib10': _s(anim=0x0610),
    'g700-nib20-assert': _s(anim=0x0720),
    'g800-nib0': _s(anim=0x0800),
    'g810-nib10': _s(anim=0x0810),
    'g900-default-assert': _s(anim=0x0900),
    'gf00-default-assert': _s(anim=0x0F00),
    'gate-null-assert': _s(anim=0x0000, gate_null=1),
    'gate-null-g500-assert': _s(anim=0x0500, gate_null=1),
}
