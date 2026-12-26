"""0x50F420 CMessageStartScroll::Run -- differential emu case.

exe (capstone 0x50F420-0x50F60B; frame sub esp,8 + ebx/ebp/esi/edi):

  0x50f428 eax=[this+0xC]; eax=[eax-8]       GetLength() inlined (CString
           header read at data-8; ours' compat GetLength inlines the
           same header read); `cmp eax,0 / jle 0x50f5e5` -- an empty
           name skips the whole area switch and falls straight to the
           tail StartScroll.
  0x50f43c-444  CString temp #1 built IN the by-value arg slot: `push
           ecx` reserves the slot, ecx=esp is `this`, ctor 0x7FC98F
           CString::CString(const CString&) gets &m_sAreaString.  VC6
           passes a CString BY VALUE by copy-constructing into the
           reserved slot (the ctor's ret 4 pops only its own argument;
           the callee GetArea then consumes the slot as arg 0 and pops
           it with its own ret 4).  ours' clang-cl shape differs
           (compat CString may be passed as the raw m_pchData without a
           ctor), so BOTH sides run the copy ctor inline_ok no-op and
           GetArea/LoadArea arg 0 is masked to 0 -- the pointer VALUE
           is not part of the contract; the seeded m_sAreaString
           member is what the sets vary.
  0x50f449-456  CBaldurChitin::GetObjectGame 0x40CB10, then
           CInfGame::GetArea 0x5B7510 (recv game) -> esi = pArea.
  0x50f45d pArea==0 falls into the CResRef/FindKey fallback; else
           0x50f515.
  miss arm: 0x50f465 CResRef ctor 0x78A970(&m_sAreaString) into a frame
           local (stack-local address, normalized); 0x50f487 FindKey
           0x78B410 recv = inline lea ecx,[chitin+0x78E]
           (CDimm::m_cKeyTable), args (&resref, 1010, TRUE).  Miss (0)
           -> 0x50f515 with pArea still 0; hit -> 0x50f494: CString
           temp #2 + slot, 0x50f4a8 GetObjectGame, 0x50f4b5 LoadArea
           0x5A24D0(name, 0xFF, FALSE, FALSE) -> esi; then the switch
           writes run UNCONDITIONALLY: [vis+0x24E]=0 m_bPicked,
           [vis+0x246]=[0x851878](-1) m_iPicked, [vis+0x252]=0
           m_nToolTip, where vis = the inline walk
           [[chitin+0x1C54]+0x37E2 + byte[game+0x37E0]*4].
  0x50f515  (GetArea hit or FindKey miss): 0x50f529 cmp pArea, vis --
           equal -> 0x50f5cc skipping the switch; else the same three
           reset writes on the OLD visible area.
  0x50f580  OnDeactivation 0x475330 (recv walked OLD visible);
  0x50f5a0  byte[game+0x37E0] = byte[pArea+0x1EC]  (m_visibleArea =
           pArea->m_id -- m_id is a BYTE on BOTH sides: ours'
           CGameArea::m_id is static_assert-commented at +0x1EC and
           resolved live from the PDB here);
  0x50f5c7  OnActivation 0x4750E0 (recv walked NEW visible).
  0x50f5cc  cmp esi,ebx -- ebx still holds the 0 from 0x50f432 -- so
           SetViewPosition fires only when pArea != NULL:
           0x50f5e0 CInfinity::SetViewPosition 0x5D11F0 recv = inline
           lea ecx,[pArea+0x4CC] (m_cInfinity, ours static_assert'd at
           0x4CC), args (m_src.x, m_src.y, 1 -- zoom is a BYTE param,
           masked 0xFF).
  0x50f5e5  tail: movzx cx,byte[this+0x20] (m_speed BYTE), CPoint
           m_dest by value (2 stack dwords x,y), recv = [chitin+0x1C88]
           m_pEngineWorld, call CScreenWorld::StartScroll 0x68C340.

Fixture: chitin/game/area blobs per side.  exe offsets are the frozen
constants above; ours' chitin offsets (m_pObjectGame/m_pEngineWorld)
and CGameArea members (m_id/m_bPicked/m_iPicked/m_nToolTip/m_cInfinity)
resolve live from the build PDB so layout moves self-heal
(c467a80 pattern).  GetObjectGame is inline_ok on both sides; the exe
calls it three times while ours (and vanilla elsewhere) inline the
[+0x1C54] walk.  GetVisibleArea / GetInfinity are ours-side inline_ok
stubs: ours may call them out-of-line where the exe inlines the walk
-- the switch arms script GetVisibleArea rets [OLD x5, NEW] /
[OLD x4, NEW] so ours' post-store OnActivation sees the new area
exactly like the exe's post-store walk; when ours inlines instead, the
stub simply never fires and the same seeded bytes feed the walk.

FINDKEY-MISS + NO VISIBLE AREA (set5): with pArea == 0 the FindKey-miss
arm falls into the switch where exe reads byte[pArea+0x1EC] =
byte[0x1EC] -- a latent NULL-area read BOTH images share (ours:
pArea->m_id on a NULL pArea, same UB).  set5 keeps the visible-table
entry 0 so the pArea==vis compare is 0==0 and neither machine executes
the NULL read: the case proves the shared control flow on the domain
where both are defined; it does not step around a difference.

Compared stub calls (both sides, same sequence expected per set):
GetArea, FindKey, LoadArea (set4), OnDeactivation, OnActivation,
SetViewPosition (pArea != NULL sets), StartScroll (every set).
ours' RelWithDebInfo build routes every out-of-line call through an
incremental-link ILT thunk (jmp to the real body), so ours-side stubs
fire one jmp after the call site; the stub ret replaces the real
body's.  Two fixture artifacts follow from stubbed ctor bodies and are
masked, not semantic differences: (1) GetArea/LoadArea's by-value
CString slot content (exe: ctor no-op leaves stack garbage; ours: same
via its 0x699571 slot push) -> masked 0; (2) FindKey's &CResRef arg --
the exe leas its frame local while ours reuses the CResRef ctor
stub's eax (ours 0x6995A4 `push eax` on the ctor return) -> masked 0.
CString copy ctor / CResRef ctor are inline_ok both sides (shape
parity only).  ours' CRT memcpy IAT stub (c4091b0 kit) is defensive:
ours' CResRef(const CString&) may inline to an IAT memcpy.  The
m_iPicked reset value comes from each image's own initialized
INVALID_INDEX global (exe [0x851878], ours
?INVALID_INDEX@CGameObjectArray@@2HB -- both -1 in .data, no seeding).

Returns 'void' (src/CMessage.h: virtual void Run()).
"""

import struct
from pathlib import Path

# exe constants (frozen binary); ours side resolves live from the PDB.
CHITIN_GAME_ORIG = 0x1C54    # [g_pBaldurChitin]+0x1C54 -> CInfGame*
CHITIN_EW_ORIG = 0x1C88      # -> CScreenWorld* (tail receiver)
GAME_VISIBLE_IDX = 0x37E0    # BYTE index; pointer table at +0x37E2
GAME_TABLE_ORIG = 0x37E2
AREA_ID_EXE = 0x1EC          # exe reads the id LOW BYTE at pArea+0x1EC
AREA_PICKED_ORIG = 0x246     # m_iPicked
AREA_BPICKED_ORIG = 0x24E    # m_bPicked
AREA_TOOLTIP_ORIG = 0x252    # m_nToolTip
AREA_INFINITY_ORIG = 0x4CC   # inline m_cInfinity (SetViewPosition recv)
THIS_SIZE = 0x24
AREA_SIZE = 0x520

GETOBJECTGAME_ORIG = 0x40CB10
GETAREA_ORIG = 0x5B7510
LOADAREA_ORIG = 0x5A24D0
FINDKEY_ORIG = 0x78B410
CSTRINGCOPY_ORIG = 0x7FC98F  # mfc42 CString::CString(const CString&) thunk
CRESREFCTOR_ORIG = 0x78A970  # CResRef::CResRef(const CString&)
ONDEACT_ORIG = 0x475330
ONACT_ORIG = 0x4750E0
SETVIEWPOS_ORIG = 0x5D11F0
STARTSCROLL_ORIG = 0x68C340

CASE = {
    'name': 'CMessageStartScroll::Run',
    'short': 'CMessageStartScroll::Run',
    'exe': 0x50F420,
    'ours': 'CMessageStartScroll::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageStartScroll',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_sAreaString', 'm_src', 'm_dest',
                'm_speed'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getarea_orig': GETAREA_ORIG,
              'getarea_ours': ('map',
                               '?GetArea@CInfGame@@QAEPAVCGameArea@@VCString@@@Z'),
              'loadarea_orig': LOADAREA_ORIG,
              'loadarea_ours': ('map',
                                '?LoadArea@CInfGame@@QAEPAVCGameArea@@VCString@@EEE@Z'),
              'findkey_orig': FINDKEY_ORIG,
              'findkey_ours': ('map',
                               '?FindKey@CDimmKeyTable@@QAEPAUCDimmKeyTableEntry@@ABVCResRef@@HH@Z'),
              'cstrcopy_orig': CSTRINGCOPY_ORIG,
              'cstrcopy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
              'resrefctor_orig': CRESREFCTOR_ORIG,
              'resrefctor_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
              'getobj_orig': GETOBJECTGAME_ORIG,
              'getobj_ours': ('map',
                              '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'getvis_ours': ('map',
                              '?GetVisibleArea@CInfGame@@QAEPAVCGameArea@@XZ'),
              'getinf_ours': ('map',
                              '?GetInfinity@CGameArea@@QAEPAVCInfinity@@XZ'),
              'ondeact_orig': ONDEACT_ORIG,
              'ondeact_ours': ('map', '?OnDeactivation@CGameArea@@QAEXXZ'),
              'onact_orig': ONACT_ORIG,
              'onact_ours': ('map', '?OnActivation@CGameArea@@QAEXXZ'),
              'setviewpos_orig': SETVIEWPOS_ORIG,
              'setviewpos_ours': ('map',
                                  '?SetViewPosition@CInfinity@@QAEHHHE@Z'),
              'startscroll_orig': STARTSCROLL_ORIG,
              'startscroll_ours': ('map',
                                   '?StartScroll@CScreenWorld@@QAEXVCPoint@@F@Z'),
              'mcpyiat_ours': ('import', 'memcpy')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        och = layout.our_offsets(pdb, 'CBaldurChitin')
        chitin_game = och['m_pObjectGame'][0]
        chitin_ew = och['m_pEngineWorld'][0]
        oa = layout.our_offsets(pdb, 'CGameArea')
        area_id = oa['m_id'][0]
        area_picked = oa['m_iPicked'][0]
        area_bpicked = oa['m_bPicked'][0]
        area_tooltip = oa['m_nToolTip'][0]
        area_inf = oa['m_cInfinity'][0]
    else:
        chitin_game, chitin_ew = CHITIN_GAME_ORIG, CHITIN_EW_ORIG
        area_id = AREA_ID_EXE
        area_picked = AREA_PICKED_ORIG
        area_bpicked = AREA_BPICKED_ORIG
        area_tooltip = AREA_TOOLTIP_ORIG
        area_inf = AREA_INFINITY_ORIG
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    chitin = blk_alloc(0x1D00)               # covers 0x78E/0x1C54/0x1C88
    game = blk_alloc(0x3900)                 # covers 0x37E0/0x37E2+4*idx
    vis = 0 if inp['visNull'] else blk_alloc(AREA_SIZE)
    parea = blk_alloc(AREA_SIZE)
    parea2 = blk_alloc(AREA_SIZE)
    pinf = blk_alloc(0x40)
    ewblob = blk_alloc(0x40)
    strblk = blk_alloc(0x40)
    strdata = strblk + 0x10
    name = inp['area']
    slen = len(name)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    m.set_this(off(ctx, side, 'm_targetId'), struct.pack('<i', inp['targetId']))
    m.set_this(off(ctx, side, 'm_sAreaString'), struct.pack('<I', strdata))
    m.set_this(off(ctx, side, 'm_src'), struct.pack('<ii', inp['srcx'],
                                                    inp['srcy']))
    m.set_this(off(ctx, side, 'm_dest'), struct.pack('<ii', inp['destx'],
                                                     inp['desty']))
    m.set_this(off(ctx, side, 'm_speed'), struct.pack('<B', inp['speed']))
    # VC6 CStringData header: nRefs=1, len (the GetLength gate reads
    # data-8), spare capacity.
    m.uc.mem_write(strdata - 12, struct.pack('<iii', 1, slen, slen + 0x40))
    m.uc.mem_write(strdata, name.encode('latin-1') + b'\0')
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game))
    m.uc.mem_write(chitin + chitin_ew, struct.pack('<I', ewblob))
    m.uc.mem_write(game + GAME_VISIBLE_IDX, bytes([0]))
    m.uc.mem_write(game + GAME_TABLE_ORIG, struct.pack('<I', vis))
    # exe re-walks the table by the NEW m_visibleArea id (pArea->m_id)
    # after the store to pick OnActivation's receiver -> seed entries
    # 0x22 (parea) / 0x33 (parea2) so that receiver is the new area,
    # matching ours' scripted GetVisibleArea ret
    m.uc.mem_write(game + GAME_TABLE_ORIG + 0x22 * 4,
                   struct.pack('<I', parea))
    m.uc.mem_write(game + GAME_TABLE_ORIG + 0x33 * 4,
                   struct.pack('<I', parea2))
    if vis:
        # poison the switch targets: only the real reset writes clear them
        m.uc.mem_write(vis + area_bpicked, struct.pack('<I', 0x77777777))
        m.uc.mem_write(vis + area_picked, struct.pack('<I', 0x88888888))
        m.uc.mem_write(vis + area_tooltip, struct.pack('<I', 0x99999999))
        m.uc.mem_write(vis + area_id, bytes([0x11]))
    for blob, ident in ((parea, 0x22), (parea2, 0x33)):
        m.uc.mem_write(blob + area_id, bytes([ident]))
        m.uc.mem_write(blob + area_inf, struct.pack('<I', pinf))

    def area_ret(v):
        return {'VIS': vis, 'PAREA': parea, 'PAREA2': parea2}.get(v, v)

    m.add_stub({'name': 'CInfGame::GetArea', 'kind': 'code',
                'addr': addrs['getarea_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': area_ret(inp['getareaRet'])},
                'arg_masks': [None, 0]})   # by-value CString slot garbage
    m.add_stub({'name': 'CDimmKeyTable::FindKey', 'kind': 'code',
                'addr': addrs['findkey_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'ret': inp['findRet']},
                # arg1 = &CResRef temp: the exe leas its frame local
                # (STACK*), ours reuses the CResRef ctor stub's eax
                # (0x6995A4 push eax) -> both are temp-slot artifacts,
                # never dereferenced by the stub.  Masked to 0.
                'arg_masks': [None, 0, None, None]})
    m.add_stub({'name': 'CInfGame::LoadArea', 'kind': 'code',
                'addr': addrs['loadarea_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'default': {'ret': area_ret(inp['loadRet'])},
                'arg_masks': [None, 0, 0xFF, 0xFF, 0xFF]})  # BYTE/E args
    m.add_stub({'name': 'CGameArea::OnDeactivation', 'kind': 'code',
                'addr': addrs['ondeact_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameArea::OnActivation', 'kind': 'code',
                'addr': addrs['onact_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CInfinity::SetViewPosition', 'kind': 'code',
                'addr': addrs['setviewpos_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, None, 0xFF]})   # BYTE zoom
    m.add_stub({'name': 'CScreenWorld::StartScroll', 'kind': 'code',
                'addr': addrs['startscroll_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, None, 0xFFFF]})  # SHORT speed
    # shape-parity stubs (dropped from the compared sequences).  The exe
    # calls GetObjectGame once and inlines the rest of the walks; ours
    # calls it for every access (0x69956B/0x6995BA/0x6995E2/...) and
    # feeds its return straight into the walk receivers and the
    # m_visibleArea store (0x69967C mov [eax+0x37e0],bl) -> real ret.
    for nm, key in (('CString::CString(const CString&)', 'cstrcopy'),
                    ('CResRef::CResRef(const CString&)', 'resrefctor')):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4,
                    'inline_ok': True, 'default': {'ret': 0}})
    m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                'addr': addrs['getobj_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': game}})
    if side == 'ours':
        # exe inlines the visible-area / infinity walks; ours may call
        # the accessors out-of-line.  Switch arms script the rets so the
        # post-store call sees the NEW area like the exe walk does.
        gvo = {'name': 'CInfGame::GetVisibleArea', 'kind': 'code',
               'addr': addrs['getvis_' + side], 'conv': 'thiscall',
               'nargs': 0, 'pop': 0, 'inline_ok': True,
               'default': {'ret': vis}}
        if inp['gvrets']:
            gvo['rets'] = [area_ret(t) for t in inp['gvrets']]
        m.add_stub(gvo)
        # GetInfinity's stub ret is what ours passes as the
        # SetViewPosition receiver; script it to &pArea->m_cInfinity so
        # the receiver compares at full value against the exe's inline
        # lea [pArea+0x4CC] (ours' m_cInfinity offset is static_assert'd
        # to 0x4CC and resolved live here).
        gio = {'name': 'CGameArea::GetInfinity', 'kind': 'code',
               'addr': addrs['getinf_' + side], 'conv': 'thiscall',
               'nargs': 0, 'pop': 0, 'inline_ok': True,
               'default': {'ret': pinf}}
        if inp['getinfRet']:
            gio['rets'] = [area_ret(inp['getinfRet']) + area_inf]
        m.add_stub(gio)
        # defensive: ours' CResRef(const CString&) may inline to a CRT
        # memcpy through the dynamic-CRT IAT (task-183 pattern).
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['mcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 12, 'action': 'copy',
                    'inline_ok': True, 'default': {'ret': 0}})
    return m


def off(ctx, side, name):
    return ctx['off'][side][name]


SETS = {
    # empty name: GetLength() == 0 -> tail StartScroll only
    'set1-empty': dict(targetId=0x1234, area='', srcx=100, srcy=200,
                       destx=300, desty=400, speed=30, getareaRet=0,
                       findRet=0, loadRet=0, visNull=False, gvrets=None,
                       getinfRet=None),
    # GetArea hits the CURRENT visible area: no switch, but
    # SetViewPosition still fires (pArea != NULL) + tail
    'set2-hit-same-area': dict(targetId=0x5678, area='AR1000', srcx=100,
                               srcy=200, destx=300, desty=400, speed=30,
                               getareaRet='VIS', findRet=0, loadRet=0,
                               visNull=False, gvrets=None,
                               getinfRet='VIS'),
    # GetArea hits a DIFFERENT area: reset writes + OnDeactivation +
    # m_visibleArea = 0x22 + OnActivation + SetViewPosition + tail;
    # negative/edge src/dest/speed values pin the arg widths
    'set3-hit-switch': dict(targetId=0x1234, area='AR2000', srcx=-3,
                            srcy=-7, destx=-1000000, desty=999999,
                            speed=0xFF, getareaRet='PAREA', findRet=0,
                            loadRet=0, visNull=False,
                            gvrets=['VIS'] * 5 + ['PAREA'],
                            getinfRet='PAREA'),
    # GetArea miss, FindKey hit -> LoadArea arms the unconditional
    # switch writes (id 0x33), then the same tail chain
    'set4-miss-findkey-hit-load': dict(targetId=0x9ABC, area='AR3000',
                                       srcx=0, srcy=0, destx=1, desty=-1,
                                       speed=0, getareaRet=0,
                                       findRet=0x4000, loadRet='PAREA2',
                                       visNull=False,
                                       gvrets=['VIS'] * 4 + ['PAREA2'],
                                       getinfRet='PAREA2'),
    # GetArea miss + FindKey miss with NO visible area (table entry 0):
    # pArea == vis == 0 skips the switch and the shared latent
    # NULL-area read; SetViewPosition skipped (pArea == 0); tail only
    'set5-miss-findkey-miss': dict(targetId=0x1234, area='AR4000',
                                   srcx=7, srcy=8, destx=9, desty=10,
                                   speed=64, getareaRet=0, findRet=0,
                                   loadRet=0, visNull=True, gvrets=None,
                                   getinfRet=None),
}
