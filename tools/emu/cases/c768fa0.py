"""CASE 0x768FA0 CSpawnList::Execute(CGameArea* pArea, BOOL bForce): the
area-spawn tick.  Reads the world clock, keeps the per-list TIMER/DAY bookkeeping
variables in the game variable hash, decides bSpawn from the stored interval
stamps (or the later-gate ×1296000 formula once field_20 is set), then walks the
CSpawn list summing ExecuteSpawn(pArea) results.

Fixture: the list is planted as two CPtrList nodes (NODE1 -> NODE2, data SP1/SP2
-- SP blobs stay zero, ExecuteSpawn is stubbed); the game hash is the planted
HVT fake (AddKey slot 0 / FindKey slot +4 exe, +8 ours); the chitin chain is
planted so the real trivial getters run on both sides; the ALIAS CStringData
feeds mSectionAlias so both sides build the same "ALIAS_TIMER"/"ALIAS_DAY"
names over real CString machinery; PTIMER/PDAY are blk_alloc'd CVariables whose
+0x28 m_intValue cells COMPARE (the B-path and walk stamps write them).

Sets drive the two gates and three bookkeeping arms: empty list; hour-blocked
(CheckSpawnTimes set, SpawnTimeOfDay bit for hour 2 clear); first-time arms
(field_20 == 0) with neither var found (A1 create-both), both found and quiet
(B elapsed < mInterval, no force), both found + force, day var missing (A2
re-lookup joins B); and the later arms (field_20 != 0) forced, quiet, and
passing the later-gate.

Waivers (all confirmed against the listing before writing this case):
1. pControlVar (this+0x38) stays NULL on both sides: the override arm (exe
   0x4686C0 reads the control variable and can replace the interval) is
   undriven here -- recorded as the row's remaining arm in the evidence doc.
2. Format seam: the exe builds its temp names through VC6 CString::Format
   0x7FAEE8 (cdecl, caller-cleans) and ours through ?FormatV@CString@@ (stubbed
   inline_ok on the ours side; ours' CRT exposes __stdio_common_vsprintf, not
   plain vsnprintf).  Both sides converge on the same shared ALIAS source plus
   the "_TIMER"/"_DAY" literals (exe 0x8B9568 / 0x8B9560, byte-verified); the
   per-argument bytes are not compared -- the built names are witnessed by the
   FindKey call pattern and the alloc-call counts.
3. CString alloc model: the exe pops/pushes four MFC fixed-size pools
   (0xa169d0 <=0x40 / 0xa169a8 <=0x80 / 0xa16980 <=0x100 / 0xa16958 <=0x200;
   AllocBuffer 0x7FCA87, pop reads [pool+0xC]) -- seeded with chained
   STACK-region blocks because CRT/MFC init never runs under the emu; ours'
   compat CString deeps every copy, scripted bump mallocs at distinct
   addresses.  The in-image pool free-head churn is an image-write sequence
   asymmetry ours does not perform: verdicts here are expected to be
   EQUAL(state) (transient same-value churn, final state agrees) -- the
   c469040 precedent, all 15 sets EQUAL(state) with the identical seeding.
4. ours' CVariable::SetName is stubbed (inline_ok, ret 0): the compat body
   goes through a runtime-initialized dispatch cell that faults under the emu.
   The exe SetName runs real (COW: no alloc, InterlockedIncrement only).  The
   var objects are STACK-region on both sides so the name stores drop.
5. VC6 CString internals on the exe side are IAT stubs (inline_ok):
   InterlockedIncrement 0x847138 / InterlockedDecrement 0x847140 (real
   read-modify-write actions -- a plain ret would corrupt COW sharing and
   free live blocks), lstrlenA 0x84713C (CString(LPCTSTR) ctor 0x7FCD57),
   EnterCriticalSection 0x8472CC / LeaveCriticalSection 0x8472C8.
6. Trivial getters run REAL and un-stubbed on both sides: GetObjectGame (exe
   reads [chitin+0x1C54], ours the live m_pObjectGame offset), GetVariables
   (exe [game+0x47FC] / ours live m_variables), GetWorldTimer (exe world-time
   tick at [game+0x1B78], ours nested m_worldTime.m_gameTime -- GT planted at
   the per-side offset), GetResRefStr over the planted "AR1000" (exe area
   m_resRef 0x1F0, ours asserted equal).  Invisible to parity; keeps the
   whole clock/lookup chain honest.
7. ExecuteSpawn is hooked at the REAL entry on both sides: the exe calls it
   directly (call 0x76B160) and ours keeps an out-of-line copy called through
   the ILT thunk 0x411bcb -> 0x7d8060 (verified in the built binary -- not
   inlined).  SP1/SP2 sit at identical fixed addresses on both sides so the
   kept this-argument compares.
8. FindKey/AddKey dispatch virtually through the planted HVT on both sides:
   the exe vtable slots are AddKey +0 / FindKey +4 (call [edx]/[edx+4]),
   ours AddKey +0 / FindKey +8 -- one pack('<III', AddKey, FindKey, FindKey)
   serves both layouts.  The stubs hook exe tail-padding pockets 0x769461
   (ak) / 0x76945F (fk) in the NOP run after the 0x76945B function end;
   execution only reaches them through the planted table.  FindKey's by-value
   CString argument normalizes to 'STACK*' on both sides (fresh frame layout
   differs), and AddKey's by-value CVariable likewise.
9. exe-side member offsets are listing-verified literals (mSectionAlias 0x1C,
   field_20/24/28 0x20/0x24/0x28, CheckSpawnTimes 0x2C, SpawnTimeOfDay 0x30,
   mInterval 0x34, pControlVar 0x38; CPtrList head +4 / count +0xC; CVariable
   m_intValue 0x28; CGameArea m_resRef 0x1F0; chitin global 0x8CF6DC;
   CInfGame 0x1C54/0x47FC/0x1B78); ours-side offsets are read from the PDB
   via layout and asserted against those roles.
10. Clock constants: day divisor 108000 at [0x84EC10], the 15/60/5 hour chain
    at 0x84EC0C..0E, "_TIMER"/"_DAY" at 0x8B9568/0x8B9560, and the later-gate
    x1296000 verified in the listing as lea x5 x5 x5 (x125) x lea x9 x9 (x81)
    x shl 7 (x128) = 1,296,000 -- matching our port's constant.
11. The A1 create-both arm stamps field_24/field_28 and adds BOTH bookkeeping
    variables (AddKey twice) without re-looking anything up; the A2 arm adds
    only the DAY var and re-looks it up (third FindKey) before joining B.
    Both behaviors are pinned by the fk/ak rets scripts per set.
12. clang-format is skipped on this file (it mangles case docstrings) per the
    c42ffd0 precedent.
"""
import struct
from pathlib import Path

# STACK region (machine-mapped wholesale): alloc/scratch/object pages --
# every write into them drops from the compare.
BALDUR = 0x10038000  # chitin blob: the only real read is [chitin+pObjectGame]
ALIAS = 0x10048000   # planted mSectionAlias CStringData ("ALIAS")
CSTR1 = 0x10050000   # ours deep-copy bump base (24 x 0x40 strides)
NODE1 = 0x10064000   # CPtrList node 1 {next=NODE2, prev=0, data=SP1}
NODE2 = 0x10065000   # CPtrList node 2 {next=0, prev=0, data=SP2}
SP1 = 0x10066000     # CSpawn blob 1 (stays zero; ExecuteSpawn stubbed)
SP2 = 0x10067000     # CSpawn blob 2
AREA = 0x10068000    # CGameArea blob (m_resRef "AR1000")
GAME = 0x1006A000    # CInfGame blob (world-time tick + m_variables)
FCELL = 0x1006C000   # bForce arg cell (mode 'val')
POOL = 0x10070000    # seeded exe CString fixed-pool free lists (orig only)
CSTR2 = 0x10080000   # ours ??2 cushion
CSTR3 = 0x10081000   # ours ??2 cushion
CSTR4 = 0x10082000   # ours ??2 cushion
# fixed page OUTSIDE the stack span, mem_map'd per build:
HVT = 0x1F001000     # CVariableHash vtable (page 0x1F000000+0x2000)
# the CSpawnList this blob is blk_alloc(0x40) in the BLK region (identical
# address on both sides) so the field_20/24/28 stamp writes classify as
# 'this' and replay through final_state -- the standard case pattern

CASE = {
    'name': 'CSpawnList::Execute',
    'short': 'SpawnListExecute',
    'exe': 0x768FA0,
    'ours': ('map', '?Execute@CSpawnList@@QAEHPAVCGameArea@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CSpawnList',
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'image': [],
    'extra': {
        # COMPARED stubs (exe literal pocket or real entry / ours map-resolved)
        'fk': 0x76945F,  # exe CVariableHash vtable slot +4 pocket
        'fk_ours': ('map', '?FindKey@CVariableHash@@UAEPAVCVariable@@VCString@@@Z'),
        'ak': 0x769461,  # exe CVariableHash vtable slot +0 pocket
        'ak_ours': ('map', '?AddKey@CVariableHash@@UAEHAAVCVariable@@@Z'),
        'es': 0x76B160,  # exe direct call -> real CSpawn::ExecuteSpawn entry
        'es_ours': ('map', '?ExecuteSpawn@CSpawn@@QAEHPAVCGameArea@@@Z'),
        # alloc/free, never compared (arity drift + known size divergence)
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'dl': 0x7FC984,
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'msetiat_ours': ('import', 'memset'),
        'strstr_ours': ('import', 'strstr'),
        # ours' CVariable ctor / early CString copies run through the
        # ucrt strncpy import (921959fdf); the exe's run its in-image
        # _strncpy.  Fixture sources are NUL-padded, so 'copy' is exact.
        'sncpy_ours': ('import', 'strncpy'),
        # format seam (exe VC6 CString::Format / ours FormatV)
        'fmt': 0x7FAEE8,
        'fv_ours': ('map', '?FormatV@CString@@QAEXPBDPAD@Z'),
        # fresh-var name store (ours only; exe SetName runs real)
        'sn_ours': ('map', '?SetName@CVariable@@QAEXVCString@@@Z'),
        # planted global (exe literal 0x8CF6DC)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

# Clock model (waiver 10): GT is the planted world tick count; the exe derives
# the hour as ticks%108000/15/60/5 and the day as ticks//108000+1.
GT = 333000
DAYSCALE = 108000
LATERSCALE = 1296000
HOUR = (GT % DAYSCALE) // 15 // 60 // 5
TODAY = ((GT // DAYSCALE) + 1) & 0xFFFF
MIV = 600000

# count = list length; chk/stod = CheckSpawnTimes/SpawnTimeOfDay gate;
# miv = mInterval; f20/f24/f28 = the bookkeeping fields (f20 != 0 selects the
# later-gate path); ptv/pdv = the PTIMER/PDAY m_intValue plants; pt/pd select
# the FindKey rets (1 -> found / 0 -> not found); es1/es2 = ExecuteSpawn rets;
# force = bForce.
W = dict(count=2, chk=0, stod=0, miv=MIV, f20=0, f24=0, f28=0,
         ptv=111, pdv=4, pt=0, pd=0, es1=5, es2=3, force=0)
SETS = {
    'empty-list': dict(W, count=0),
    'hour-blocked': dict(W, chk=1, stod=0xFFFFFFFB),
    'first-create-both': dict(W),
    'first-found-quiet': dict(W, pt=1, pd=1),
    'first-found-force': dict(W, pt=1, pd=1, force=1),
    'first-day-notfound': dict(W, pt=1, pd=0, force=1),
    'later-force': dict(W, f20=1, pt=1, pd=1, force=1, es1=2, es2=2),
    'later-quiet': dict(W, f20=1, pt=0, pd=0, force=0, f24=GT, f28=TODAY,
                        es1=0, es2=0),
    'later-pass': dict(W, f20=1, pt=1, pd=1, force=0, f24=0, f28=0,
                       es1=1, es2=0),
}


def plan(inp, ptimer, pday):
    """(fk_rets, es_rets, walk) in RUN ORDER, mirroring the exe's gates."""
    if inp['count'] < 1 or (inp['chk'] and not (inp['stod'] >> HOUR) & 1):
        return [], [], False
    # the FindKey pair runs unconditionally on every reached set: TIMER then
    # DAY; A2 appends the day re-lookup
    fk = [ptimer if inp['pt'] else 0, pday if inp['pd'] else 0]
    if inp['f20']:
        bspawn = 0  # only the later-gate below can arm the walk
    elif not inp['pt']:
        bspawn = 1  # A1: first-time create-both always arms the walk
    else:
        elapsed = (((TODAY - inp['pdv']) & 0xFFFFFFFF) * DAYSCALE
                   - inp['ptv'] + GT) & 0xFFFFFFFF
        bspawn = 1 if elapsed >= inp['miv'] else inp['force']
        if not inp['pd']:
            fk.append(pday)  # A2's third FindKey
    if inp['f20']:
        later = (((TODAY - inp['f28']) & 0xFFFFFFFF) * LATERSCALE
                 - inp['f24'] + GT) & 0xFFFFFFFF
        walk = bool(inp['force']) or later >= inp['miv']
    else:
        walk = bool(bspawn)  # the first-time join tests only bSpawn
    es = [inp['es1'], inp['es2']] if walk else []
    return fk, es, walk


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        sl = layout.our_offsets(pdb, 'CSpawnList')
        off_alias = sl['mSectionAlias'][0]
        off_f20 = sl['field_20'][0]
        off_f24 = sl['field_24'][0]
        off_f28 = sl['field_28'][0]
        off_chk = sl['CheckSpawnTimes'][0]
        off_stod = sl['SpawnTimeOfDay'][0]
        off_miv = sl['mInterval'][0]
        off_pcv = sl['pControlVar'][0]
        assert off_alias == 0x1C  # exe: mSectionAlias at this+0x1C
        assert (off_f20, off_f24, off_f28) == (0x20, 0x24, 0x28)
        assert (off_chk, off_stod, off_miv, off_pcv) == (0x2C, 0x30, 0x34,
                                                         0x38)
        off_head = layout.nested_offset(pdb, 'CSpawnList', ('m_pNodeHead',))
        off_count = layout.nested_offset(pdb, 'CSpawnList', ('m_nCount',))
        assert (off_head, off_count) == (4, 0xC)  # exe [esi+4]/[esi+0xC]
        off_resref = layout.our_offsets(pdb, 'CGameArea')['m_resRef'][0]
        assert off_resref == 0x1F0  # exe: m_resRef at area+0x1F0
        assert layout.our_offsets(pdb, 'CVariable')['m_intValue'][0] == 0x28
        off_pg = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        off_hv = layout.our_offsets(pdb, 'CInfGame')['m_variables'][0]
        off_wt = layout.nested_offset(
            pdb, 'CInfGame', ('m_worldTime', 'm_gameTime'))
    else:
        # exe offsets, each verified against the vanilla listing (see the
        # evidence doc): CSpawnList mSectionAlias 0x1C, field_20/24/28
        # 0x20/0x24/0x28 (stamp sites 0x7692A6/0x76925A/0x7693D9),
        # CheckSpawnTimes 0x2C, SpawnTimeOfDay 0x30, mInterval 0x34,
        # pControlVar 0x38; CPtrList head [esi+4] (walk 0x7693D9) / count
        # [esi+0xC] (gate 0x76910D); CVariable m_intValue 0x28 (B elapsed
        # 0x769277 / A2 0x7691DB); CGameArea m_resRef 0x1F0 (GetResRefStr
        # arg 0x769202); chitin global 0x8CF6DC; CInfGame m_pObjectGame
        # 0x1C54, m_variables 0x47FC (GetVariables 0x4286A0), world-time
        # tick 0x1B78 (GetWorldTimer chain).
        off_alias, off_f20, off_f24, off_f28 = 0x1C, 0x20, 0x24, 0x28
        off_chk, off_stod, off_miv, off_pcv = 0x2C, 0x30, 0x34, 0x38
        off_head, off_count = 4, 0xC
        off_resref = 0x1F0
        off_pg, off_hv, off_wt = 0x1C54, 0x47FC, 0x1B78

    ptimer = blk_alloc(0x40)  # FindKey(TIMER) ret: compared cell at +0x28
    pday = blk_alloc(0x40)    # FindKey(DAY) ret: compared cell at +0x28
    this = blk_alloc(0x40)    # CSpawnList: BLK-region, so the field_20/24/28
    # stamp writes classify 'this' (span check) and replay through final_state
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, 0x40,
                [('pArea', AREA, 0x200, 'ref'), ('bForce', FCELL, 4, 'val')])

    m.uc.mem_map(0x1F000000, 0x2000)  # HVT page (ctor never touches it)

    # orig only: the exe's CString AllocBuffer (0x7FCA87) pops the four MFC
    # fixed-size pools; the pop reads [pool+0xC] (free head) and takes one
    # node (node[0] = next).  CRT/MFC init never runs under the emu so the
    # pools start empty; seed each free list with chained STACK-region blocks
    # (stack writes drop, so only the returned buffers' CONTENT is observed
    # and the real allocator code runs unchanged).  The last node self-loops
    # so the head stays valid however many allocs a set performs; frees push
    # back in LIFO order so the heads net out at rest (waiver 3).
    if side == 'orig':
        pools = ((0xa169d0, 0x40, 8), (0xa169a8, 0x80, 2),
                 (0xa16980, 0x100, 2), (0xa16958, 0x200, 2))
        cur = POOL
        for pa, bsz, cnt in pools:
            nodes = [cur + i * bsz for i in range(cnt)]
            for i, node in enumerate(nodes):
                m.uc.mem_write(node, pack('<I', nodes[i + 1] if i + 1 <
                                          len(nodes) else node))
            m.uc.mem_write(pa + 0xC, pack('<I', nodes[0]))
            cur = nodes[-1] + bsz

    # one hash vtable pack serves both slot layouts (waiver 8)
    m.uc.mem_write(HVT, pack('<III', a('ak'), a('fk'), a('fk')))

    # mSectionAlias over a real CStringData header ("ALIAS") so both sides'
    # CString code copies from it when building the bookkeeping names
    alias_text = b'ALIAS'
    m.uc.mem_write(ALIAS - 0xC,
                   pack('<iii', 1, len(alias_text), len(alias_text))
                   + alias_text + bytes(1))
    m.uc.mem_write(this + off_alias, pack('<I', ALIAS))

    # the list: head -> NODE1 -> NODE2, data SP1/SP2 (nonzero so the walk
    # takes both on both sides; ExecuteSpawn is stubbed at its real entry)
    m.uc.mem_write(this + off_head, pack('<I', NODE1))
    m.uc.mem_write(this + off_count, pack('<I', inp['count']))
    m.uc.mem_write(NODE1, pack('<III', NODE2, 0, SP1))
    m.uc.mem_write(NODE2, pack('<III', 0, 0, SP2))

    # the compared bookkeeping fields (pControlVar stays NULL -- waiver 1)
    m.uc.mem_write(this + off_f20, pack('<I', inp['f20']))
    m.uc.mem_write(this + off_f24, pack('<I', inp['f24']))
    m.uc.mem_write(this + off_f28, pack('<I', inp['f28']))
    m.uc.mem_write(this + off_chk, pack('<I', inp['chk']))
    m.uc.mem_write(this + off_stod, pack('<I', inp['stod']))
    m.uc.mem_write(this + off_miv, pack('<I', inp['miv']))

    # area resref for the real GetResRefStr on both sides
    m.uc.mem_write(AREA + off_resref, b'AR1000' + bytes(2))

    # GLOBAL: chitin -> baldur -> game (variables hash + world-time tick)
    chglob = 0x8CF6DC if side == 'orig' else a('chitin')
    m.uc.mem_write(chglob, pack('<I', BALDUR))
    m.uc.mem_write(BALDUR + off_pg, pack('<I', GAME))
    m.uc.mem_write(GAME + off_hv, pack('<I', HVT))
    m.uc.mem_write(GAME + off_wt, pack('<I', GT))

    # the found bookkeeping CVariables: m_intValue at +0x28 on both sides
    m.uc.mem_write(ptimer + 0x28, pack('<I', inp['ptv']))
    m.uc.mem_write(pday + 0x28, pack('<I', inp['pdv']))

    # bForce argument cell
    m.uc.mem_write(FCELL, pack('<I', inp['force']))

    fk_rets, es_rets, _walk = plan(inp, ptimer, pday)

    if side == 'orig':
        # exe operator new is never reached (all locals are stack objects)
        # but keep a valid ret so an unexpected call cannot fault
        malloc_rets = [0]
    else:
        # ours' compat CString deeps every copy: distinct bump addresses so
        # no live block is ever aliased (unconsumed rets are harmless)
        bump = [CSTR1]

        def alloc():
            v = bump[0]
            bump[0] = v + 0x40
            return v
        malloc_rets = [alloc() for _ in range(24)]

    # COMPARED stubs - same spec shape on both sides (a() resolves per side)
    for spec in (
        {'name': 'fk', 'addr': a('fk'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None], 'rets': fk_rets},
        {'name': 'ak', 'addr': a('ak'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None], 'rets': [0, 0]},
        {'name': 'es', 'addr': a('es'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None, None], 'rets': es_rets},
    ):
        m.add_stub(spec)

    if side == 'orig':
        for spec in (
            {'name': 'nw', 'addr': a('nw'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [0], 'rets': malloc_rets,
             'inline_ok': True},
            {'name': 'dl', 'addr': a('dl'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [None], 'inline_ok': True},
            # kernel32 imports through the exe IAT (slot VAs verified in the
            # listing; same slots as c469040)
            {'name': 'ii', 'addr': 0x847138, 'kind': 'iat', 'conv': 'stdcall',
             'nargs': 1, 'pop': 4, 'arg_masks': [None], 'inline_ok': True,
             'action': 'interlocked_inc'},
            {'name': 'id', 'addr': 0x847140, 'kind': 'iat', 'conv': 'stdcall',
             'nargs': 1, 'pop': 4, 'arg_masks': [None], 'inline_ok': True,
             'action': 'interlocked_dec'},
            {'name': 'ls', 'addr': 0x84713C, 'kind': 'iat', 'conv': 'stdcall',
             'nargs': 1, 'pop': 4, 'arg_masks': [None], 'inline_ok': True,
             'action': 'strlen'},
            {'name': 'cs1', 'addr': 0x8472CC, 'kind': 'iat', 'conv': 'stdcall',
             'nargs': 1, 'pop': 4, 'arg_masks': [None], 'inline_ok': True},
            {'name': 'cs2', 'addr': 0x8472C8, 'kind': 'iat', 'conv': 'stdcall',
             'nargs': 1, 'pop': 4, 'arg_masks': [None], 'inline_ok': True},
            # VC6 CString::Format: this pushed as first stack arg, caller
            # cleans 0x10 (waiver 2); args masked off -- own-image literals
            {'name': 'fmt', 'addr': a('fmt'), 'conv': 'cdecl', 'nargs': 4,
             'pop': 0, 'arg_masks': [0, 0, 0, 0], 'inline_ok': True},
        ):
            m.add_stub(spec)
    else:
        for spec in (
            {'name': 'nw', 'addr': a('nw'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [0], 'rets': [CSTR3, CSTR4],
             'inline_ok': True},
            {'name': 'dl', 'addr': a('dl'), 'conv': 'cdecl', 'nargs': 2,
             'pop': 0, 'arg_masks': [None, 0], 'inline_ok': True},
            {'name': 'malloc', 'addr': a('malloc'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
             'rets': malloc_rets, 'inline_ok': True},
            {'name': 'free', 'addr': a('free'), 'kind': 'iat', 'conv': 'cdecl',
             'nargs': 1, 'pop': 0, 'arg_masks': [None], 'inline_ok': True},
            {'name': 'mcpyiat', 'addr': a('mcpyiat'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 3, 'pop': 0,
             'arg_masks': [None, None, None], 'action': 'copy',
             'inline_ok': True},
            {'name': 'msetiat', 'addr': a('msetiat'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 3, 'pop': 0,
             'arg_masks': [None, None, None], 'action': 'fill',
             'inline_ok': True},
            {'name': 'strstr', 'addr': a('strstr'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 2, 'pop': 0, 'action': 'strstr',
             'inline_ok': True},
            # ours' CVariable ctor name copies go through the ucrt
            # strncpy import (921959fdf); exe's ctor is in-image
            # _strncpy.  Same binding as c4688a0/c480480 'sncpy'.
            {'name': 'sncpy', 'addr': a('sncpy'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 3, 'pop': 0,
             'arg_masks': [None, None, None], 'action': 'copy',
             'inline_ok': True},
            # compat CVariable::SetName goes through a runtime-initialized
            # dispatch cell that faults under the emu (waiver 4)
            {'name': 'sn', 'addr': a('sn'), 'conv': 'thiscall', 'nargs': 1,
             'pop': 4, 'arg_masks': [0, None], 'inline_ok': True},
            # ours' format funnel (waiver 2): thiscall, this + (fmt, args)
            {'name': 'fv', 'addr': a('fv'), 'conv': 'thiscall', 'nargs': 2,
             'pop': 8, 'arg_masks': [0, 0], 'inline_ok': True},
        ):
            m.add_stub(spec)
    return m
