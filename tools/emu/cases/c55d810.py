"""0x55D810 CGameAnimationType84EEB8::IncrementFrame().

Survey-337 batch 7 row — the rand-sequence-wrap body (305 B, no entry assert).
Body (exe 0x55D810):
- if (!CVidCell::IsEndOfSequence(FALSE) on m_currentVidCell): FrameAdvance
  current (virtual slot 0), and if m_currentVidCellShadow != NULL shadow
  FrameAdvance; return.
- if (m_bPlayOnce == TRUE): m_bRender = FALSE; return.
- if (m_bRandomSequence == TRUE): n = (BYTE)GetNumberSequences(FALSE) on the
  embedded m_g1VidCell; seq = n != 0 ? rand() % n : 0; SequenceSet(seq),
  FrameSet(0) on m_g1VidCell; if shadow != NULL the same two calls on
  embedded m_g1VidCellShadow; return.
- else: ++m_currentBamSequence; if (signed SHORT compare) seq >= (BYTE)
  GetNumberSequences(FALSE) (re-calling GetNumberSequences for the count):
  seq = (SHORT)((BYTE)n - 1); SequenceSet(seq), FrameSet(0) on g1; shadow
  same when non-NULL.

Ours (src/CGameAnimationType84EEB8.cpp:196) matches.  The embedded g1 cells'
addresses differ across sides by the derived-class layout shift (ours
+2), so this fixture uses c55cd70/c55d3a0's live this-shift: ours' `this`
starts 2 bytes lower, making every absolute field and embedded-cell address
coincide with the exe's — the SequenceSet/FrameSet receiver tokens therefore
compare unmasked and distinguish g1 from g1Shadow by block address.  Direct
CVidCell stubs: IsEndOfSequence 0x7AE010, GetNumberSequences 0x7ADF40,
SequenceSet 0x7AE290, FrameSet 0x7ADFF0, rand 0x7E8160 (cdecl); FrameAdvance
is slot 0 of a fake vtable (exe 0x7ADFE0).  Sizes come from the live PDB end.
"""

import struct

CASE = {
    'name': 'CGameAnimationType84EEB8::IncrementFrame',
    'short': 'AnimType84EEB8::IncrementFrame',
    'exe': 0x55D810,
    'ours': ('map', '?IncrementFrame@CGameAnimationType84EEB8@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType84EEB8',
    'this_size': 0x680,
    'members': ('m_currentVidCell', 'm_currentVidCellShadow',
                'm_g1VidCell', 'm_g1VidCellShadow', 'm_bRender',
                'm_currentBamSequence', 'm_bRandomSequence', 'm_bPlayOnce'),
    'field_mapped': True,
    'extra': {
        'eos_orig': 0x7AE010,
        'eos_ours': ('map', '?IsEndOfSequence@CVidCell@@QAEHE@Z'),
        'fa_orig': 0x7ADFE0,
        'fa_ours': ('map', '?FrameAdvance@CVidCell@@UAEHXZ'),
        'nseq_orig': 0x7ADF40,
        'nseq_ours': ('map', '?GetNumberSequences@CVidCell@@QAEFE@Z'),
        'seqset_orig': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frameset_orig': 0x7ADFF0,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
    },
    'returns': 'void',
}

_TRACKED = ('m_currentVidCell', 'm_currentVidCellShadow', 'm_g1VidCell',
            'm_g1VidCellShadow', 'm_bRender', 'm_currentBamSequence',
            'm_bRandomSequence', 'm_bPlayOnce')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    off_o, off_u = ctx['off']['orig'], ctx['off']['ours']
    shift = off_o['m_g1VidCell'] - off_u['m_g1VidCell']
    for name in _TRACKED:
        assert off_o[name] - off_u[name] == shift, (name, off_o[name], off_u[name])
    BLK_PTR[0] = BLK_LO
    pad = blk_alloc(0x10)          # keep the shifted ours this 16-alignable
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    if side == 'ours' and shift:
        this = ((BLK_PTR[0] + 0xF) & ~0xF) + shift
        BLK_PTR[0] = this + size
    else:
        this = blk_alloc(size)
    body = blk_alloc(0x100)
    shadow = blk_alloc(0x100)
    vt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(vt, struct.pack('<I', addrs['fa_' + side]))
    for blk in (body, shadow):
        m.uc.mem_write(blk, struct.pack('<I', vt))
    m.set_this(off['m_currentVidCell'], struct.pack('<I', body))
    m.set_this(off['m_currentVidCellShadow'],
               struct.pack('<I', shadow if inp['shadow'] else 0))
    m.set_this(off['m_bRender'], struct.pack('<B', inp['render']))
    m.set_this(off['m_currentBamSequence'],
               struct.pack('<H', inp['seq'] & 0xFFFF))
    m.set_this(off['m_bRandomSequence'], struct.pack('<B', inp['random']))
    m.set_this(off['m_bPlayOnce'], struct.pack('<B', inp['play']))
    m.add_stub({'name': 'CVidCell::IsEndOfSequence', 'kind': 'code',
                'addr': addrs['eos_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': inp['eos']}})
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': addrs['fa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    m.add_stub({'name': 'CVidCell::GetNumberSequences', 'kind': 'code',
                'addr': addrs['nseq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': inp['nseq']}})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['frameset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                'default': {'ret': 1}})
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['rnd']}})
    return m


def _s(**kw):
    base = dict(eos=0, shadow=0, render=1, seq=0, random=0, play=0,
                nseq=5, rnd=17)
    base.update(kw)
    return base


SETS = {
    'not-end-noshadow': _s(eos=0, shadow=0),
    'not-end-shadow': _s(eos=0, shadow=1),
    'playonce-end': _s(eos=1, play=1, render=1),
    'playonce-render0': _s(eos=1, play=1, render=0),
    'playonce-over-random': _s(eos=1, play=1, random=1, render=1, shadow=1),
    'random-wrap-noshadow': _s(eos=1, random=1, nseq=5, rnd=17),
    'random-wrap-shadow': _s(eos=1, random=1, nseq=5, rnd=17, shadow=1),
    'random-zero-nseq': _s(eos=1, random=1, nseq=0, rnd=17),
    'random-zero-nseq-shadow': _s(eos=1, random=1, nseq=0, rnd=17, shadow=1),
    'random-rand0': _s(eos=1, random=1, nseq=5, rnd=0),
    'random-nseq1': _s(eos=1, random=1, nseq=1, rnd=99),
    'random-mod-point': _s(eos=1, random=1, nseq=7, rnd=20, shadow=1),
    'seq-inc-no-wrap': _s(eos=1, seq=1, nseq=5),
    'seq-inc-no-wrap-shadow': _s(eos=1, seq=1, nseq=5, shadow=1),
    'seq-wrap': _s(eos=1, seq=4, nseq=5, shadow=1),
    'seq-unit-wrap': _s(eos=1, seq=0, nseq=1),
    'seq-zero-nseq-wrap': _s(eos=1, seq=0, nseq=0),
    'seq-negative-signed': _s(eos=1, seq=0xFFFE, nseq=5),
    'seq-smax-wrap': _s(eos=1, seq=0x7FFF, nseq=5),
    'eos-nonzero-value': _s(eos=2, play=1, render=1),
    'eos-nonzero-seq': _s(eos=0xFF, seq=1, nseq=5),
}
