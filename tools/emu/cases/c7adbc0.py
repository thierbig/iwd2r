"""0x7ADBC0 CVidCell::GetFrameCenterPoint -- differential emu case.

exe: thiscall, ret 0x10; (nSequence WORD, nFrame WORD, ptCtr CSize&,
bDemanded BYTE).  Decode: -1 sequence -> current (this+0xC6) 0x7ADBD8;
-1 frame -> current frame (this+0xC4) AND current sequence 0x7ADBE9;
pRes (this+0xA8) NULL -> UtilAssert(0x498) 0x7ADC01; Demand(&bDemanded)
0x7AD490 FALSE -> return 0 0x7ADC2A.  Then the resref branch -- three
operator!= calls (0x78AB40, this=this+0xBC vs global 0x8C5CF8) at
0x7ADC41/0x7ADC94/0x7ADD3E pick this->field_B8 (m_pCurrent) over pRes
when the cell's current resref differs from the global:

  BAM header 0x7ADC4A-0x7ADC67: differs -> [B8+0x58]; else pRes+0x7E
  (double-size dword) != 0 -> pRes+0x58 else pRes+0x54; nSequences is
  a BYTE at hdr+0xA (0x7ADC6A); seq >= nSeqs -> UtilAssert(0x4A5).
  Sequences 0x7ADC9D-0x7ADCAE: [B8+0x60] / pRes+0x60; frames is a WORD
  at seq*4 (0x7ADCB4); frame >= nFrames -> UtilAssert(0x4A6).
  Frame 0x7ADCED-0x7ADD06: differs -> CResCellHeader::GetFrame
  (0x77FDA0) on [B8], else CResCell::GetFrame (0x77F520) on pRes --
  (nSequence WORD, nFrame WORD, dword at this+0xD6), returns the
  FRAMEENTRY*; centre = movsx of the WORDs at +4/+6 into *ptCtr and
  ptCtr+4 (0x7ADD0F-0x7ADD22); NULL -> bSuccess=0, ptCtr untouched.
  Release (0x7ADD2B-0x7ADD62): only when bDemanded == 0, and the
  resref branch picks CResCellHeader::Release (0x77FE40 on [B8]) vs
  CResCell::Release (0x77F820 on pRes).  Return bSuccess (edi).

Ours (src/CVidCell.cpp:361, ours 0x81F1E0) is arm-for-arm the same
with identical member offsets (verified in the compiled binary:
m_nCurrentFrame +0xC4, m_nCurrentSequence +0xC6, pRes +0xA8 -- the
assert compares re-store movsx'd nSequence at [ebp+8] and use a 32-bit
cmp against the movzx'd BYTE, equivalent to the exe's 16-bit signed
cmp for every value that can pass; the negative-sequence hole below).
Our compile folds the resref/double-size selection into the inlined
helpers GetResBamHeader/GetResSequences/GetResFrame (ILT thunks
0x4179B3/0x41BD1F/0x412DE6 -> 0x81F4E0/0x81F5A0/0x81F530), so per side
the case stubs the OTHER side's callees inline_ok:

  exe-only: operator!= (ret driven by the set's 'resdiff'), the two
  GetFrame leaves and the two leaf Releases (thiscall, target = [B8]
  or pRes exactly as decoded).
  ours-only: the three helpers (fixed rets = the same fixture blocks)
  and the CVidCell::Release(BOOLEAN&) wrapper 0x81F820 -- the exe
  checks bDemanded at the CALL SITE and releases via a 0-arg leaf,
  ours checks it INSIDE the wrapper and calls it unconditionally;
  same condition, different call granularity -> both excluded from
  the compared stream (c48b600 GetInfinity precedent), the release
  condition is carried by the identical Demand/assert/return/ptCtr
  surface.

Fixture aliasing: pRes+0x54/+0x58 and [B8]+0x58 all point at ONE
header block and pRes+0x60/[B8]+0x60 at ONE sequences block, so both
resref arms and both double-size arms select the same memory; the
resref/double-size branch is unobservable by construction and driven
consistently by the set ('resdiff' flips the exe arm, 'dbl' flips
pRes+0x7E).  Asserts: UtilAssert stubbed noreturn on BOTH sides
(c595eb0 treatment; the exe FALLS THROUGH after each assert
0x7ADC8A->0x7ADC8D etc. -- real but unreachable code around an
aborting call, not exercised by any set).  Demand is the one
symmetric callee and is compared for real: both sides pass the
ADDRESS of the bDemanded argument slot (exe lea [esp+0x20],
ours lea [ebp+0x14] -- the same address A+0x10 in the machine stack),
so its recorded pointer and per-set return pin the gate.

Not driven: negative nSequence/nFrame other than -1.  The exe's
signed 16-bit compares admit them past both asserts and then index
sequences[seq] with a movsx'd negative (reads garbage BEFORE the
block, assert outcome fixture-dependent) -- exe-only UB on unowned
memory, the ApplyToTargets junk-sentinel class, not copyable into a
deterministic set, so no set pins it.  (An earlier note claimed ours
truncates the sequence to a BYTE for GetResFrame: wrong -- the helper
takes WORD,WORD (@@GG@Z) and ours pushes the whole register; its index
is the same movsx'd value, word ptr [seqs+seq*4], 0x85EC7D/0x85EC80.)

Second read (2026-12-29), whole listing 0x7ADBC0-0x7ADD6E against
src/CVidCell.cpp:362 and ours' compiled 0x85EC10: same, store for store.
New set O: resref differs AND nothing demanded, so the release leaves
through the header leaf on [this+0xB8] (0x7ADD47-0x7ADD59; set L
stopped in front of it with bDemanded 1).  NOT TESTED: the bodies of
ours' four helpers (stubbed here; read by eye at 0x85EF10/0x85EFC0/
0x85EF50/0x85F240 against the exe's inline code 0x7ADC4A-0x7ADD62:
same member offsets, ours' Release keeps its own NULL guard on
m_header.pRes).  Current build addresses: ours 0x85EC10, helper thunks
0x41B4CD/0x4203AB/0x415D52.

Layout: no field map -- the CVidCell offsets above are literal and
identical on both sides (exe disasm + ours disasm of 0x81F1E0);
this_size 0x120 covers the deepest read this+0xD6.  CVidCell's vptr
at +0 is never read here.
"""

CASE = {
    'name': 'CVidCell::GetFrameCenterPoint',
    'short': 'VidCell::GetFrameCtr',
    'exe': 0x7ADBC0,
    'ours': ('map', '?GetFrameCenterPoint@CVidCell@@QAEHFFAAVCSize@@E@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'demand_orig': 0x7AD490,
        'demand_ours': ('map', '?Demand@CVidCell@@QAEHAAE@Z'),
        'uasrt_orig': 0x780C00,
        'uasrt_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        # exe-only (ours folds these into its helper calls)
        'rneq_orig': 0x78AB40,
        'cellgf_orig': 0x77F520,
        'hdrgf_orig': 0x77FDA0,
        'cellrel_orig': 0x77F820,
        'hdrrel_orig': 0x77FE40,
        # ours-only folded helpers + release wrapper
        'gbam_ours': ('map', '?GetResBamHeader@CVidCell@@QAEPAUbamHeader_st@@XZ'),
        'gseq_ours': ('map', '?GetResSequences@CVidCell@@QAEPAUsequenceTableEntry_st@@XZ'),
        'gfrm_ours': ('map', '?GetResFrame@CVidCell@@QAEPAUframeTableEntry_st@@GG@Z'),
        'rel_ours': ('map', '?Release@CVidCell@@QAEXAAE@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    pres = blk_alloc(0x90)
    pcur = blk_alloc(0x70)
    hdr = blk_alloc(0x10)
    seqs = blk_alloc(0x10)
    frame = blk_alloc(0x10)
    ptc = blk_alloc(8)
    aseq = blk_alloc(4)
    afr = blk_alloc(4)
    adm = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                # list order == stack order: nSequence, nFrame, ptCtr,
                # bDemanded (c5cb260 start()-push-order lesson)
                [('nSequence', aseq, 4, 'val'),
                 ('nFrame', afr, 4, 'val'),
                 ('ptCtr', ptc, 8, 'ref'),
                 ('bDemanded', adm, 4, 'val')])
    m.set_arg('nSequence', 0, p('<i', inp['seq']))
    m.set_arg('nFrame', 0, p('<i', inp['frame']))
    m.set_arg('bDemanded', 0, p('<I', inp['dem']))
    # ptCtr prefill: the success writes must be visible, the fail path
    # must leave it untouched
    m.uc.mem_write(ptc, p('<II', 0xAAAAAAAA, 0xAAAAAAAA))

    # CVidCell fixture -- identical literal offsets both sides
    cur_seq, cur_frm = 1, 1
    m.set_this(0xC4, p('<H', cur_frm))
    m.set_this(0xC6, p('<H', cur_seq))
    pres_ptr = 0 if inp['pres'] is None else pres
    m.set_this(0xA8, p('<I', pres_ptr))
    m.set_this(0xB8, p('<I', pcur))
    m.set_this(0xBC, p('<8s', b'MYRESREF'))
    m.set_this(0xD6, p('<I', inp['dbl']))

    # resource blocks -- both selection arms alias to one header and
    # one sequences block (see docstring)
    if pres_ptr:
        m.uc.mem_write(pres + 0x7E, p('<I', inp['dbl']))
        m.uc.mem_write(pres + 0x54, p('<I', hdr))
        m.uc.mem_write(pres + 0x58, p('<I', hdr))
        m.uc.mem_write(pres + 0x60, p('<I', seqs))
    m.uc.mem_write(pcur + 0x58, p('<I', hdr))
    m.uc.mem_write(pcur + 0x60, p('<I', seqs))
    # bamHeader_st::nSequences BYTE at +0xA
    m.uc.mem_write(hdr + 0xA, p('<B', 3))
    # sequenceTableEntry_st::nFrames WORD at +0, stride 4
    m.uc.mem_write(seqs, p('<4H', 4, 2, 4, 0))
    # frameTableEntry_st: nCenterX WORD +4, nCenterY WORD +6 (movsx'd)
    m.uc.mem_write(frame, p('<H2xhh2x', 0x1111, inp['cx'], inp['cy']))

    ok = inp['ok']
    # symmetric callee, compared: both sides pass &bDemanded-slot
    m.add_stub({'name': 'CVidCell::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None],
                'default': {'ret': inp['demand']}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['uasrt_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, None]})
    if side == 'orig':
        # exe-only; excluded from the stream, branch driven by 'resdiff'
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
                        'default': {'ret': frame if ok else 0}})
        for nm, key in (('CResCell::Release', 'cellrel'),
                        ('CResCellHeader::Release', 'hdrrel')):
            m.add_stub({'name': nm, 'kind': 'code',
                        'addr': addrs[key + '_orig'], 'conv': 'thiscall',
                        'nargs': 0, 'pop': 0, 'arg_masks': [0],
                        'inline_ok': True})
    else:
        # ours-only folded helpers + release wrapper (see docstring)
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
                    'default': {'ret': frame if ok else 0}})
        m.add_stub({'name': 'CVidCell::Release', 'kind': 'code',
                    'addr': addrs['rel_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'inline_ok': True})
    return m


def _s(**kw):
    base = dict(seq=1, frame=1, dem=0, demand=1, pres=1, resdiff=0,
                dbl=0, ok=1, cx=10, cy=-20)
    base.update(kw)
    return base


SETS = {
    # both -1: pick current sequence AND current frame
    'A-current-both': _s(seq=-1, frame=-1, dem=1),
    # -1 sequence only: current sequence, explicit frame 1
    'B-current-seq': _s(seq=-1, frame=1, dem=1),
    # -1 frame only: current frame AND current sequence overwrite
    'C-current-frame': _s(seq=2, frame=-1, dem=0),
    # happy path, release demanded (bDemanded 0) vs not (1)
    'D-happy-dem0': _s(),
    'E-happy-dem1': _s(dem=1),
    # GetFrame NULL: return 0, ptCtr untouched, release still gated
    'F-frame-null': _s(ok=0),
    # Demand FALSE: return 0 before any resource access
    'G-demand-false': _s(demand=0),
    # range edges: last sequence, last frame of that sequence
    'H-edge-last': _s(seq=2, frame=3, dem=1),
    # sequence == nSequences -> UtilAssert 0x4A5 (noreturn both sides)
    'I-seq-oob-assert': _s(seq=3, frame=0, dem=1),
    # frame == nFrames[seq] -> UtilAssert 0x4A6
    'J-frame-oob-assert': _s(seq=0, frame=4, dem=1),
    # pRes NULL -> UtilAssert 0x498 before Demand
    'K-pres-null-assert': _s(pres=None),
    # the other resref arm (operator!= TRUE): aliased fixture keeps the
    # observations identical
    'L-resdiff-arm': _s(resdiff=1, dem=1),
    # double-size flag set: pRes+0x58 selection, still aliased
    'M-dbl-flag': _s(dbl=1, dem=1),
    # centre extremes: movsx sign-extension into the CSize dwords
    'N-center-extremes': _s(cx=-32768, cy=32767, dem=1),
    # header resref differs AND nothing was demanded: the release leaves
    # through CResCellHeader::Release on [this+0xB8] (0x7ADD47-0x7ADD59)
    'O-resdiff-release': _s(resdiff=1, dem=0, ok=0),
}
