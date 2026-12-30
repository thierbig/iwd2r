"""0x6E7DF0 CGameAnimationTypeMonsterIcewind::SetSequence(SHORT nSequence)

ObjAnimation.cpp SetSequence (exe 0x6e7df0-0x6e8125, fully disassembled;
ours src/CGameAnimationTypeMonsterIcewind.cpp:2356 identical shape): a
17-entry jump table at 0x6E8138 over movsx'd (nSequence - 1) dispatches
per animation; every arm stores m_currentVidCellBase / m_currentVidCellExtend
as the ADDRESSES of that animation's member pair and zeroes
m_currentBamSequence (word); the a1/a2/a3 arms additionally remap
nSequence to 0, seq 14/15 remap to 7, and seq 8 remaps to 8 behind its
(m_animationID & 2) gate (cases 2/3 gate on bit 0 with NO store on the
clear path, 12/13 fall back to a1).  Cases 6/7 (and the 14/15 remap into
sc) set bRandomFrame = (m_currentBamSequence != 0 || m_currentVidCellBase
!= &m_sdVidCellBase / &m_scVidCellBase); the tail reads
m_currentBamDirection (exe word 0x1C0C) and calls the OVERRIDDEN virtual
ChangeDirection through the vtable (`call [edx+0xC]` at 0x6e80e9 --
slot 0xC of the exe vtable 0x85B98C = 0x6E5380, verified from the
.rdata dump `20506e00 90526e00 00536e00 80536e00`; NOT Character's
0x6C6320, and NOT 0x55D0A0 -- the earlier stub target -- which is NOP
filler, so the wrong address let the exe-side call run real unstubbed
code: an uncounted call plus a real m_currentBamDirection store), then
FrameSet(0) when bRandomFrame is FALSE or FrameSet(rand() % length) when
it is TRUE (sets 25-30, second read of 2026-12-30), and returns the
remapped nSequence (`mov ax,bp; ret 4` at 0x6e812d).  nSequence 0 /
16 / >17 / negative reach the default arm `push edi; push 0x8a636c;
push 0x8b6234; push 0x6aa3; call UtilAssert 0x780c00` (seq 16 through
the table's 16th entry, the rest through the `dec/cmp 0x10/ja` bound
check).  Table seq->arm: 1 gu, 2 ca (gate &1), 3 sp (gate &1, NO
remap), 4 gh, 5 de, 6 sd, 7 sc, 8 a4 (gate &2, remap 8), 9 tw, 10 wk,
11 a1 (remap 0), 12 a3/a1 (remap 0), 13 a2/a1 (remap 0), 14/15 sc
(remap 7), 16 assert, 17 sl -- identical to ours' switch.

Fixture (the c6eda20 layout-drift family): ours' live CGameAnimationTypeMonsterIcewind
sits EXACTLY 2 bytes ABOVE the exe's from m_currentVidCell on (ours'
CGameAnimation prefix is 12 bytes, the exe packs it to 10; gate byte
m_animationID +4 on BOTH sides, inside the prefix; every vidcell pair
base/extend and the m_currentBamSequence/Direction words shift by +2;
pinned per member in build).  The switch stores INTERNAL member pointers
(&m_a1VidCellBase = this+0x40E exe / this+0x410 ours), whose raw VALUES
no engine lane reconciles -- so build allocates 2 pad bytes BEFORE the
exe's this, putting the exe object at ours_this+2: every internal
pointer value coincides (this_exe + 0x40E == this_ours + 0x410 ==
0x12000410 with both cursors at BLK_LO), while run.py's field_map
(field_mapped) reconciles the write destinations (exe 0x402 -> ours
0x404 etc.).  The pad comes out of ONE oversized blk_alloc: blk_alloc
16-aligns every allocation, so a bare blk_alloc(2) would be skipped.
Initial snapshots are taken before planting (set_this writes straight
into Unicorn memory, not the write log), so the planted vptr / gate
bytes never pollute the state compare -- no vptr_norm needed.

Stubs: the tail's virtual ChangeDirection dispatches through the REAL
per-image vtable (exe literal 0x85B98C / ours map ??_7CGameAnimationTypeMonsterIcewind@@6B@)
whose slot 0xC holds the real per-image entry, stubbed on both sides
(receiver normalizes to 'this' on both sides; the direction word is
planted equal); CVidCell::FrameSet (exe 0x7ADFF0 / ours map
?FrameSet@CVidCell@@QAEHF@Z) records the receiver the arm stored;
UtilAssert (exe 0x780C00 / ours map ?UtilAssert@CUtil@@SAXHPBD00@Z) is
noreturn on BOTH sides with all four args masked (the __FILE__/__LINE__
literals differ per image) so the default arm stops at the same callee
-- the exe's UtilAssert returns and falls through into the tail, ours
treats UTIL_ASSERT as noreturn: same kept divergence as c6eda20.
SequenceSet is NOT stubbed here: SetSequence never calls it directly,
only the stubbed ChangeDirection does.

Second read (2026-12-30), listing 0x6E7DF0-0x6E8132 against
src/CGameAnimationTypeMonsterIcewind.cpp:2377: same.  The jump table
0x6E8138 was dumped entry by entry: 1 gu 0x6E7F7B, 2 ca 0x6E7F9F (gate
&1, no remap), 3 sp 0x6E7FCD (gate &1, no remap), 4 gh 0x6E7F33, 5 de
0x6E7F0F, 6 sd 0x6E7FFB, 7 sc 0x6E8042 (remap 7), 8 a4 0x6E7EDC (gate
&2, remap 8, no store on the clear path), 9 tw 0x6E8081, 10 wk
0x6E80A2, 11 a1 0x6E7E12 (remap 0), 12 a3/a1 0x6E7E8A (gate &4, remap
0), 13 a2/a1 0x6E7E38 (gate &8, remap 0), 14/15 sc 0x6E803D, 16 assert,
17 sl 0x6E7F57 -- every pair address is the header's member offset.

What the first case did not test: the bRandomFrame tail (0x6E80EC-0x6E8126)
never ran, and seq 11 (table entry 10) had no set at all -- 0x6E7E12 was
in the missed list while the note said "every unconditional arm".  Now
driven: m_currentVidCell points at a real block (word +0xC6 =
m_nCurrentSequence, planted 3 in s25), GetSequenceLength (exe 0x7ADAE0 /
ours ?GetSequenceLength@CVidCell@@QAEEGE@Z) and rand (exe 0x7E8160 / ours
?iwd2r_rand@@YAHXZ) are stubs with scripted returns: s25 both clauses
TRUE (bamseq != 0, foreign base) 7 % 5 -> FrameSet(2); s26 first clause
only, length 0 -> FrameSet(0) and rand is NOT called; s27 second clause
only (base foreign, bamseq 0), 32767 % 255 -> FrameSet(127); s28 first
clause only on sc; s29 the 14->7 remap with the TRUE tail, -7 % 6 = -1
(signed idiv); s30 the 15->7 remap, return 0x105 cut to the BYTE 5 by
`and eax,0xff` (0x6E8106); s31 seq 11.  41 of 42 blocks; 0x6E80D8 is the
instruction after UtilAssert, which does not return.

Not compared: the FrameSet argument above 16 bits (the exe pushes the
32-bit remainder, ours the SHORT nFrame: seen only with the negative rand
of s29, which the CRT's rand() (0..32767) never returns; the stub masks
the argument at the declared SHORT width).  Not tested: the bodies of
GetSequenceLength, rand and FrameSet (each has its own case).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterIcewind::SetSequence',
    'short': 'Icewind::SetSequence',
    'exe': 0x6E7DF0,
    'ours': 'CGameAnimationTypeMonsterIcewind::SetSequence',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterIcewind',
    'this_size': 0x1CDC,   # exe extent through m_bExtendDir @0x1CD6
    'members': (
        'm_currentVidCell', 'm_currentVidCellBase', 'm_currentVidCellExtend',
        'm_animationID', 'm_currentBamSequence', 'm_currentBamDirection',
        'm_guVidCellBase', 'm_guVidCellExtend',
        'm_caVidCellBase', 'm_caVidCellExtend',
        'm_spVidCellBase', 'm_spVidCellExtend',
        'm_ghVidCellBase', 'm_ghVidCellExtend',
        'm_deVidCellBase', 'm_deVidCellExtend',
        'm_sdVidCellBase', 'm_sdVidCellExtend',
        'm_scVidCellBase', 'm_scVidCellExtend',
        'm_a1VidCellBase', 'm_a1VidCellExtend',
        'm_a2VidCellBase', 'm_a2VidCellExtend',
        'm_a3VidCellBase', 'm_a3VidCellExtend',
        'm_a4VidCellBase', 'm_a4VidCellExtend',
        'm_slVidCellBase', 'm_slVidCellExtend',
        'm_twVidCellBase', 'm_twVidCellExtend',
        'm_wkVidCellBase', 'm_wkVidCellExtend',
    ),
    'field_mapped': True,
    'extra': {
        'chgdir_orig': 0x6E5380,
        'chgdir_ours': ('map',
                        '?ChangeDirection@CGameAnimationTypeMonsterIcewind'
                        '@@UAEXF@Z'),
        'vtable_orig': 0x85B98C,
        'vtable_ours': ('map', '??_7CGameAnimationTypeMonsterIcewind@@6B@'),
        'frameset_orig': 0x7ADFF0,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'getseq_orig': 0x7ADAE0,
        'getseq_ours': ('map', '?GetSequenceLength@CVidCell@@QAEEGE@Z'),
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
    },
    'returns': 'u16',
}

THIS_SIZE = 0x1CDC

# members whose ours offset must sit exactly 6 below the exe's
_PINNED = (
    'm_currentVidCell', 'm_currentVidCellBase', 'm_currentVidCellExtend',
    'm_currentBamSequence', 'm_currentBamDirection',
    'm_guVidCellBase', 'm_caVidCellBase', 'm_spVidCellBase',
    'm_ghVidCellBase', 'm_deVidCellBase', 'm_sdVidCellBase',
    'm_scVidCellBase', 'm_a1VidCellBase', 'm_a2VidCellBase',
    'm_a3VidCellBase', 'm_a4VidCellBase', 'm_slVidCellBase',
    'm_twVidCellBase', 'm_wkVidCellBase',
)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    curcell = blk_alloc(0x100)   # before `this`: one plant address on both sides

    off = ctx['off'][side]
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    if side == 'ours':
        eo = ctx['off']['orig']
        # layout pins: ours = exe + 2 from m_currentVidCell on (ours'
        # CGameAnimation prefix is 12 bytes, the exe packs it to 10 --
        # the row-7 finding); the gate byte m_animationID sits at +4 on
        # BOTH sides, inside the prefix before the divergence.
        for n in _PINNED:
            assert off[n] == eo[n] + 2, \
                f'{n}: ours {off[n]:#x} exe {eo[n]:#x}'
        assert off['m_animationID'] == eo['m_animationID'] == 4
        this = blk_alloc(size)
    else:
        # 2 pad bytes BEFORE the exe this: this_exe = this_ours + 2, so
        # every internal pair-pointer VALUE the arms store coincides
        # (this_exe + 0x40E == this_ours + 0x410 == 0x12000410 with both
        # cursors at BLK_LO), while run.py's field_map reconciles the
        # write destinations (exe 0x402 -> ours 0x404 etc.).  The pad
        # must come out of ONE oversized allocation -- blk_alloc
        # 16-aligns every allocation, so a bare blk_alloc(2) before the
        # object alloc would be skipped by the next alloc's 16-alignment.
        this = blk_alloc(size + 16) + 2
    b_seq = blk_alloc(4)                     # nSequence (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nSequence', b_seq, 4, 'val')])
    m.uc.mem_write(b_seq, pack('<i', inp['seq']))

    # real per-image vtable so the tail's `call [vtbl+0xC]` dispatches to
    # the stubbed real ChangeDirection entries on both sides
    m.set_this(0, pack('<I', addrs['vtable_' + side]))
    m.set_this(off['m_animationID'], pack('<I', inp.get('anim', 0)))
    m.set_this(off['m_currentBamSequence'], pack('<H', inp.get('bamseq', 0)))
    m.set_this(off['m_currentBamDirection'], pack('<H', inp.get('dir', 0)))
    # m_currentVidCell points at a real block: the bRandomFrame tail reads
    # word [cell+0xC6] (m_nCurrentSequence, exe offset = ours, CVidCell.h)
    m.set_this(off['m_currentVidCell'], pack('<I', curcell))
    m.uc.mem_write(curcell + 0xC6, pack('<H', inp.get('cellseq', 0)))
    which = inp.get('base')                  # sd / sc: random-cond base plant
    if which:
        m.set_this(off['m_currentVidCellBase'],
                   pack('<I', this + off['m_%sVidCellBase' % which]))
    else:
        m.set_this(off['m_currentVidCellBase'], pack('<I', 0x12000404))

    m.add_stub({'name': 'Icewind::ChangeDirection', 'kind': 'code',
                'addr': addrs['chgdir_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # FrameSet(SHORT): compared at the declared width.  The exe pushes the
    # 32-bit idiv remainder, ours the SHORT nFrame; they differ only for a
    # rand() below 0, which the CRT never returns (0..32767).
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['frameset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                'default': {'ret': 1}})
    m.add_stub({'name': 'UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    # bRandomFrame tail (0x6E80F0..0x6E811D): GetSequenceLength(nSequence
    # WORD, bDemanded BYTE), return cut to a BYTE by the caller; rand() is
    # cdecl.  Only the TRUE sets ever reach them.
    m.add_stub({'name': 'CVidCell::GetSequenceLength', 'kind': 'code',
                'addr': addrs['getseq_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, 0xFFFF, 0xFF],
                'default': {'ret': inp.get('seqlen', 0) & 0xFFFFFFFF}})
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp.get('rnd', 0) & 0xFFFFFFFF}})
    return m


SETS = {
    's01-gu':            dict(seq=1),
    's02-ca-set':        dict(seq=2, anim=1),
    's03-ca-clear':      dict(seq=2, anim=0),
    's04-sp-set':        dict(seq=3, anim=1),
    's05-sp-clear':      dict(seq=3, anim=0),
    's06-gh':            dict(seq=4),
    's07-de':            dict(seq=5),
    's08-sd-same-dir5':  dict(seq=6, base='sd', dir=5),
    's09-sc-same':       dict(seq=7, base='sc'),
    's10-a4-set':        dict(seq=8, anim=2),
    's11-a4-clear':      dict(seq=8, anim=0),
    's12-tw':            dict(seq=9),
    's13-wk':            dict(seq=10),
    's14-sc14':          dict(seq=14, base='sc'),
    's15-sc15':          dict(seq=15, base='sc'),
    's16-a3-set':        dict(seq=12, anim=4),
    's17-a3-clear':      dict(seq=12, anim=0),
    's18-a2-set':        dict(seq=13, anim=8),
    's19-a2-clear':      dict(seq=13, anim=0),
    's20-sl':            dict(seq=17),
    's21-default-zero':  dict(seq=0),
    's22-default-16':    dict(seq=16),
    's23-default-big':   dict(seq=0x12),
    's24-default-neg':   dict(seq=-2),
    # bRandomFrame TRUE tail (0x6E80F0): 7 % 5 = 2
    's25-sd-dirty-bam':  dict(seq=6, bamseq=1, seqlen=5, rnd=7, cellseq=3),
    's26-sd-dirty-len0': dict(seq=6, bamseq=1, base='sd', seqlen=0, rnd=7),
    's27-sc-dirty-base': dict(seq=7, seqlen=255, rnd=32767),
    's28-sc-dirty-bam':  dict(seq=7, bamseq=1, base='sc', seqlen=4, rnd=1000),
    's29-sc14-dirty':    dict(seq=14, bamseq=1, base='sc', seqlen=6, rnd=-7),
    's30-sc15-dirty':    dict(seq=15, seqlen=0x105, rnd=32767),
    # seq 11 (table entry 10 -> 0x6E7E12): a1, nSequence returned as 0
    's31-a1-remap0':     dict(seq=11),
}
