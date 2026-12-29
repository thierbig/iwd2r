"""0x4D3B80 CUIManager::fInit(CWarp*, CResRef, int) -- UI resource load.

exe (0x4D3B80, thiscall ret 0x10 = CResRef by value (2 dwords) + pWarp +
bDoubleSize): guards on [this+4] (m_bInitialized) == 1 -> je early-out;
assigns m_cResRef ([this+8], 8 bytes) via CResRef::operator= (exe
0x78ac30 / ours sret-form ??4CResRef@@QAE?AV0@ABV0@@Z -- SHAPE absorbed:
both sides stubbed inline_ok with action store_this writing the two
param dwords through the receiver, so the per-side sret/ABI dance stays
out of the compare); stores m_pWarp [this+0x10], zeroes [this],
[+0x14..+0x28], [+0x2E]=1, byte [+0x2D]=1, [+0x32]=-1, [+0x76]=0, and
three CRect::SetRect(rect,0,0,0,0) calls through function-pointer slot
ds:0x8474CC (unbound on the raw image -- c4d39b0 pattern; write_args
stores the four zeros so the exe side zeroes +0x7A/+0x8A/+0x9A like
ours' inline SetRect).  Then pRes = g_pChitin->cDimm.GetResObject(
&cResRef-copy, 1002 (0x3ea), TRUE): exe reads g_pChitin (0x8cf6d8),
adds 0x542 (its cDimm offset), ours reads its own g_pChitin slot and
its own cDimm offset -- receivers MASKED (arg_masks[0]=0), stub returns
the planted CResUI block.  Demand (exe 0x401400 / ours
?Demand@CResUI@@QAEPAXXZ) gated: NULL -> je early-out BEFORE the
m_bDoubleSize store; nonzero -> [this+0xAA]=bDoubleSize, GetPanelNo
(exe 0x4014a0), and a per-panel loop (exe direct calls 0x401460
GetPanel / 0x401520 GetControlNo / 0x4014c0 GetControl, `test byte
[eax+0x1a],0x2` wFlags filter, operator new 0x7fc95b (0x12a bytes),
CUIPanel ctor 0x4d2750, CreateControl 0x76d370, CTypedPtrList::AddTail
0x7fbe4e for m_lPanels [this+0xAE] and pPanel->m_lControls
[panel+4]); ours is the same chain via ILT thunks (??0CUIPanel@@,
?CreateControl@CUIControlBase@@, compat ?AddTail@CPtrList@@) --
stub addresses land on the real functions, the ILT jmp flows into
them (c403fb0 operator-new pattern).  Loop tail: [this+4]=1, Release
(exe 0x401ba0), g_pChitin->cDimm.ReleaseResObject(pRes) (exe 0x787ce0).

The panel loop IS driven now ('panels'/'newnull'/'ctlnull' sets): the
CResUI getters run REAL per-set rets scripts (GetPanelNo -> gpn,
GetPanel rets the planted UI_PanelHeader_st blocks h1/h2 in exe call
order test-then-ctor-arg, GetControlNo -> gcn, GetControl -> the
planted UI_Control_st block or NULL) and the construction contracts
are stubbed on BOTH sides as out-of-scope machinery: operator new
(cdecl pop 0, caller cleans -- c403fb0), CUIPanel ctor (thiscall ret 8,
this = the new block -- its internals are row 0x4D2750 and are read
there, per 4d2794 it asserts manager+panelInfo), CreateControl (cdecl
pop 0 -- c4d2ae0 shape), CPtrList::AddTail (both list tails), and
CUtil::UtilAssert for the controlInfo==NULL arm.  The exe's wFlags
filter is `test byte [eax+0x1a],0x2` -> jne skips the panel; the panel
pPanel==NULL arm (new or ctor NULL) jumps 0x4d3d6c skipping
m_bInitialized=1/Release/ReleaseResObject, ours `return` matches.  The
exe's NULL-controlInfo arm calls UtilAssert(0x1bf, 0x8ab94c, 0x8ab978,
NULL); ours expands UTIL_ASSERT to the same-shaped
CUtil::UtilAssert(__LINE__, __FILE__, "controlInfo != NULL", NULL) call
-- line/file/cond MASKED (ours __LINE__ 99 in src/CUIManager.cpp vs exe
baked 447/ChUI.cpp: the strings are per-side image addresses, only the
NULL 4th arg is compared), so the set proves call-occurrence, not the
constant triple.  BOTH sides never return from the assert body: the exe
tail-jmps the CRT exit path `jmp 0x7e9bb9` at 0x780c6d (its fall-through
to CreateControl at 0x4d3d09 is unreachable dead code VC6 could not know
about) and ours abort()s in src/CUtil.cpp (the compiler pads each call
site with int3).  The stub is therefore 'noreturn': the run ends AT the
call and run_case compares the two terminations (c4d23b0 doctrine: the
assert arm is undrivable beyond it).

Sets: 'init' full path (Demand nonzero, no panels); 'demand0' proves
the Demand gate (m_bDoubleSize/+0xAA, m_bInitialized=TRUE, Release and
ReleaseResObject all skipped); 'already' proves the m_bInitialized
guard (no calls at all); 'poison' full path from 0xAA-filled this;
'panels' drives the loop over 2 panels -- p1 wFlags bit1 clear (full
body: new + ctor + AddTail(m_lPanels) + 1 control through
GetControlNo/GetControl/CreateControl + AddTail(m_lControls)), p2
wFlags bit1 SET (test-only skip, covers the jne arm and the outer
++i/jl counter twice); 'newnull' drives operator new -> NULL (pPanel
early-out, no ctor/AddTail/GetControlNo); 'ctlnull' drives
GetControl -> NULL (both sides terminate AT the UtilAssert call --
'both sides assert' EQUAL, one-side-returns is DIFF).  CResUI getter
stubs are masked and return planted blocks so a stray iteration
cannot crash.
"""

import struct

CASE = {
    'name': 'CUIManager::fInit',
    'short': 'fInit: field reset + SetRects + CResUI demand gate + panel loop driven',
    'exe': 0x4D3B80,
    'size': 0x260,           # function bytes 0x4D3B80..0x4D3D80
    'object': 'CUIManager',  # world.py settle/assemble need the key on hand-written tables
    'ours': ('map', '?fInit@CUIManager@@QAEXPAVCWarp@@VCResRef@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': ('m_bInitialized', 'm_cResRef', 'm_pWarp', 'm_bDoubleSize',
                'm_lPanels'),
    'field_mapped': False,
    'strings': [],
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        # chitin_ours/base_ours: the hand-written-table marker pair the
        # world.py search path resolves; base = g_pChitin (0x8CF6D8),
        # chitin = g_pBaldurChitin (unused here, present for the check).
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'base_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'opeq_orig': 0x78AC30,
        'opeq_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'getres_orig': 0x786DF0,
        'getres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'demand_orig': 0x401400,
        'demand_ours': ('map', '?Demand@CResUI@@QAEPAXXZ'),
        'gpn_orig': 0x4014A0,
        'gpn_ours': ('map', '?GetPanelNo@CResUI@@QAEHXZ'),
        'gp_orig': 0x401460,
        'gp_ours': ('map', '?GetPanel@CResUI@@QAEPAUUI_PanelHeader_st@@I@Z'),
        'gcn_orig': 0x401520,
        'gcn_ours': ('map', '?GetControlNo@CResUI@@QAEHI@Z'),
        'gc_orig': 0x4014C0,
        'gc_ours': ('map', '?GetControl@CResUI@@QAEPAUUI_Control_st@@II@Z'),
        'rel_orig': 0x401BA0,
        'rel_ours': ('map', '?Release@CResUI@@QAEHXZ'),
        'rro_orig': 0x787CE0,
        'rro_ours': ('map', '?ReleaseResObject@CDimm@@QAEXPAVCRes@@@Z'),
        'new_orig': 0x7FC95B,    # exe operator new import thunk
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'ctor_orig': 0x4D2750,   # exe CUIPanel::CUIPanel(manager, panelInfo)
        'ctor_ours': ('map', '??0CUIPanel@@QAE@PAVCUIManager@@PAUUI_PanelHeader_st@@@Z'),
        'cc_orig': 0x76D370,     # exe CUIControlBase::CreateControl (cdecl)
        'cc_ours': ('map',
                    '?CreateControl@CUIControlBase@@SAPAV1@PAVCUIPanel@@'
                    'PAUUI_Control_st@@@Z'),
        'at_orig': 0x7FBE4E,     # exe MFC import CPtrList::AddTail(void*)
        'at_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'ua_orig': 0x780C00,     # exe CUtil::UtilAssert
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if inp.get('poison'):
        m.uc.mem_write(this, bytes([0xAA]) * size)
    # Guard state: 0 = uninitialized (full path), 1 = already inited.
    m.uc.mem_write(this + 4, struct.pack('<I', inp.get('init', 0)))

    # Call args: signature order is (pWarp, CResRef by value = 2 dwords,
    # bDoubleSize) -- start() reads self.arg_blocks at run time, so the
    # list is attached after the blob is planted (block_init backfilled
    # to match the constructor snapshot).
    pr = m.preseed_heap(0x10, struct.pack(
        '<4I', 0x44332211, 0x88776655, 0xDE12F00D, inp.get('bsize', 7)), 0)
    m.arg_blocks = [('pwarp', pr + 8, 4, 'val'), ('cr_lo', pr, 4, 'val'),
                    ('cr_hi', pr + 4, 4, 'val'), ('bsize', pr + 0xC, 4, 'val')]
    for n, a, s, _md in m.arg_blocks:
        m.block_init[n] = bytes(m.uc.mem_read(a, s))

    # Chitin object (only its address is used -- the cDimm member is
    # never dereferenced because GetResObject is stubbed) and the
    # per-side g_pChitin slot.
    chitin = blk_alloc(0x600)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    # The CResUI "resource" the stubs hand back; content unread
    # (the getters are stubbed, no table is walked inside it).
    pres = m.preseed_heap(0x100, bytes(0x100), 0)

    # Panel-loop fixtures: two UI_PanelHeader_st images (only wFlags at
    # +0x1A is read by fInit itself -- the ctor that would read the rest
    # is stubbed), one UI_Control_st image, and the CUIPanel block the
    # operator-new stub hands back.
    hdr1 = blk_alloc(0x40)
    hdr2 = blk_alloc(0x40)
    ctlb = blk_alloc(0x20)
    nbp = blk_alloc(0x12A)
    m.uc.mem_write(hdr1 + 0x1A, struct.pack('<H', inp.get('wflags1', 0)))
    m.uc.mem_write(hdr2 + 0x1A, struct.pack('<H', inp.get('wflags2', 2)))

    # Per-set loop shape: GetPanel is called test-first then ctor-arg
    # (only when the test passes), GetControlNo once per RUNNING panel,
    # GetControl gcn times.  ctlval=0 (ctlnull) makes GetControl hand
    # back NULL and CreateControl return NULL (assert arm + skip arm).
    gpn = inp.get('gpn', 0)
    gcn = inp.get('gcn', 0)
    ctlval = 0 if inp.get('ctlnull') else ctlb
    newret = 0 if inp.get('newnull') else nbp
    gp_rets = []
    for i in range(gpn):
        hdr = hdr1 if i == 0 else hdr2
        gp_rets += [hdr, hdr]

    # CResRef::operator= -- both sides stubbed (exe 0x78ac30, ours the
    # sret-form ??4CResRef@@QAE?AV0@ABV0@@Z): inline_ok drops the
    # per-side ABI shape from the call list; store_this pins the shared
    # contract m_cResRef ([this+8]) = the two param dwords.
    m.add_stub({'name': 'CResRef::operator=',
                'kind': 'code', 'addr': addrs['opeq_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, 0],
                'default': {'action': 'store_this',
                            'stores': [(0, 4, 0x44332211),
                                       (4, 4, 0x88776655)]},
                'inline_ok': True})

    # GetResObject: receiver = chitin + per-side cDimm offset, args =
    # per-side local addresses -- all masked; returns the planted block.
    m.add_stub({'name': 'CDimm::GetResObject',
                'kind': 'code', 'addr': addrs['getres_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [0, 0, 0, 0],
                'default': {'ret': pres}})

    # CResUI getters -- masked receivers (each side hands back its own
    # planted block); Demand's return is the set flip.
    m.add_stub({'name': 'CResUI::Demand',
                'kind': 'code', 'addr': addrs['demand_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': inp.get('demand', 1)}})
    m.add_stub({'name': 'CResUI::GetPanelNo',
                'kind': 'code', 'addr': addrs['gpn_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': gpn}})
    m.add_stub({'name': 'CResUI::GetPanel',
                'kind': 'code', 'addr': addrs['gp_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0},
                'rets': gp_rets})
    m.add_stub({'name': 'CResUI::GetControlNo',
                'kind': 'code', 'addr': addrs['gcn_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0},
                'rets': [gcn]})
    m.add_stub({'name': 'CResUI::GetControl',
                'kind': 'code', 'addr': addrs['gc_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, 0], 'default': {'ret': 0},
                'rets': [ctlval]})
    m.add_stub({'name': 'CResUI::Release',
                'kind': 'code', 'addr': addrs['rel_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CDimm::ReleaseResObject',
                'kind': 'code', 'addr': addrs['rro_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0}})

    # Panel-loop construction contracts, both sides (out-of-scope
    # machinery; internals are their own rows).  operator new is cdecl
    # pop 0 -- the CALLER cleans (`add esp,4` @0x4d3c86 both sides).
    m.add_stub({'name': 'operator::new',
                'kind': 'code', 'addr': addrs['new_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'default': {'ret': newret}})
    m.add_stub({'name': 'CUIPanel::ctor',
                'kind': 'code', 'addr': addrs['ctor_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'default': {'ret': nbp}})
    m.add_stub({'name': 'CUIControlBase::CreateControl',
                'kind': 'code', 'addr': addrs['cc_' + side],
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [None, None],
                'default': {'ret': ctlval}})
    m.add_stub({'name': 'CPtrList::AddTail',
                'kind': 'code', 'addr': addrs['at_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0x7766}})
    # controlInfo==NULL arm: exe UtilAssert(0x1bf, file, cond, NULL);
    # ours the same-shaped call with its own line/file/cond -- mask the
    # first three, compare the NULL 4th arg.  Neither body returns (exe
    # tail-jmp 0x7e9bb9 at 0x780c6d; ours abort()), so 'noreturn' ends
    # each run AT the call and run_case compares the terminations.
    m.add_stub({'name': 'CUtil::UtilAssert',
                'kind': 'code', 'addr': addrs['ua_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'noreturn': True,
                'arg_masks': [0, 0, 0, None],
                'default': {'ret': 0}})

    if side == 'orig':
        # Three SetRect(rect,0,0,0,0) through the unbound slot
        # ds:0x8474CC (c4d39b0 pattern): write_args stores the zeros
        # through the rect pointer so the exe side zeroes +0x7A/+0x8A/
        # +0x9A like ours' inline SetRect.
        m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': 0x8474CC,
                    'conv': 'cdecl', 'nargs': 5, 'pop': 0x14,
                    'action': 'write_args', 'ret': 1, 'inline_ok': True})

    return m


SETS = {
    'init': {'init': 0, 'demand': 1},
    'demand0': {'init': 0, 'demand': 0},
    'already': {'init': 1, 'demand': 1},
    'poison': {'init': 0, 'demand': 1, 'poison': 0xAA},
    # p1 runs the full body (1 control), p2 wFlags bit1 set -> skip arm;
    # outer loop counter ++i/jl exercised twice.
    'panels': {'init': 0, 'demand': 1, 'gpn': 2, 'gcn': 1,
               'wflags1': 0, 'wflags2': 2},
    # operator new -> NULL: pPanel early-out, no ctor/AddTail/GetControlNo.
    'newnull': {'init': 0, 'demand': 1, 'gpn': 1, 'gcn': 1,
                'wflags1': 0, 'newnull': 1},
    # GetControl -> NULL: assert-and-continue both sides, then
    # CreateControl(pPanel, NULL) -> NULL -> AddTail(m_lControls) skipped.
    'ctlnull': {'init': 0, 'demand': 1, 'gpn': 1, 'gcn': 1,
                'wflags1': 0, 'ctlnull': 1},
}
