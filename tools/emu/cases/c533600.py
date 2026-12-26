"""emu case 0x533600 CProjectileSPBRNHND::SpawnSprayCells (ours
map-resolved as ?SpawnSprayCells@CProjectileSPBRNHND@@QAEXABVCPoint@@FFH@Z;
the spawner lives on the SPBRNHND projectile -- see the re-home commit and
src/CProjectileBAM.h's class note -- while the cells it news stay
CProjectileSprayCell).

SpawnSprayCells(const CPoint& pt, char nCount, char nDir, int bSecondRow)
is the spray-projectile recursion: it computes the four spread offsets
from the 8x32-byte direction table (dir*2 selects the row, offsets
signed-divided by 1000 -- exe imul 0x10624dd3/sar 6 + sign add, ours the
same magic, identical quotients over the byte-identical tables),
operator-news a CProjectileSprayCell (0x2a2 both sides post-task-107),
ctors it
from (m_animation->field_ac, m_animation->field_b0), clears the cell
fields, plants the exe vptr 0x84e724 (exe only -- ours' cell keeps the
pool zero and dispatches through a mapped page 0, waiver 4), copies the
lifetime word (word [this+0x2a0] both sides: SPBRNHND's
m_animationLifetime, PDB-resolved on ours) into the cell's field_2A0,
and nDir into the cell, SetSequenceDirection(cell, 0),
SetPalette(cell, &this->m_palette), AddVisualToArea(cell, m_pArea,
&pt1, m_posZ), then
-- only when bSecondRow == 0 -- repeats the whole block for &pt2.  The
recursion gate reads the ORIGINAL nCount signed (exe movsx + dec +
test/jle; ours cmp ax,1/jle): SpawnSprayCells(&pt3, nCount-1, nDir, 1)
always, and -- again only when bSecondRow == 0 --
SpawnSprayCells(&pt4, nCount-1, nDir, 0).  Cell totals per set follow
R(c,1) = 1 + (c>1)*R(c-1,1), R(c,0) = 2 + (c>1)*(R(c-1,1)+R(c-1,0));
the deepest driven set is c=4,b=0 -> 14 cells, inside the 16-entry
operator-new pool.

Expected verdict: EQUAL(layout) on every set.  'returns' is 'void';
the observed channel is the stub call stream -- per cell in order:
operator new / ctor / SetSequenceDirection / SetPalette /
AddVisualToArea, with the recursion visible as repetition -- plus the
this-object snapshot (which receives no writes here; the m_bHasHeight
copy targets the CELL on both sides).

Waivers (all listing-verified under /tmp/task97-nsb9f):

 1. Stack-pool technique: operator new returns fixed STACK-region
    cells (0x10001000 + 0x300*k, scripted 'rets', unicorn zero-fills
    the pool), so the (former, pre-task-107) exe/ours member-offset
    divergence inside the cell (vptr plant, field_2A0 word vs bytes,
    direction word +0x1dc vs +0x200, m_bHasHeight +0x16a vs +0x188)
    stayed invisible by construction -- cell writes land in the dropped
    stack region and
    every cell pointer normalizes to the generic 'STACK*'.  The
    per-set this-object state is planted per side at the per-side
    offsets, reconciled by field_mapped=True (class field map,
    exe_only/ours_only empty).  Consequence stated plainly: cell
    CONTENTS and the pt1..pt4 stack-local spread arithmetic are NOT
    in the observed channel; their equality rests on the listing
    comparison of both disassemblies (same add order pt.x/y, same
    /1000 quotients, tables byte-identical: exe 0x84d6b8 vs ours
    0xc625e0, 256 bytes equal) plus the call streams.

 2. SetPalette's palette argument is masked to 0: it is the
    this-relative &this->m_palette (+0x19a on BOTH sides post-task-107,
    ours live-read).  The SetPalette RECEIVER is the cell's own
    m_animation dword read (= 0 on both sides, zeroed pool) and stays
    unmasked; likewise SetSequenceDirection's cell receiver and its
    literal-0 argument are unmasked.

 3. Operator-new size masked 0xFFFFFF00: both sides 0x2a2 post-task-107
    (the kept class-size packing family, CItem 0xEE / CAITrigger 0x56
    / CMessageSetTrigger 0x62 relations); folds to 0x200.  Layouts
    are NOT changed.

 4. Ours-only page-0 fake vtable: the exe plants vptr 0x84e724 into
    each cell itself and its slot 0x88 reads 0x533ae0 (verified
    in-image), so the exe needs nothing; ours' ctor is stubbed, the
    pool cell keeps vptr 0, and page 0 is mapped with dword [0x88] =
    ours' AddVisualToArea body so `call [eax+0x88]` lands on the stub.

 5. UB shape never driven: the operator-new-null arm writes through
    the null cell in BOTH binaries at divergent offsets (exe 0x5337ab
    mov edx,[esi] with esi=0 -> byte [esi+0x16a]; ours 0x6dbedb
    mov eax,[esi] -> byte [esi+0x188]) -- a fault in a real process
    on both sides, ported faithfully, never driven.  No set may
    allocate more than 14 cells (pool 16): exhaustion would return 0
    on ours (mapped page 0 keeps it running) while the exe faults.

 6. ILT thunks: ours' calls go through ILT jmps to the map-resolved
    real bodies (operator new, the SprayCell ctor, SetSequenceDirection,
    SetPalette); stubs are registered at those real bodies, and the
    RECURSIVE self-call is deliberately un-stubbed so the recursion
    runs for real on both sides (exe calls 0x533600 directly).

 7. Exe stack-frame accounting: the `mov dword [esp+0x34], 0xffffffff`
    in front of each AddVisualToArea vcall writes the SEH scope state
    slot (the callee pops 0xC and ESP returns to E-0x2C), NOT the
    nCount argument -- the recursion gate below reads the original
    nCount on both sides.  The exe's ebp reuse (word [this+0x2a0] ->
    cell+0x2a0, then ebp reloaded with nDir -> cell+0x1dc) matches
    ours' plain byte/word copies semantically; both land in the
    dropped cell region.
"""

import struct
from pathlib import Path

import layout

STACK_LO = 0x10000000           # machine.STACK_LO

CELL0 = STACK_LO + 0x1000       # operator-new pool base ('STACK*' fold)
CELL_STRIDE = 0x300             # >= the 0x2a2 cell extent, no cell overlap
POOL_N = 16                     # covers the max R(4,0)=14 cells

# exe literals (CProjectileSprayCell / CProjectileBAM)
EXE_ANIM = 0x192                # m_animation (CVidCell*)
EXE_AREA = 0xEA                 # m_pArea (projectile moved; base 0x12)
EXE_POSZ = 0xE                  # m_posZ
EXE_BHH = 0x16A                 # m_bHasHeight
EXE_W2A0 = 0x2A0                # field_2A0 (word with field_2A1)
EXE_W2A1 = 0x2A1                # field_2A1

CASE = {
    'name': 'CProjectileSPBRNHND::SpawnSprayCells',
    'short': 'SpraySpawnCells',
    'exe': 0x533600,
    'ours': ('map', '?SpawnSprayCells@CProjectileSPBRNHND@@QAEX'
                    'ABVCPoint@@FFH@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileSPBRNHND',
    'this_size': 0x2A2,         # exe extent 0x2a2 (ours matches post-task-107)
    'members': (),
    'field_mapped': True,
    'vptr_norm': False,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'ctor_orig': 0x52AD60,
        'ctor_ours': ('map', '??0CProjectileSprayCell@@QAE@VCResRef@@@Z'),
        'seqdir_orig': 0x52C8C0,
        'seqdir_ours': ('map', '?SetSequenceDirection@CProjectileBAM@@'
                               'QAEXPAVCVidCell@@@Z'),
        'setpalette_orig': 0x7AE300,
        'setpalette_ours': ('map', '?SetPalette@CVidCell@@QAEXABVCVid'
                                   'Palette@@@Z'),
        'addvis_orig': 0x533AE0,
        'addvis_ours': ('map', '?AddVisualToArea@CProjectileSprayCell@@'
                               'UAEXPAVCGameArea@@ABVCPoint@@H@Z'),
    },
    'returns': 'void',
}

_GEO = {}


def _geo(side, pe):
    if side == 'orig':
        assert EXE_ANIM + 8 == 0x19A        # m_palette follows anim/shadow
        assert EXE_ANIM + 4 == 0x196        # m_shadow
        assert EXE_W2A0 + 1 == EXE_W2A1
        assert EXE_BHH == 0x16A
        return {'anim': EXE_ANIM, 'area': EXE_AREA, 'posz': EXE_POSZ,
                'bhh': EXE_BHH, 'w2a0': EXE_W2A0, 'w2a1': EXE_W2A1}
    pdb = Path(pe.path).with_suffix('.pdb')
    tr = layout.our_offsets(pdb, 'CProjectileSPBRNHND')
    # post-task-107 ours' CProjectileBAM base sits AT the exe offsets;
    # the copied lifetime word is SPBRNHND's own m_animationLifetime
    # (exe word [this+0x2a0]); its second byte is +1
    assert tr['m_animation'][0] == EXE_ANIM
    assert tr['m_pArea'][0] == EXE_AREA
    assert tr['m_posZ'][0] == EXE_POSZ
    assert tr['m_bHasHeight'][0] == EXE_BHH
    life = tr['m_animationLifetime'][0]
    assert life == EXE_W2A0
    return {'anim': tr['m_animation'][0], 'area': tr['m_pArea'][0],
            'posz': tr['m_posZ'][0], 'bhh': tr['m_bHasHeight'][0],
            'w2a0': life, 'w2a1': life + 1}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    # fixed allocation order on both sides -> identical 'blk+...' addrs
    ptp = blk_alloc(8)
    b_cnt = blk_alloc(4)
    b_dir = blk_alloc(4)
    b_sec = blk_alloc(4)
    area = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('pt', ptp, 8, 'ref'),
        ('count', b_cnt, 4, 'val'),
        ('dir', b_dir, 4, 'val'),
        ('sec', b_sec, 4, 'val'),
    ])
    geo = _geo(side, pe)
    sent = ctx['sent']

    # this-object state the spawner reads
    m.uc.mem_write(this + geo['anim'], struct.pack('<I', sent['vidcell']))
    m.uc.mem_write(this + geo['area'], struct.pack('<I', area))
    m.uc.mem_write(this + geo['posz'],
                   struct.pack('<i', inp.get('posz', 5)))
    m.uc.mem_write(this + geo['bhh'], b'\x01')
    m.uc.mem_write(this + geo['w2a0'], struct.pack('<H', 0x5A5A))
    px, py = inp.get('ptx', 100), inp.get('pty', 200)
    m.uc.mem_write(ptp, struct.pack('<ii', px, py))
    m.uc.mem_write(b_cnt, struct.pack('<i', inp.get('count', 0)))
    m.uc.mem_write(b_dir, struct.pack('<i', inp.get('dir', 0)))
    m.uc.mem_write(b_sec, struct.pack('<i', inp.get('sec', 0)))
    # ctor resref halves live in the shared CVidCell; distinct values so
    # the push order (field_ac first, then field_b0) is observable
    m.uc.mem_write(sent['vidcell'] + 0xAC, struct.pack('<I', 0x11111111))
    m.uc.mem_write(sent['vidcell'] + 0xB0, struct.pack('<I', 0x22222222))

    if side == 'ours':
        # fake page-0 vtable for the zeroed pool cell (waiver 4)
        m.uc.mem_map(0, 0x1000)
        m.uc.mem_write(0x88, struct.pack('<I', addrs['addvis_ours']))

    new = {'name': 'operator new', 'kind': 'code',
           'addr': addrs['new_' + side], 'conv': 'cdecl', 'nargs': 1,
           'pop': 0, 'action': 'plain', 'ret': 0,
           'arg_masks': [0xFFFFFF00],          # size drift, waiver 3
           'rets': [CELL0 + CELL_STRIDE * k for k in range(POOL_N)]}
    m.add_stub(new)
    m.add_stub({'name': 'CProjectileSprayCell::CProjectileSprayCell',
                'kind': 'code', 'addr': addrs['ctor_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'action': 'plain', 'ret': 'ecx'})
    m.add_stub({'name': 'CProjectileBAM::SetSequenceDirection',
                'kind': 'code', 'addr': addrs['seqdir_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'plain', 'ret': 0,
                'arg_masks': [None, None]})
    m.add_stub({'name': 'CVidCell::SetPalette',
                'kind': 'code', 'addr': addrs['setpalette_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'plain', 'ret': 0,
                'arg_masks': [None, 0]})
    m.add_stub({'name': 'CProjectileSprayCell::AddVisualToArea',
                'kind': 'code', 'addr': addrs['addvis_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'action': 'plain', 'ret': 0})
    return m


SETS = {
    # count 0, second row -> two root cells (R(0,0)=2)
    'count0-b0': dict(count=0, dir=7, sec=0),
    # count 0, first row only -> one cell (R(0,1)=1)
    'count0-b1': dict(count=0, dir=7, sec=1),
    # count 1: R(1,0)=2 / R(1,1)=1
    'count1-b0': dict(count=1, dir=0, sec=0),
    'count1-b1': dict(count=1, dir=3, sec=1),
    # count 2 across all 8 table rows: R(2,0)=5 / R(2,1)=2
    'count2-b0': dict(count=2, dir=15, sec=0),
    'count2-b1': dict(count=2, dir=15, sec=1),
    # count 3: R(3,0)=9 / R(3,1)=3
    'count3-b0': dict(count=3, dir=1, sec=0),
    'count3-b1': dict(count=3, dir=2, sec=1),
    # deepest driven recursion: 14 allocations, pool exactly covers it
    'count4-b0': dict(count=4, dir=1, sec=0),           # R(4,0)=14
    'count4-b1': dict(count=4, dir=8, sec=1),           # R(4,1)=4
    # direction index below table 0: dir*2 = -2 reads before the table
    'dir-neg': dict(count=1, dir=-1, sec=1),
    # direction index past table 0: dir*2 = 32 lands in table 1
    'dir-over': dict(count=1, dir=16, sec=1),
    # point/posZ edges through the /100 spread: negative + near-max
    'pt-edges': dict(count=1, sec=0, dir=5, ptx=-100000, pty=99999,
                     posz=-5),
    # negative count: sign-extended word read on both sides -> one
    # cell, recursion gate closes (movsx+dec / cmp ax,1)
    'count-neg': dict(count=-1, dir=4, sec=1),
}
