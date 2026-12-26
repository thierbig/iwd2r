"""Emulate CResCell::GetFrame (exe 0x77F520) against ours.

exe shape (iwd2.exe, 153 bytes, no calls at all -- pure member logic):
  0x77F52D  cmp [ecx+0x64], 0            ; m_pFrameList NULL?  -> 0x77F5B2
  0x77F533  cmp [ecx+0x60], 0            ; m_pSequences NULL?  -> 0x77F5B2
  0x77F539  cmp [ecx+0x5C], 0            ; m_pFrames NULL?     -> 0x77F5B2
  0x77F53B  movzx ebx, [esp+0xC]         ; nSequence (arg1, WORD)
  0x77F548  mov bx, [eax+ebx*4+2]        ; Seq[nSequence].nStartingFrame
            (sequenceTableEntry_st stride 4, nStartingFrame at +2)
  0x77F554  add ebx, [esp+0x14]&0xffff   ; + nFrame (arg2, WORD)
  0x77F558  movzx edx, [edx+ebx*2]       ; idx = m_pFrameList[index] (WORD)
  0x77F55D  cmp edx, 0xFFFF              ; -1 sentinel -> NULL
  0x77F564  test [esp+0x18], ...         ; bDoubleSize (arg3)
  0x77F56C  (normal arm)  lea ecx,[edx+edx*2]; lea eax,[esi+ecx*4]
            -> &m_pFrames[idx], frameTableEntry_st stride 12, ret 0xC
  0x77F57D  (double arm)  lea eax,[ecx+0x6E]  ; &m_doubleSizeFrameEntry
            3 dword copies &Frames[idx] -> +0x6E/+0x72/+0x76
            (0x77F58E-0x77F59C), then shl 1 on WORDs nCenterX [ecx+0x72],
            nCenterY [ecx+0x74], nWidth [eax], nHeight [ecx+0x70]
            (0x77F59E-0x77F5AB), ret 0xC returning &m_doubleSizeFrameEntry
  0x77F5B2  pop edi / xor eax,eax / pop esi / ret 0xC   (all NULL/-1 exits)

ours: src/CResCell.cpp CResCell::GetFrame -- same guard trio, same index
math, -1 sentinel, normal arm returns &m_pFrames[nIndex], double arm
copies into m_doubleSizeFrameEntry and doubles the four WORD fields.
PDB probe: ours' CResCell layout is exe-equal here (m_pFrames 0x5C,
m_pSequences 0x60, m_pFrameList 0x64, m_nFrameListSize 0x68,
m_doubleSizeFrameEntry 0x6E, entry stride 12), so the double-arm return
compares as blk+0x6e on both sides with no field mapping.

Fixture: this + three bump-allocated arrays (sequences 2x4B, frame list
6xWORD, frames 2x12B); pointers seeded per side (exe offsets here, ours
via layout.our_offsets). No stubs -- the function makes no calls.
"""

from pathlib import Path
from struct import pack

CASE = {
    'name': 'CResCell::GetFrame',
    'short': 'guards; idx=FrameList[nFrame+Seq[nSequence].nStartingFrame]; '
             '-1->NULL; &Frames[idx] or doubled copy @+0x6E',
    'exe': 0x77F520,
    'ours': 'CResCell::GetFrame',
    'convention': 'thiscall',
    'this_class': 'CResCell',
    'this_size': 0x80,
    'members': (),
    'field_mapped': False,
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

_EXE_OFFS = {'pframes': 0x5C, 'pseqs': 0x60, 'pflist': 0x64}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ccell = layout.our_offsets(pdb, 'CResCell')
        offs = dict(pframes=ccell['m_pFrames'][0],
                    pseqs=ccell['m_pSequences'][0],
                    pflist=ccell['m_pFrameList'][0])
    else:
        offs = dict(_EXE_OFFS)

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

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                cells)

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
