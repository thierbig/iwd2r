"""8049952 CVidCell::GetCurrentCenterPoint -- differential emu case.

Exe 0x7AD520 (this = CVidCell, ret 8): pRes (this+0xA8) NULL -> zero the
out block and return FALSE; Demand(&bDemanded) (0x7AD490) FALSE -> zero the
out and return FALSE. Then the current sequence/frame selection shared with
the GetFrameCenterPoint fixture: exe-only CResRef::operator!= (0x78AB40)
chooses the [this+0xB8] current header/sequences blocks when the cell's
resref differs from the empty global, else pRes+0x54/+0x58 ('dbl' at
pRes+0x7E picks +0x58) and pRes+0x60; sequence = current (this+0xC6) if
unsigned < header nSequences (byte +0xA) else 0; frame = current (this+0xC4)
if < sequence nFrames (WORD at seq*4), else field_C8 (this+0xC8) 0 ->
nFrames-1, else modulo (or 0 when nFrames <= 0); negative residue wraps
under field_C8. CResCell/CResCellHeader GetFrame at this+0xD6 returns the
FRAMEENTRY*; success writes the out block and returns TRUE; NULL returns
FALSE leaving the out untouched. Release runs when bDemanded == 0 (exe leaf
Release; ours inside the CVidCell::Release wrapper).

Ours (src/CVidCell.cpp) is arm-for-arm the same; its inlined helpers
(GetResBamHeader/GetResSequences/GetResFrame/Release) are stubbed inline_ok
on ours, the exe-side leaves inline_ok on the exe; Demand is the one
symmetric compared callee; fixture aliases both resref arms to one
header/sequences block (resdiff/dbl drive the exe arm consistently).
No asserts in this body (unlike GetFrameCenterPoint). No field map: CVidCell
offsets are identical on both sides.

Second read (2026-12-29): whole listing against the source and our compiled
function = same, branch for branch (sequence pick unsigned jb/jae, frame pick
signed, idiv remainder, the nFrame == nFrames reset, zero-extended vs movsx
stores, release gated on bDemanded == 0).  Sets O-Y are new.  NOT TESTED: the
bodies of ours' four helpers (stubbed here, read by eye against the exe's
inline code) and the two resref arms against DIFFERENT header/sequences
blocks (the fixture aliases them).
"""

import struct

CASE = {
    'name': 'CVidCell::GetCurrentCenterPoint',
    'short': 'VidCell::GetCurCenterPt',
    'exe': 0x7AD520,
    'ours': ('map', '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'demand_orig': 0x7AD490,
        'demand_ours': ('map', '?Demand@CVidCell@@QAEHAAE@Z'),
        'rneq_orig': 0x78AB40,
        'cellgf_orig': 0x77F520,
        'hdrgf_orig': 0x77FDA0,
        'cellrel_orig': 0x77F820,
        'hdrrel_orig': 0x77FE40,
        'gbam_ours': ('map', '?GetResBamHeader@CVidCell@@QAEPAUbamHeader_st@@XZ'),
        'gseq_ours': ('map', '?GetResSequences@CVidCell@@QAEPAUsequenceTableEntry_st@@XZ'),
        'gfrm_ours': ('map', '?GetResFrame@CVidCell@@QAEPAUframeTableEntry_st@@GG@Z'),
        'rel_ours': ('map', '?Release@CVidCell@@QAEXAAE@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    pres = blk_alloc(0x90)
    pcur = blk_alloc(0x70)
    hdr = blk_alloc(0x10)
    seqs = blk_alloc(0x10)
    frame = blk_alloc(0x10)
    out = blk_alloc(8)
    adm = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('out', out, 8, 'ref'), ('bDemanded', adm, 4, 'val')])
    m.set_arg('bDemanded', 0, p('<I', inp['dem']))
    m.uc.mem_write(out, p('<II', 0xAAAAAAAA, 0xAAAAAAAA))

    m.set_this(0xC4, p('<H', inp['curframe'] & 0xFFFF))
    m.set_this(0xC6, p('<H', inp['curseq'] & 0xFFFF))
    m.set_this(0xC8, p('<I', inp['c8']))
    pres_ptr = 0 if inp['pres'] is None else pres
    m.set_this(0xA8, p('<I', pres_ptr))
    m.set_this(0xB8, p('<I', pcur))
    m.set_this(0xBC, p('<8s', b'MYRESREF'))

    if pres_ptr:
        m.uc.mem_write(pres + 0x7E, p('<I', inp['dbl']))
        m.uc.mem_write(pres + 0x54, p('<I', hdr))
        m.uc.mem_write(pres + 0x58, p('<I', hdr))
        m.uc.mem_write(pres + 0x60, p('<I', seqs))
    m.uc.mem_write(pcur + 0x58, p('<I', hdr))
    m.uc.mem_write(pcur + 0x60, p('<I', seqs))
    m.uc.mem_write(hdr + 0xA, p('<B', 3))
    m.uc.mem_write(seqs, p('<4h', 4, 2, 4, 0))
    m.uc.mem_write(frame, p('<H2xhh4x', 0x1111, inp['vx'], inp['vy']))

    m.add_stub({'name': 'CVidCell::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None],
                'default': {'ret': inp['demand']}})
    if side == 'orig':
        m.add_stub({'name': 'CResRef::operator!=', 'kind': 'code',
                    'addr': addrs['rneq_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': inp['resdiff']}})
        for nm, key in (('CResCell::GetFrame', 'cellgf'),
                        ('CResCellHeader::GetFrame', 'hdrgf')):
            m.add_stub({'name': nm, 'kind': 'code',
                        'addr': addrs[key + '_orig'], 'conv': 'thiscall',
                        'nargs': 3, 'pop': 0xC,
                        'arg_masks': [None] * 3, 'inline_ok': True,
                        'default': {'ret': frame if inp['ok'] else 0}})
        for nm, key in (('CResCell::Release', 'cellrel'),
                        ('CResCellHeader::Release', 'hdrrel')):
            m.add_stub({'name': nm, 'kind': 'code',
                        'addr': addrs[key + '_orig'], 'conv': 'thiscall',
                        'nargs': 0, 'pop': 0, 'arg_masks': [0],
                        'inline_ok': True})
    else:
        m.add_stub({'name': 'CVidCell::GetResBamHeader', 'kind': 'code',
                    'addr': addrs['gbam_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': hdr}})
        m.add_stub({'name': 'CVidCell::GetResSequences', 'kind': 'code',
                    'addr': addrs['gseq_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': seqs}})
        m.add_stub({'name': 'CVidCell::GetResFrame', 'kind': 'code',
                    'addr': addrs['gfrm_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                    'inline_ok': True,
                    'default': {'ret': frame if inp['ok'] else 0}})
        m.add_stub({'name': 'CVidCell::Release', 'kind': 'code',
                    'addr': addrs['rel_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'inline_ok': True})
    return m


def _s(**kw):
    base = dict(curseq=1, curframe=1, c8=0, dem=0, demand=1, pres=1,
                resdiff=0, dbl=0, ok=1, vx=10, vy=-20)
    base.update(kw)
    return base


SETS = {
    'A-basic': _s(),
    'B-demanded': _s(dem=1),
    'C-seq-oob': _s(curseq=5),
    'D-frame-last': _s(curframe=9),
    'E-frame-mod': _s(curframe=9, c8=1),
    'F-frame-neg-wrap': _s(curframe=-5, c8=1),
    'G-frame-neg-zero': _s(curframe=-5, c8=0),
    'H-frame-null': _s(ok=0),
    'I-demand-false': _s(demand=0),
    'J-pres-null': _s(pres=None),
    'K-resdiff': _s(resdiff=1, dem=1),
    'L-double-size': _s(dbl=1, dem=1),
    'M-extremes': _s(vx=-32768, vy=32767),
    'N-neg-seq': _s(curseq=-1),
    # second read 2026-12-29: K flipped the resref arm for the sequence
    # selection only -- these flip it inside the frame selection too
    'O-resdiff-frame-mod': _s(resdiff=1, curframe=9, c8=1),
    'P-resdiff-frame-last': _s(resdiff=1, curframe=9, c8=0),
    'Q-resdiff-neg-wrap': _s(resdiff=1, curframe=-5, c8=1),
    'R-resdiff-release': _s(resdiff=1, dem=0),
    # negative multiple of nFrames: nFrames + nFrame % nFrames == nFrames,
    # so the frame goes back to 0
    'S-neg-multiple': _s(curframe=-4, c8=1),
    'T-neg-multiple-resdiff': _s(resdiff=1, curframe=-4, c8=1),
    # sequence 2 has nFrames 0: c8 set -> frame 0 (also for a negative
    # current frame); c8 clear -> nFrames-1 == -1 -> 0
    'U-zero-len-seq': _s(curseq=2, curframe=-5, c8=1),
    'V-zero-len-seq-c8-0': _s(curseq=2, c8=0),
    # sequence == nSequences: unsigned, so out -> sequence 0, last frame
    'W-seq-eq-count': _s(curseq=3, curframe=3),
    'X-seq-high-word': _s(curseq=0x8000, curframe=2),
    # -32768 % 4 == 0: the most negative frame is not negative any more
    'Y-extreme-mod': _s(curframe=-32768, c8=1),
}
