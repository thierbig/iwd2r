"""0x427990 CBaldurEngine::SelectEngine(CWarp* pWarp) (ours
src/CBaldurEngine.cpp:522).  Listing 0x427990..0x427A60 (exe, end
verified): SEH frame; esi = [g_pBaldurChitin 0x8CF6DC]+0x3C4 (inline
GetActiveEngine, 0x4279AE); edi = ecx (the this, used only for the
base call); virtual GetManager [edx+0xCC] (0x4279BB) ->
CUIManager::ClearTooltip 0x4D4060 (0x4279C3); ecx = [0x8CF6DC]+0x1C50
(inline GetObjectCursor, 0x4279CD) -> CInfCursor::SetCursor(0, FALSE)
0x5972E0 (0x4279D7); CString sChatText("") via CString_Construct
0x7FCC88 on a stack temp ("" literal 0x8C5CF8, 0x4279E5) and
bInputCapture = FALSE (0x4279F4); if pActiveEngine (test esi,esi
0x4279EA -- dead: esi was already derefed for GetManager, a NULL
active engine faults there on both images) -> virtual
GetChatEditBoxStatus [edx+0x110](&sChatText, &bInputCapture)
(0x427A0C) and CancelEngine [edx+0x104] (0x427A16); then
CWarp::SelectEngine(pWarp) 0x7B5530 as a direct BASE call with the
this in ecx (0x427A23) and pWarp->SetChatEditBoxStatus(
&sChatText, bInputCapture) virtual [eax+0x114] (0x427A36); tail
CString_Destruct 0x7FCC1A + pop/ret 4.

Fixture shape (c424bd0 pocket rule): one fake chitin blk planted at
both images' g_pBaldurChitin static (exe 0x8CF6DC, ours map
?g_pBaldurChitin@@3PAVCBaldurChitin@@A) with +0x3C4 -> a fake engine
blk whose planted vtable carries the three per-side stub addresses
(slots 0xCC/0x104/0x110); a fake cursor blk; a fake manager blk
returned by GetManager; the warp arg cell value picks between two
fake warp blks, each with a planted vtable slot 0x114 -> the
SetChatEditBoxStatus stub.  Slot values are the exe's own
CBaldurEngine vtable entries (vanilla vtable 0x848270, slot 0x2C =
0x427990 verified; read +0xCC -> 0x427850 GetManager, +0x104 ->
0x78E730 CancelEngine, +0x110 -> 0x4282A0 GetChatEditBoxStatus, +0xE8
-> 0x71E750 SetChatEditBoxStatus -- the shared no-override entry,
also +0xE8 in every non-overriding screen vtable; 0x4282A0 sits in
the CBaldurEngine.cpp band 0x427xxx-0x428xxx).

ours' build routes seven calls through ILT thunks (0x403E3B
GetActiveEngine, 0x41E13C ClearTooltip, 0x40F1EB GetObjectCursor,
0x41D9AD SetCursor, 0x40C7FC CString_Construct, 0x414C3B
CWarp::SelectEngine, 0x420266 CString_Destruct) -- stubs hook the map
bodies, the thunk jmp lands in them.  Two helpers exist ONLY on ours'
side (exe inlines both derefs, 0x4279AE / 0x4279CD): GetActiveEngine
and GetObjectCursor are single-side inline_ok stubs; the false
branch of ours' dropped dead test never runs in emu (the fake engine
is non-NULL, and NULL faults identically at GetManager's deref).
ours' compiled body drops the exe's dead `test esi,esi` (0x4279EA)
outright -- deref-implies-nonnull UB exploitation at ours' 0x491ADA;
unobservable in any non-faulting run, no source change (ours' source
keeps the guard, matching the exe's source shape).

bInputCapture flow: the GetChatEditBoxStatus stub rets_writes 1 dword
through stack_args[1] (&bInputCapture, cap from the set), and the
SetChatEditBoxStatus stub's third raw arg (the BOOL value the body
pushes at 0x427A1C / ours 0x491B3F) carries it into the compared
calls lane -- per-set flip proves the out-param plumb.  &sChatText /
&bInputCapture stack pointers normalize to the STACK* token on both
sides, so they stay COMPARED lanes, as do the two store-less temp
writes the bodies make to their own locals.  Every call is compared
(same name/args both sides): gm(this=active engine), ct(this=manager),
sc(this=cursor, 0, 0), cbs(this, STACK*, STACK*), ce(this), ws(this
=the real this, pWarp), ses(this=pWarp, STACK*, cap).  Expected
verdicts: all three sets EQUAL.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurEngine::SelectEngine',
    'short': 'SelectEngine',
    'exe': 0x427990,
    'ours': ('map', '?SelectEngine@CBaldurEngine@@UAEXPAVCWarp@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurEngine',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gm': 0x427850,     # exe CBaldurEngine::GetManager (vtable 0xCC)
        'gm_ours': ('map', '?GetManager@CBaldurEngine@@UAEPAVCUIManager@@XZ'),
        'ct': 0x4D4060,     # exe CUIManager::ClearTooltip
        'ct_ours': ('map', '?ClearTooltip@CUIManager@@QAEXXZ'),
        'sc': 0x5972E0,     # exe CInfCursor::SetCursor
        'sc_ours': ('map', '?SetCursor@CInfCursor@@QAEXHE@Z'),
        'ga': 0x0,          # ours-only (exe inlines [eax+0x3C4] at 0x4279AE)
        'ga_ours': ('map',
                    '?GetActiveEngine@CBaldurChitin@@QAEPAVCBaldurEngine@@XZ'),
        'gc': 0x0,          # ours-only (exe inlines [eax+0x1C50] at 0x4279CD)
        'gc_ours': ('map',
                    '?GetObjectCursor@CBaldurChitin@@QAEPAVCInfCursor@@XZ'),
        'cbs': 0x4282A0,    # exe CBaldurEngine::GetChatEditBoxStatus
        'cbs_ours': ('map',
                     '?GetChatEditBoxStatus@CBaldurEngine@@UAEXAAVCString@@AAH@Z'),
        'ce': 0x78E730,     # exe CBaldurEngine::CancelEngine (vtable 0x104)
        'ce_ours': ('map', '?CancelEngine@CBaldurEngine@@UAEXXZ'),
        'ws': 0x7B5530,     # exe CWarp::SelectEngine (direct base call)
        'ws_ours': ('map', '?SelectEngine@CWarp@@UAEXPAV1@@Z'),
        'ses': 0x71E750,    # exe CBaldurEngine::SetChatEditBoxStatus
        'ses_ours': ('map',
                     '?SetChatEditBoxStatus@CBaldurEngine@@UAEXABVCString@@H@Z'),
        'chitin': 0x8CF6DC,  # exe g_pBaldurChitin static
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'strc': 0x7FCC88,   # exe CString_Construct ("" literal 0x8C5CF8)
        'strc_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'strd': 0x7FCC1A,   # exe CString_Destruct
        'strd_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    warp_cell = blk_alloc(4)
    chitin = blk_alloc(0x2000)
    engine = blk_alloc(0x100)
    vt_eng = blk_alloc(0x200)
    cursor = blk_alloc(0x100)
    mgr = blk_alloc(0x100)
    warp = blk_alloc(0x100)
    vt_warp = blk_alloc(0x200)
    warp2 = blk_alloc(0x100)
    vt_warp2 = blk_alloc(0x200)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('warp', warp_cell, 4, 'val')])
    m.set_arg('warp', 0, struct.pack('<I',
              warp if inp['warp'] == 0 else warp2))

    # -- plants ------------------------------------------------------------
    # g_pBaldurChitin -> fake chitin; chitin+0x3C4 -> fake engine whose
    # vtable carries gm/ce/cbs; warp/warp2 vtables carry ses.
    m.uc.mem_write(a('chitin'), struct.pack('<I', chitin))
    m.uc.mem_write(chitin + 0x3C4, struct.pack('<I', engine))
    m.uc.mem_write(chitin + 0x1C50, struct.pack('<I', cursor))
    m.uc.mem_write(engine, struct.pack('<I', vt_eng))
    m.uc.mem_write(vt_eng + 0xCC, struct.pack('<I', a('gm')))
    m.uc.mem_write(vt_eng + 0x104, struct.pack('<I', a('ce')))
    m.uc.mem_write(vt_eng + 0x110, struct.pack('<I', a('cbs')))
    m.uc.mem_write(warp, struct.pack('<I', vt_warp))
    m.uc.mem_write(vt_warp + 0x114, struct.pack('<I', a('ses')))
    m.uc.mem_write(warp2, struct.pack('<I', vt_warp2))
    m.uc.mem_write(vt_warp2 + 0x114, struct.pack('<I', a('ses')))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CBaldurEngine::GetManager', 'kind': 'code',
                'addr': a('gm'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': mgr}})
    m.add_stub({'name': 'CUIManager::ClearTooltip', 'kind': 'code',
                'addr': a('ct'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None]})
    m.add_stub({'name': 'CInfCursor::SetCursor', 'kind': 'code',
                'addr': a('sc'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None]})
    m.add_stub({'name': 'CBaldurChitin::GetActiveEngine', 'kind': 'code',
                'addr': a('ga'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'inline_ok': True,   # ours-only
                'default': {'ret': engine}})
    m.add_stub({'name': 'CBaldurChitin::GetObjectCursor', 'kind': 'code',
                'addr': a('gc'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'inline_ok': True,   # ours-only
                'default': {'ret': cursor}})
    m.add_stub({'name': 'CBaldurEngine::GetChatEditBoxStatus', 'kind': 'code',
                'addr': a('cbs'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'rets_writes': [[(1, [inp['cap']])]]})
    m.add_stub({'name': 'CBaldurEngine::CancelEngine', 'kind': 'code',
                'addr': a('ce'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None]})
    m.add_stub({'name': 'CWarp::SelectEngine', 'kind': 'code',
                'addr': a('ws'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None]})
    m.add_stub({'name': 'CBaldurEngine::SetChatEditBoxStatus', 'kind': 'code',
                'addr': a('ses'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None]})
    m.add_stub({'name': 'CString::CString(LPCSTR)', 'kind': 'code',
                'addr': a('strc'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('strd'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'inline_ok': True})
    return m


W = dict(cap=0, warp=0)

SETS = {
    'ok': dict(W),
    'cap1': dict(W, cap=1),
    'alt-warp': dict(W, warp=1),
}
