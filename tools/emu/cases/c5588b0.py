"""Differential emu case for exe 0x5588B0 CWorldMap::ClearData.

Body (exe listing 0x5588b0..0x558951): three teardown blocks over this --
(1) if [this+0x14] (m_ppAreas) != NULL: for edi in 0..[this+8)-1 reload
[this+0x14], if non-NULL delete [arr+edi*4] (operator delete 0x7fc984,
caller pops) and store 0 back, then delete the array itself and zero
[this+0x14]; (2) the same shape over [this+0x18] (m_ppLinks), bounded by
the same count [this+8]; (3) if [this+0x10] (m_pData) != NULL delete it
and zero the field; finally zero [this+8] (m_cHeader.m_nMapCount) and
[this+0xc] (m_cHeader.m_nMapOffset) and ret.  Ours
(src/CWorldMap.cpp // 0x5588B0) is the same three blocks verbatim,
including the redundant in-loop null check and the per-iteration reload
of the array pointer and the count.

Fixture: the `delete p` sites compile to scalar operator delete on both
sides with DIFFERENT flavors -- exe plain 1-arg 0x7fc984, ours sized
2-arg ??3@YAXPAXI@Z (proved by the first run, where ours' sized stub
fired inline-ok one-sided while the plain stub never did; c42e1b0 saw
the same pairing).  The paired stub is RECORDED on both sides (cdecl
pop 0, pointer arg unmasked) so the free ORDER is the verdict, and
ours' plain 1-arg flavor is stubbed inline_ok one-sided in case the
compiler picks it anywhere.  The plant covers every field the body
touches: count
2, header field 0xc set (to watch it cleared), blob, two 2-element
pointer arrays with per-element blks -- all at identical per-side blk
addresses, exe side at frozen offsets +8/+0xc/+0x10/+0x14/+0x18, ours
side via layout (nested_offset through m_cHeader for the header fields).
Final-state compare then pins every zero-store (element slots, both
array fields, m_pData, count and header field) and the recorded delete
lanes pin the seven-delete sequence areas[0], areas[1], areas-array,
links[0], links[1], links-array, blob.

Sets: full (count 2, everything planted -- 7 deletes), empty (all NULL,
count 0 -- zero deletes, pure guard/zeroing), areasonly (m_ppLinks and
m_pData NULL -- the +0x18 and +0x10 guards), cnt0 (arrays and blob
planted, count 0 -- loops skipped, arrays and blob still deleted).

Expected verdicts: all four sets EQUAL -- identical free sequences in
the recorded lanes and identical zeroed final state.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: layout-resolved live.
EXE_CNT = 0x8       # m_cHeader.m_nMapCount
EXE_HF_C = 0xC      # m_cHeader.m_nMapOffset
EXE_PDATA = 0x10    # m_pData
EXE_PAR = 0x14      # m_ppAreas
EXE_PLINK = 0x18    # m_ppLinks
EXE_OPDEL = 0x7FC984

CASE = {
    'name': 'CWorldMap::ClearData',
    'short': 'CWorldMap-ClearData',
    'exe': 0x5588B0,
    'ours': ('map', '?ClearData@CWorldMap@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'opdel': EXE_OPDEL,
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
        'opdel2_ours': ('map', '??3@YAXPAX@Z'),
    },
}


def w32(uc, a, *dw):
    uc.mem_write(a, struct.pack('<%dI' % len(dw), *dw))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    blob = blk_alloc(0xB8)
    ar0, ar1 = blk_alloc(0x100), blk_alloc(0x100)
    lk0, lk1 = blk_alloc(0x80), blk_alloc(0x80)
    arrs, larr = blk_alloc(8), blk_alloc(8)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, [])

    if side == 'orig':
        cnt, hfc, pdata, par, plink = (EXE_CNT, EXE_HF_C, EXE_PDATA,
                                       EXE_PAR, EXE_PLINK)
    else:
        import layout
        cnt = layout.nested_offset(pdb, 'CWorldMap',
                                   ('m_cHeader', 'm_nMapCount'))
        hfc = layout.nested_offset(pdb, 'CWorldMap',
                                   ('m_cHeader', 'm_nMapOffset'))
        oo = layout.our_offsets(pdb, 'CWorldMap')
        pdata, par, plink = (oo['m_pData'][0], oo['m_ppAreas'][0],
                             oo['m_ppLinks'][0])

    # -- plants: every field the body touches ------------------------------
    if inp['plant']:
        w32(m.uc, arrs, ar0, ar1)
        w32(m.uc, larr, lk0, lk1)
    if inp['plant'] in ('full', 'cnt0'):
        w32(m.uc, this + pdata, blob)
    if inp['plant'] in ('full', 'cnt0', 'areasonly'):
        w32(m.uc, this + par, arrs)
    if inp['plant'] in ('full', 'cnt0', 'areasonly'):
        w32(m.uc, this + plink, larr)
    w32(m.uc, this + cnt, inp['cnt'])
    w32(m.uc, this + hfc, 0x77)   # header field must end cleared too

    # -- stubs --------------------------------------------------------------
    # scalar operator delete RECORDED both sides (c42e1b0 paired shapes:
    # exe plain 1-arg 0x7fc984, ours sized 2-arg ??3@YAXPAXI@Z -- first
    # run proved ours' compiled ClearData picks the sized flavor).  The
    # paired lane records the POINTER only: ours' size slot (pushed as a
    # constant second arg) is deliberately unread -- a stub nargs short
    # of the pushed count is a pure record choice, pop 0 still matches
    # ours' cdecl cleanup -- so the 1-element lane compares EQUAL while
    # the free ORDER and every pointer stay the verdict.
    m.add_stub({'name': 'operator_delete', 'kind': 'code', 'addr': a('opdel'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'rets': [0], 'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'operator_delete_plain', 'kind': 'code',
                    'addr': a('opdel2'), 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'arg_masks': [None], 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


SETS = {
    # full: count 2, both arrays + blob planted -> 7 deletes
    'full': dict(cnt=2, plant='full'),
    # empty: everything NULL, count 0 -> zero deletes, pure zeroing
    'empty': dict(cnt=0, plant='empty'),
    # areasonly: m_ppAreas planted, m_ppLinks/m_pData NULL -> guards
    'areasonly': dict(cnt=2, plant='areasonly'),
    # cnt0: arrays + blob planted, count 0 -> loops skipped, arrays+blob
    # still deleted (the delete does not depend on the count)
    'cnt0': dict(cnt=0, plant='cnt0'),
}
