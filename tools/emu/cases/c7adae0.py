"""0x7ADAE0 CVidCell::GetSequenceLength(WORD nSequence, BOOLEAN bDemanded)
-- differential emu case (evidence docs/evidence/7ADAE0.md; scratch
listings /tmp/t129/, addresses listing-verified).

Exe (this = CVidCell, ret 8): VC6 arg-slot reuse -- Demand(&bDemanded)
gets the ADDRESS OF THE CALLER'S OWN bDemanded ARG SLOT (lea eax,[esp+8]
0x7adae0).  Demand 0x7ad490 FALSE -> pop edi; ret 8 with al = Demand's
return low byte (0).  Then CResRef::operator!= 0x78ab40 (this = this+0xBC,
arg &empty-global 0x8c5cf8) picks the header/sequences blocks:
  differ  -> hdr = [pcur 0xB8 + 0x58], seqs = [pcur + 0x60]
  same    -> dbl = [pRes 0xA8 + 0x7E]; hdr = [pRes+0x58] if dbl else
             [pRes+0x54]; seqs = [pRes+0x60]   (0x7adb0e-2b)
Count gate: movzx dx, byte [hdr+0xA] 0x7adb2e; arg nSequence (WORD,
[esp+0x14] after 4 pushes) cmp si,dx UNSIGNED jae 0x7adb74 -> nFrames
byte = 0.  In range (re-picking seqs the same way): nFrames = byte
[seqs + (nSequence & 0xffff)*4] 0x7adb5b/6f.  Release arm: byte
bDemanded ([esp+0x18], post-Demand slot read 0x7adb76) == 0 ->
operator!= again -> this=pcur call 0x77fe40 (0x7adb94) else this=pRes
call 0x77f820 (0x7adba8); both leaves inline_ok here.  Return al = bl =
the sequence's nFrames byte (0x7adbae).

Ours (0x820430, ebp frame, src/CVidCell.cpp:339-360): identical shape
-- Demand via ILT 0x40a81c with &[ebp+0xc] (same arg slot), FALSE arm
explicit xor al,al (0 vs exe's Demand-al -- Demand stub ret 0 makes
both 0); GetResBamHeader 0x41774c / GetResSequences 0x41ba7c stubbed
inline_ok returning the SAME hdr/seqs cells the exe's block picks land
on (fixture aliases every slot: pres+0x54, pres+0x58, pres+0x60,
pcur+0x58, pcur+0x60); same movzx byte [eax+0xa] count gate 0x820457,
same unsigned jae 0x82045e, same byte [eax + n*4] 0x82046a; Release
0x4047e6 inline_ok void.  No field map: CVidCell offsets identical both
sides (c7add80 precedent).

SETS cover: same-resref undoubled (resdiff=0, dbl=0, hdr=pRes+0x54),
differ-resref (pcur blocks), same-resref doubled (dbl=1 -> pRes+0x58),
out-of-range == count (jae taken), out-of-range 0xffff (unsigned
width), demanded (no release), demand-false (return 0), and nSequence 0
(first entry).
"""

import struct

CASE = {
    'name': 'CVidCell::GetSequenceLength',
    'short': 'VidCell::GetSequenceLength',
    'exe': 0x7ADAE0,
    'ours': ('map', '?GetSequenceLength@CVidCell@@QAEEGE@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    # BYTE return (mangle ...E@Z): u8 masks eax to the low byte.  Upper
    # eax bits are dead and differ BY CONSTRUCTION -- the exe's demanded
    # path jne 0x7adbad skips the release call so eax keeps the seqs
    # block pointer's high bits into the final mov al,bl 0x7adbae, while
    # ours ALWAYS calls its (stubbed) Release which zeroes eax before
    # the same mov al,bl 0x820479.
    'returns': 'u8',
    'extra': {
        'demand_orig': 0x7AD490,
        'demand_ours': ('map', '?Demand@CVidCell@@QAEHAAE@Z'),
        'rneq_orig': 0x78AB40,
        'relhdr_orig': 0x77FE40,
        'relres_orig': 0x77F820,
        'gbam_ours': ('map', '?GetResBamHeader@CVidCell@@QAEPAUbamHeader_st@@XZ'),
        'gseq_ours': ('map', '?GetResSequences@CVidCell@@QAEPAUsequenceTableEntry_st@@XZ'),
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
    adm = blk_alloc(4)
    nseq = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nSequence', nseq, 4, 'val'), ('bDemanded', adm, 4, 'val')])
    m.set_arg('nSequence', 0, p('<I', inp['nseq'] & 0xFFFF))
    m.set_arg('bDemanded', 0, p('<I', inp['dem']))

    m.set_this(0xA8, p('<I', pres))
    m.set_this(0xB8, p('<I', pcur))
    m.set_this(0xBC, p('<8s', b'MYRESREF'))
    m.uc.mem_write(pres + 0x7E, p('<I', inp['dbl']))
    # alias every block-pick slot to the same hdr/seqs cells: the exe's
    # resdiff/dbl arms all land identically, ours' stubs return them
    for slot in ((pres, 0x54), (pres, 0x58), (pres, 0x60),
                 (pcur, 0x58), (pcur, 0x60)):
        m.uc.mem_write(slot[0] + slot[1], p('<I', hdr if slot[1] != 0x60 else seqs))
    m.uc.mem_write(hdr + 0xA, p('<B', 3))
    # sequenceTableEntry_st = {SHORT nFrames; WORD nStartingFrame;} -> stride 4
    m.uc.mem_write(seqs, p('<8h', 4, 0, 2, 0, 6, 0, 0, 0))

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
        for nm, key, ret in (('CResCellHeader::Release', 'relhdr_orig', None),
                             ('CResCell::Release', 'relres_orig', None)):
            st = {'name': nm, 'kind': 'code', 'addr': addrs[key],
                  'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                  'arg_masks': [0], 'inline_ok': True}
            if ret is not None:
                st['default'] = {'ret': ret}
            m.add_stub(st)
    else:
        m.add_stub({'name': 'CVidCell::GetResBamHeader', 'kind': 'code',
                    'addr': addrs['gbam_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': hdr}})
        m.add_stub({'name': 'CVidCell::GetResSequences', 'kind': 'code',
                    'addr': addrs['gseq_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': seqs}})
        m.add_stub({'name': 'CVidCell::Release', 'kind': 'code',
                    'addr': addrs['rel_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'inline_ok': True})
    return m


def _s(**kw):
    base = dict(nseq=1, dem=0, demand=1, resdiff=0, dbl=0)
    base.update(kw)
    return base


SETS = {
    'A-same-undoubled': _s(),
    'B-differ-resref': _s(resdiff=1),
    'C-same-doubled': _s(dbl=1),
    'D-oob-at-count': _s(nseq=3),
    'E-oob-ffff': _s(nseq=0xFFFF),
    'F-demanded': _s(dem=1),
    'G-demand-false': _s(demand=0),
    'H-seq0': _s(nseq=0),
}
