"""0x6C6320 CGameAnimationTypeCharacter::ChangeDirection(this, SHORT nDirection)

ObjAnimation.cpp:18436 (evidence written per row). Shape (exe 0x6c6320-0x6c64dc,
fully disassembled; ours src/CGameAnimationTypeCharacter.cpp:768 identical):
UTIL_ASSERT(m_currentVidCell && m_currentVidCellBase) gate (exe UtilAssert
0x780c00 with 0x4804 at 0x6c6338 -- assert arm UNDRIVEN, both cells planted
non-NULL in every set, same choice as c6c5fb0); nFrame = word [cur+0xC4] read
BEFORE the swap (exe `mov di,[eax+0xC4]` at 0x6c6357; ours' compiled CVidCell
has m_nCurrentFrame at the same 0xC4 -- c6c2d70 precedent writes 0xC4/0xC6 at
the runner's vidcell sentinel and passes gates); m_currentBamDirection stored
as a WORD; then for the body and each non-NULL gear layer: current cell
replaced by its _Base cell, SequenceSet(9*seq -/+ dir +16 vs +0 by the SIGNED
`cmp ax,dx` / jle against the m_extendDirectionTest BYTE at exe +0x143D), and
FrameSet(nFrame).

Stub contract: CVidCell::SequenceSet (exe 0x7AE290 / ours map
?SequenceSet@CVidCell@@QAEHF@Z) and CVidCell::FrameSet (exe 0x7ADFF0 / ours
map ?FrameSet@CVidCell@@QAEHF@Z) are non-virtual thiscalls (CVidCell.h:38,42
-- no vtable dispatch), stubbed identically on both sides with default ret 1;
their recorded receivers make the per-layer reach visible in the call lists.

Arithmetic reconciliation (verified against ours' compiled code at 0x4e4560
via pefile RVA mapping): BOTH sides fold 9*seq through 16-bit ops (exe
`imul dx,dx,9` 0x6c638b/0x6c63f1; ours `shl cx,3; add ax,cx` 0x4e4598) --
fold invisible for seq <= 7281, where real BAM sequence numbers live (all
sets keep seq <= 3600). BOTH body arms add the FULL pushed arg dword (exe
`mov eax,[esp+0xC]` 0x6c6366; ours `mov ebx,[ebp+8]` 0x4e4592), and BOTH
gear arms ignore the stack arg and re-read the stored m_currentBamDirection
word ZERO-extended (exe `xor eax,eax; mov ax,[esi+0x1426]` 0x6c63cf/0x6c63d1;
ours `movzx edx,word [esi+0x1426]` 0x4e45ef; shield/helmet arms behave
identically per the runtime call lists). The ONE divergence: the exe pushes
the raw 32-bit sum (`push edx` 0x6c63a5 -- carry/negative bits survive in
the upper half) while ours' MSVC2022 codegen truncates each result to 16
bits and pushes it zero-extended (`movzx eax,cx` 0x4e45c0 / `movzx eax,ax`
0x4e45c8, gear 0x4e4620/0x4e4628) -- the correct int->SHORT conversion at
the SequenceSet(SHORT) call. The callee reads only the low word, so the two
are callee-visible identical for every input; the stub's full-dword compare
passes iff the exe's sum lands in [0, 0xFFFF]. Hence: dir < 0 works through
the body arm (fold - 1) but never through the gear arms (fold + 65535 always
overflows for fold >= 1) -- s12 drives negative dir with all gear layers
NULL; the extend arm needs dir <= 9*seq + 16 so its result stays >= 0 (exe
sign-extends a negative sum to 0xFFFFFFC7, ours zero-extends to 0x0000FFC7).
nFrame is pushed upper-16-clean: the exe pushes edi whose upper half is the
harness's zero entry value, ours pushes the sign-extended word (equal for
frame >= 0). The `dir > test` boundary is driven from BOTH sides (dir ==
test -> jle no-extend, s03/s10; dir == test+1 -> extend, s13).

Sets: no-layer base (noextend/extend/==), single-layer per gear, all-layers
both paths, mixed presence, all-zero, large seq 3600 with frame 32767,
negative dir through the body arm with gear layers NULL, dir==test with
layers.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeCharacter::ChangeDirection',
    'short': 'Char::ChangeDirection',
    'exe': 0x6C6320,
    'ours': 'CGameAnimationTypeCharacter::ChangeDirection',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacter',
    'this_size': 0x1440,   # exe extent through m_extendDirectionTest @0x143D
    'members': ('m_currentVidCell', 'm_currentVidCellBase',
                'm_currentVidCellWeapon', 'm_currentVidCellWeaponBase',
                'm_currentVidCellShield', 'm_currentVidCellShieldBase',
                'm_currentVidCellHelmet', 'm_currentVidCellHelmetBase',
                'm_currentBamSequence', 'm_currentBamDirection',
                'm_extendDirectionTest'),
    'field_mapped': True,
    'extra': {'seqset_orig': 0x7AE290,
              'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
              'frameset_orig': 0x7ADFF0,
              'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z')},
    'returns': 'void',
}

THIS_SIZE = 0x1440


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    off = ctx['off'][side]
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    cur = blk_alloc(0x100)    # original m_currentVidCell: +0xC4 read pre-swap
    base = blk_alloc(0x100)
    wcur = blk_alloc(0x100)
    wbase = blk_alloc(0x100)
    scur = blk_alloc(0x100)
    sbase = blk_alloc(0x100)
    hcur = blk_alloc(0x100)
    hbase = blk_alloc(0x100)
    b_dir = blk_alloc(4)      # nDirection (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nDirection', b_dir, 4, 'val')])

    # nFrame source: the exe reads word [cur+0xC4] at 0x6c6357 before the
    # swap. blk memory starts zeroed -- seed the frame word explicitly.
    m.uc.mem_write(cur + 0xC4, pack('<H', inp['frame'] & 0xFFFF))
    m.uc.mem_write(b_dir, pack('<i', inp['dir']))
    m.set_this(off['m_currentVidCell'], pack('<I', cur))
    m.set_this(off['m_currentVidCellBase'], pack('<I', base))
    m.set_this(off['m_currentVidCellWeapon'],
               pack('<I', 0 if inp['wnull'] else wcur))
    m.set_this(off['m_currentVidCellWeaponBase'], pack('<I', wbase))
    m.set_this(off['m_currentVidCellShield'],
               pack('<I', 0 if inp['snull'] else scur))
    m.set_this(off['m_currentVidCellShieldBase'], pack('<I', sbase))
    m.set_this(off['m_currentVidCellHelmet'],
               pack('<I', 0 if inp['hnull'] else hcur))
    m.set_this(off['m_currentVidCellHelmetBase'], pack('<I', hbase))
    m.set_this(off['m_currentBamSequence'], pack('<H', inp['seq'] & 0xFFFF))
    m.set_this(off['m_currentBamDirection'], pack('<H', inp['dir'] & 0xFFFF))
    m.set_this(off['m_extendDirectionTest'], pack('<B', inp['test'] & 0xFF))

    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['frameset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    return m


SETS = {
    's01-base-noextend': dict(seq=3, dir=2, test=15, frame=5,
                              wnull=True, snull=True, hnull=True),
    's02-base-extend': dict(seq=3, dir=16, test=15, frame=5,
                            wnull=True, snull=True, hnull=True),
    's03-dir-eq-test': dict(seq=3, dir=15, test=15, frame=5,
                            wnull=True, snull=True, hnull=True),
    's04-weapon-only': dict(seq=3, dir=2, test=15, frame=5,
                            wnull=False, snull=True, hnull=True),
    's05-shield-only': dict(seq=3, dir=2, test=15, frame=5,
                            wnull=True, snull=False, hnull=True),
    's06-helmet-only': dict(seq=3, dir=2, test=15, frame=5,
                            wnull=True, snull=True, hnull=False),
    's07-all-extend': dict(seq=3, dir=16, test=15, frame=5,
                           wnull=False, snull=False, hnull=False),
    's08-all-noextend': dict(seq=3, dir=2, test=15, frame=5,
                             wnull=False, snull=False, hnull=False),
    's09-mixed-extend': dict(seq=3, dir=16, test=15, frame=5,
                             wnull=False, snull=True, hnull=False),
    's10-zero': dict(seq=0, dir=0, test=0, frame=0,
                     wnull=False, snull=False, hnull=False),
    's11-large-seq': dict(seq=3600, dir=16, test=15, frame=32767,
                          wnull=False, snull=False, hnull=False),
    's12-neg-dir-nolayers': dict(seq=3, dir=-1, test=15, frame=5,
                                 wnull=True, snull=True, hnull=True),
    's13-dir-test0-extend': dict(seq=0, dir=1, test=0, frame=5,
                                 wnull=False, snull=False, hnull=False),
}
