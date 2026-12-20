"""Emulate CResCellHeader::GetFrame (exe 0x77FDA0) against ours.

exe shape (iwd2.exe, 153 bytes, no calls at all -- pure member logic):
  0x77FDA0  mov edx,[ecx+0x64]           ; m_pFrameList
  guards: cmp 0 on +0x64 (m_pFrameList), +0x60 (m_pSequences), +0x5C
          (m_pFrames) -> NULL exit 0x77FE32
  0x77FDA7+ movzx of [esp+0xC]           ; nSequence (arg1, WORD)
  mov bx,[eax+edi*4+2]                   ; Seq[nSequence].nStartingFrame
          (sequenceTableEntry_st stride 4, nStartingFrame at +2)
  add ebx, nFrame (arg2, WORD)           ; + nFrame
  mov dx,[edx+ebx*2]                     ; idx = m_pFrameList[index] (WORD)
  0x77FDDD  cmp dx,0xFFFF                ; -1 sentinel -> NULL
  normal arm 0x77FDEC-0x77FDFA: &m_pFrames[idx] (frameTableEntry_st
          stride 12), ret 0xC @0x77FDFA
  double arm 0x77FDFD-0x77FE2F: and edx,0xffff; 0x77FE03 lea eax,[ecx+
          0x6A] (&m_doubleSizeFrameEntry); 0x77FE06/09 &Frames[idx];
          3 dword copies (0x77FE0E-0x77FE1D), then shl 1 on WORDs
          nCenterX [dest+4], nCenterY [dest+6], nWidth [dest+0],
          nHeight [dest+2] (0x77FE20-0x77FE2B), ret 0xC @0x77FE2F
          returning &m_doubleSizeFrameEntry
  0x77FE32  xor eax,eax / pops / 0x77FE36 ret 0xC   (all NULL/-1 exits)

ours: src/CResCellHeader.cpp CResCellHeader::GetFrame -- twin of
CResCell::GetFrame with the 0xFFFF sentinel fix already in (d5998c81a,
exe 0x77FDDD), same guard trio, index math, normal arm &m_pFrames[nIndex],
double arm copies into m_doubleSizeFrameEntry and doubles the four WORD
fields.

Layout: the members in play sit at EQUAL offsets both sides -- PDB-
verified ours m_doubleSizeFrameEntry 0x6A, m_bParsing 0x76, pointers
0x5C/0x60/0x64 (an earlier working note claiming a +2 drift past
m_nFrameListSize was wrong; the run's double-arm writes/ret land at
this+0x6A on BOTH sides).  Two defences stay in place anyway, both
cheap and both correct if a rebuild ever shifts ours:
  - field_mapped True: the double arm's write lanes (3 dwords + 4 WORD
    doublings inside the entry) compare through the live exe/PDB field
    map instead of raw this-offsets (ours also coalesces the two
    leading dwords into one 8-byte store; EQUAL(state,layout) accepted).
  - the double arm RETURNS &m_doubleSizeFrameEntry -- a this-relative
    pointer.  Per-machine sents= (Machine kwarg, checked FIRST in
    _norm; c7cd5e0 precedent) pins each side's OWN slot to the shared
    token 'sent:dsframe', keeping the ret assert an exact identity
    regardless of drift.  Module SENT cannot do this because run_case
    builds BOTH machines before either starts.

Fixture: this + three bump-allocated arrays (sequences 2x4B, frame list
6xWORD, frames 2x12B); array-pointer seeds go through ctx['off'][side]
(exe headers for the orig lane, ours' build PDB for ours -- c77ff50
pattern).  The three scalar stack args are seeded post-construction via
Machine.set_arg -- Machine.start() pushes the cell values at start
time, so an unseeded cell would push 0 in every set (c77f520 lesson).
No stubs -- the function makes no calls.
"""

from pathlib import Path
from struct import pack

CASE = {
    'name': 'CResCellHeader::GetFrame',
    'short': 'guards; idx=FrameList[nFrame+Seq[nSequence].nStartingFrame]; '
             '-1->NULL; &Frames[idx] or doubled copy @m_doubleSizeFrameEntry',
    'exe': 0x77FDA0,
    'ours': ('map', '?GetFrame@CResCellHeader@@QAEPAUframeTableEntry_st@@GGH@Z'),
    'convention': 'thiscall',
    'this_class': 'CResCellHeader',
    'this_size': 0x90,
    'members': ('m_pFrames', 'm_pSequences', 'm_pFrameList',
                'm_doubleSizeFrameEntry', 'm_bParsing'),
    'field_mapped': True,
    'vptr_norm': False,
    'extra': {},
    'returns': 'ptr',
}

# fixture keys:
#   pfl/pseq/pf          0 = NULL out m_pFrameList / m_pSequences / m_pFrames
#   nseq/nfrm/dbl        the three stack args (WORD, WORD, BOOL)
#   start0/start1        sequenceTableEntry_st[0/1].nStartingFrame
#   idxv                 WORD stored at frame-list indices 3 and 4
#   w/h/cx/cy/off        frameTableEntry_st[1] fields (the indexed entry)
SETS = {
    's1_null_framelist': dict(pfl=0, pseq=1, pf=1, nseq=0, nfrm=0, dbl=0,
                              start0=3, start1=1, idxv=1,
                              w=0x11, h=0x22, cx=0x33, cy=0x44, off=0x55555555),
    's2_null_sequences': dict(pfl=1, pseq=0, pf=1, nseq=0, nfrm=0, dbl=0,
                              start0=3, start1=1, idxv=1,
                              w=0x11, h=0x22, cx=0x33, cy=0x44, off=0x55555555),
    's3_null_frames':    dict(pfl=1, pseq=1, pf=0, nseq=0, nfrm=0, dbl=0,
                              start0=3, start1=1, idxv=1,
                              w=0x11, h=0x22, cx=0x33, cy=0x44, off=0x55555555),
    's4_normal':         dict(pfl=1, pseq=1, pf=1, nseq=0, nfrm=0, dbl=0,
                              start0=3, start1=1, idxv=1,
                              w=0x11, h=0x22, cx=0x33, cy=0x44, off=0x55555555),
    's5_reach':          dict(pfl=1, pseq=1, pf=1, nseq=0, nfrm=1, dbl=0,
                              start0=3, start1=1, idxv=1,
                              w=0x11, h=0x22, cx=0x33, cy=0x44, off=0x55555555),
    's6_neg1':           dict(pfl=1, pseq=1, pf=1, nseq=0, nfrm=0, dbl=0,
                              start0=3, start1=1, idxv=0xFFFF,
                              w=0x11, h=0x22, cx=0x33, cy=0x44, off=0x55555555),
    's7_double':         dict(pfl=1, pseq=1, pf=1, nseq=0, nfrm=0, dbl=1,
                              start0=3, start1=1, idxv=1,
                              w=0x11, h=0x22, cx=0x33, cy=0x44, off=0x55555555),
    's8_double_trunc':   dict(pfl=1, pseq=1, pf=1, nseq=0, nfrm=0, dbl=1,
                              start0=3, start1=1, idxv=1,
                              w=0x8001, h=0x8002, cx=0x8003, cy=0x8004,
                              off=0x55555555),
    's9_seqsel':         dict(pfl=1, pseq=1, pf=1, nseq=1, nfrm=0, dbl=0,
                              start0=3, start1=1, idxv=1,
                              w=0x11, h=0x22, cx=0x33, cy=0x44, off=0x55555555),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    # Per-side offsets LIVE from the run's layout (ctx['off'], c77ff50
    # pattern): exe headers for the orig lane, ours' build PDB for ours.
    # The three array pointers sit at equal offsets on both sides; the
    # drifted m_doubleSizeFrameEntry is used only for the sents= ret
    # token below.
    off = ctx['off'][side]
    offs = dict(pframes=off['m_pFrames'], pseqs=off['m_pSequences'],
                pflist=off['m_pFrameList'])

    vm = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))

    # bump arrays (identical order/values both sides keeps addresses equal)
    seqs = blk_alloc(8)      # 2 x sequenceTableEntry_st {nFrames, nStartingFrame}
    flist = blk_alloc(12)    # 6 x WORD frame indices
    frames = blk_alloc(24)   # 2 x frameTableEntry_st (12 B)

    # scalar stack args as 'val' cells (nSequence, nFrame, bDoubleSize);
    # seeded post-construction with set_arg -- Machine.start() pushes the
    # cell values, so a cell left zeroed would push 0 for every set
    cells = []
    for nm in ('nseq', 'nfrm', 'dbl'):
        a = blk_alloc(4)
        cells.append((nm, a, 4, 'val'))

    dsf = vm + (0x6A if side == 'orig' else off['m_doubleSizeFrameEntry'])
    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                cells, sents={'dsframe': dsf})

    m.set_arg('nseq', 0, pack('<I', inp['nseq']))
    m.set_arg('nfrm', 0, pack('<I', inp['nfrm']))
    m.set_arg('dbl', 0, pack('<I', inp['dbl']))

    m.uc.mem_write(seqs + 0, pack('<HH', 7, inp['start0']))
    m.uc.mem_write(seqs + 4, pack('<HH', 9, inp['start1']))
    m.uc.mem_write(flist, pack('<6H', 1, 1, 2, inp['idxv'], inp['idxv'],
                               0xFFFF))
    m.uc.mem_write(frames + 12, pack('<HHHHi', inp['w'], inp['h'],
                                     inp['cx'], inp['cy'], inp['off']))

    m.uc.mem_write(vm + offs['pframes'],
                   pack('<I', frames if inp['pf'] else 0))
    m.uc.mem_write(vm + offs['pseqs'],
                   pack('<I', seqs if inp['pseq'] else 0))
    m.uc.mem_write(vm + offs['pflist'],
                   pack('<I', flist if inp['pfl'] else 0))
    return m
