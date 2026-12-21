"""0x4839F0 CGameDialogSprite::StartDialog.

Differential check for the dialog-start handshake (thiscall, one
stack arg = CGameSprite*; exe 0x4839f0-0x483b0x, ebp frame, SEH,
ret 4; ours 0x548ea0 same shape):

  * prologue: g_pBaldurChitin->m_pEngineWorld->DisableKeyRepeat()
    (exe 0x698730 direct; ours ILT 0x40570e -> 0x7b8110) --
    compared; then m_nMusicThreadPriority (this+0x5e) =
    GetThreadPriority(g_pChitin->m_hMusicThread [chitin+0x38c]):
    exe calls the IAT slot 0x8472b4 (stdcall, callee cleans 4),
    ours calls its own cdecl wrapper
    ?GetThreadPriority@@YAHPAX@Z (caller's add esp,4 cleans) --
    per-side stub shapes.
  * ini gate: GetPrivateProfileIntA("Program Options",
    "Volume Music", 0, g_pChitin->GetIniFileName()).  The filename
    comes from the CChitin VTABLE SLOT 0xa0 virtual on BOTH sides
    (exe call [eax+0xa0] at 0x483a3c; ours same at 0x548ef9) --
    hooked through a fake chitin vtable whose 64 slots all point at
    one STUB_PAGE trampoline.  The two string literals are each
    image's own .rdata (masked), the third arg is 0 on both.  When
    the ret is nonzero: m_bMusicThreadPriorityChanged (this+0x5a) =
    SetThreadPriority(m_hMusicThread, 15) (exe IAT 0x8472f8 stdcall
    / ours cdecl wrapper ?SetThreadPriority@@YAHPAXH@Z).
  * loop over m_dialogEntriesOrdered (embedded CTypedPtrArray head
    at this+0x1c; both sides' code reads m_pData +0x20 / m_nSize
    +0x24 ABSOLUTELY): entry NULL guard, then
    m_startCondition.Hold(triggerList, pSprite) (receiver entry+0x18;
    exe 0x404150 / ours ?Hold@CAICondition@@QAEEAAV?$CTypedPtrList@
    VCPtrList@@PAVCAITrigger@@@@PAVCGameAIBase@@@Z; thiscall 2 stack
    args, BYTE ret) decides.  The trigger-list temp is stack-only on
    both sides -- exe calls its ctor 0x40fa90 + CObList_Destruct
    0x7fb298, ours fully inlines the construction and teardown --
    and stays empty (Hold is stubbed, nothing appends), so those run
    real and symmetric, unstubbed.
  * held path: exe INLINES GetObjectGame ([baldur+0x1c54]),
    GetMessageHandler (baldur+0x4980) and GetId ([sprite+0x5c]);
    ours calls all three out-of-line -- ours-only inline_ok stubs
    converge the call streams.  GetProtagonist runs on BOTH sides
    (exe 0x5bfc40 / ours 0x639780), result discarded by both.
    operator new(0x12) (exe 0x7fc95b cdecl / ours ??2@YAPAXI@Z,
    same 0x12 pushed) yields the shared message block;
    CMessageEnterDialog gets: exe fills inline ([0]=vtable,
    caller=target=sprite m_id at +4/+8, m_dialogIndex (entry+0x3c)
    at +0xc, TRUE at +0x10) with the exe's operator-new NULL guard;
    ours runs its real ctor ??0CMessageEnterDialog@@QAE@IEHH@Z --
    same offsets, same values, different write ORDER.
    AddMessage(msg, FALSE) (exe 0x4f7500 / ours
    ?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z): the handler
    receiver is exe's inline baldur+0x4980 vs ours' live
    m_cMessageHandler at baldur+0x49a4 (PDB) -- a CBaldurChitin
    subobject-offset divergence outside this row's contract (the
    fn writes nothing there), so the receiver is masked; the
    message pointer and the FALSE flag compare.
    Then field_54 (this+0x54) = 1 BEFORE field_56 = ""
    (CString::operator=(PCSTR), exe 0x7fcd57 / ours
    ??4CString@@QAEAAV0@PBD@Z): the source literal is each image's
    own "" (masked); the stub stores the shared empty-CString block
    at this+0x56 via store_this, so both final states hold the same
    pointer.  return TRUE.
  * no entry held (or count 0): return FALSE after the loop.

MEASURED (oracle emu, 2026-12-20): see docs/evidence/4839F0.md.

Waivers:
- Verdicts land EQUAL(state) on the held sets BY DESIGN: the held
  path's message block write ORDER differs (exe inline fills vs
  ours real ctor init, which double-stores the vptr through the
  base-ctor chain) -- the Task 124 compiler-lowering precedent;
  every final state, ret and compared stub stream matches, and
  count0/no_hold land full EQUAL.
- The AddMessage receiver is masked (exe baldur+0x4980 vs ours
  live baldur+0x49a4 m_cMessageHandler): no writes, and the
  CBaldurChitin subobject offset is not this fn's contract.

SET COVERAGE: 'count0' (loop skipped, FALSE); 'hold_first' (volume 0
-- gate off, no SetThreadPriority, message path TRUE, m_id reaches
caller+target); 'hold_second' (first Hold FALSE, gate ON --
SetThreadPriority runs, the SECOND entry's m_dialogIndex reaches the
message); 'null_entry' (slot 0 skipped by the NULL guard, second
held); 'no_hold' (both FALSE -- gate ran, ret 0); 'gate_prio0'
(SetThreadPriority stub returns 0, proving +0x5a stores the API ret
not a hardcoded 1, and the varied GetThreadPriority rets across sets
prove the +0x5e store).  Hold rets drive the branch (the fixture
FLIP: hold_second flips entry 1 from TRUE to FALSE vs hold_first's
shape); GetPrivateProfileIntA rets drive the gate.
CHECK REACH: held sets show one Hold call per non-NULL entry, one
new/GetId-pair/AddMessage/CString-assign sequence per held set, and
the AddMessage arg carries the shared message block address.
"""
import struct
from pathlib import Path

import layout

pack = struct.pack

VT_BASE = 0x900  # fake chitin vtable trampoline slot (STUB_PAGE + this)

CASE = {
    'name': 'CGameDialogSprite::StartDialog',
    'short': 'c4839f0',
    'exe': 0x4839F0,
    'ours': ('map', '?StartDialog@CGameDialogSprite@@QAEHPAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameDialogSprite',
    'this_size': 0x62,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'diskey_orig': 0x698730,
        'diskey_ours': ('map', '?DisableKeyRepeat@CScreenWorld@@QAEXXZ'),
        'gettprio_orig': 0x8472B4,
        'gettprio_ours': ('map', '?GetThreadPriority@@YAHPAX@Z'),
        'getppint_orig': 0x847310,
        'getppint_ours': ('map', '?GetPrivateProfileIntA@@YAIPBD0H0@Z'),
        'settprio_orig': 0x8472F8,
        'settprio_ours': ('map', '?SetThreadPriority@@YAHPAXH@Z'),
        'hold_orig': 0x404150,
        'hold_ours': ('map', '?Hold@CAICondition@@QAEEAAV?$CTypedPtrList'
                             '@VCPtrList@@PAVCAITrigger@@@@PAVCGameAIBase@@@Z'),
        'getprot_orig': 0x5BFC40,
        'getprot_ours': ('map', '?GetProtagonist@CInfGame@@QAEHXZ'),
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'gobjgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gmsghandler_ours': ('map', '?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ'),
        'getid_ours': ('map', '?GetId@CGameObject@@QAEHXZ'),
        'addmsg_orig': 0x4F7500,
        'addmsg_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'csassign_orig': 0x7FCD57,
        'csassign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
    },
    'returns': 'void',
}

SETS = {
    # count 0: loop never runs, ret FALSE after prologue.
    'count0': dict(n=0, hold=[], gpi=0, stp=1, tpr=73, didx=[], nulls=()),
    # one entry, held; music volume 0 -> no SetThreadPriority.
    'hold_first': dict(n=1, hold=[1], gpi=0, stp=1, tpr=-2, didx=[0x101], nulls=()),
    # two entries: first Hold FALSE, gate ON, second held -- its
    # m_dialogIndex must reach the message.
    'hold_second': dict(n=2, hold=[0, 1], gpi=15, stp=1, tpr=7,
                        didx=[0x101, 0x202], nulls=()),
    # NULL slot first: guard skips it, second held.
    'null_entry': dict(n=2, hold=[1], gpi=0, stp=1, tpr=-15,
                       didx=[0x101, 0x303], nulls=(0,)),
    # both FALSE: gate ran, loop walks all, ret 0.
    'no_hold': dict(n=2, hold=[0, 0], gpi=15, stp=1, tpr=73,
                    didx=[0x101, 0x202], nulls=()),
    # gate on but SetThreadPriority returns 0: +0x5a must hold 0.
    'gate_prio0': dict(n=1, hold=[1], gpi=15, stp=0, tpr=1,
                       didx=[0x405], nulls=()),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, STUB_PAGE, blk_alloc

    BLK_PTR[0] = BLK_LO

    E = side == 'orig'
    pdb = Path(ctx['pdb'])

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    spr = blk_alloc(0x80)
    n = inp['n']
    arr = blk_alloc(4 * max(1, n)) if n else 0
    chitin = blk_alloc(0x1000)
    baldur = blk_alloc(0x5000)
    cinf = blk_alloc(0x40)
    ewb = blk_alloc(0x40)
    emptystr = blk_alloc(0x10)
    inistr = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pSprite', spr, 4, 'ref')])

    if E:
        # exe listing pins (annotate 0x4839f0): m_hMusicThread 0x38c,
        # m_pEngineWorld 0x1c88, m_pObjectGame 0x1c54, ordered-array
        # head 0x1c, field_54/56/5a/5e, CGameObject::m_id 0x5c,
        # entry m_startCondition 0x18 / m_dialogIndex 0x3c,
        # m_cMessageHandler subobject 0x4980.
        o = {'hmt': 0x38C, 'ew': 0x1C88, 'og': 0x1C54, 'head2': 0x1C,
             'f54': 0x54, 'f56': 0x56, 'f5a': 0x5A, 'f5e': 0x5E,
             'id': 0x5C, 'sc': 0x18, 'di': 0x3C, 'handler': 0x4980}
    else:
        eo = layout.our_offsets(pdb, 'CGameDialogSprite')
        cb = layout.our_offsets(pdb, 'CBaldurChitin')
        ch = layout.our_offsets(pdb, 'CChitin')
        o = {
            'hmt': ch['m_hMusicThread'][0],
            'ew': cb['m_pEngineWorld'][0],
            'og': cb['m_pObjectGame'][0],
            'head2': eo['m_dialogEntriesOrdered'][0],
            'f54': eo['field_54'][0],
            'f56': eo['field_56'][0],
            'f5a': eo['m_bMusicThreadPriorityChanged'][0],
            'f5e': eo['m_nMusicThreadPriority'][0],
            'id': layout.our_offsets(pdb, 'CGameObject')['m_id'][0],
            'sc': layout.nested_offset(pdb, 'CGameDialogEntry',
                                       ('m_startCondition',)),
            'di': layout.nested_offset(pdb, 'CGameDialogEntry',
                                       ('m_dialogIndex',)),
            'handler': cb['m_cMessageHandler'][0],
        }

    # 0x77 pre-fill so every claimed store visibly lands on nonzero.
    m.uc.mem_write(this, b'\x77' * size)
    m.uc.mem_write(this + o['head2'] + 4, pack('<I', arr))
    m.uc.mem_write(this + o['head2'] + 8, pack('<I', n))
    m.uc.mem_write(this + o['head2'] + 0xC, pack('<I', max(1, n)))

    spriteid = inp.get('id', 0x1234)
    m.uc.mem_write(spr + o['id'], pack('<I', spriteid))

    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['gbaldur_' + side], pack('<I', baldur))
    m.uc.mem_write(chitin + o['hmt'], pack('<I', 0x4321))
    m.uc.mem_write(baldur + o['ew'], pack('<I', ewb))
    m.uc.mem_write(baldur + o['og'], pack('<I', cinf))

    # fake CChitin vtable: all 64 slots -> one STUB_PAGE trampoline,
    # so the GetIniFileName virtual (slot 0xa0 per side) dispatches
    # into the hook regardless of per-side slot layout.
    chvt = blk_alloc(0x100)
    for i in range(0, 0x100, 4):
        m.uc.mem_write(chvt + i, pack('<I', STUB_PAGE + VT_BASE))
    m.uc.mem_write(chitin, pack('<I', chvt))
    m.uc.mem_write(inistr, b'C:\\music.ini\x00')

    entries = []
    for i in range(n):
        eb = blk_alloc(0x80)
        m.uc.mem_write(eb + o['di'], pack('<I', inp['didx'][i]))
        entries.append(eb)
    for i, eb in enumerate(entries):
        if i in inp['nulls']:
            continue
        m.uc.mem_write(arr + 4 * i, pack('<I', eb))

    chitin_vt = STUB_PAGE + VT_BASE
    holdrets = list(inp['hold'])

    stubs = [
        {'name': 'CScreenWorld::DisableKeyRepeat', 'kind': 'code',
         'addr': addrs['diskey_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [None],
         'default': {'ret': 0}},
        # exe stdcall (callee cleans 4) / ours cdecl wrapper.
        {'name': 'GetThreadPriority', 'kind': 'iat' if E else 'code',
         'addr': addrs['gettprio_' + side],
         'conv': 'stdcall' if E else 'cdecl',
         'nargs': 1, 'pop': 4 if E else 0, 'arg_masks': [None],
         'default': {'ret': inp['tpr']}},
        # literals are per-image .rdata (masked); arg 2 (0) compared.
        {'name': 'GetPrivateProfileIntA', 'kind': 'iat' if E else 'code',
         'addr': addrs['getppint_' + side],
         'conv': 'stdcall' if E else 'cdecl',
         'nargs': 4, 'pop': 16 if E else 0,
         'arg_masks': [0, 0, None, 0],
         'default': {'ret': inp['gpi']}},
        {'name': 'SetThreadPriority', 'kind': 'iat' if E else 'code',
         'addr': addrs['settprio_' + side],
         'conv': 'stdcall' if E else 'cdecl',
         'nargs': 2, 'pop': 8 if E else 0, 'arg_masks': [None, None],
         'default': {'ret': inp['stp']}},
        # the branch driver: one call per non-NULL entry, rets in
        # order (fixture FLIP).
        {'name': 'CAICondition::Hold', 'kind': 'code',
         'addr': addrs['hold_' + side], 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'arg_masks': [None, 0, None],
         'default': {'ret': 0}, 'rets': holdrets or None},
        # runs on both sides, result discarded by both.
        {'name': 'CInfGame::GetProtagonist', 'kind': 'code',
         'addr': addrs['getprot_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [None],
         'default': {'ret': 0}},
        # operator new(0x12), cdecl, same size pushed both sides;
        # bump_new zero-fills the block on the scratch heap so the
        # message-construction writes land in the 'heap' region and
        # vptr_norm normalizes the per-image vtable fill.
        {'name': 'operator new', 'kind': 'code',
         'addr': addrs['opnew_' + side], 'conv': 'cdecl',
         'nargs': 1, 'pop': 0, 'arg_masks': [None],
         'action': 'bump_new'},
        # receivers differ: exe inline baldur+0x4980 vs ours live
        # m_cMessageHandler 0x49a4 -- masked (AddMessage writes
        # nothing; the CBaldurChitin subobject offset is not this
        # row's contract).  The message arg IS compared.
        {'name': 'CMessageHandler::AddMessage', 'kind': 'code',
         'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'arg_masks': [0, None],
         'default': {'ret': 0}},
        # field_56 = "": per-image literal (masked); the receiver ECX
        # is ALREADY &field_56 (both sides lea ecx,[reg+0x56]), so
        # the store offset is 0 -- the shared empty-CString block
        # lands in the receiver and the final state really carries it.
        {'name': 'CString::operator=(PCSTR)', 'kind': 'code',
         'addr': addrs['csassign_' + side], 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
         'action': 'store_this',
         'stores': [(0, 4, emptystr)],
         'ret': 0, 'default': {'ret': 0}},
        # the GetIniFileName virtual, through the fake vtable.
        {'name': 'CChitin::GetIniFileName', 'kind': 'code',
         'addr': chitin_vt, 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [None],
         'default': {'ret': inistr}},
    ]

    if not E:
        # exe inlines all three; ours-only, so call streams converge.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gobjgame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': cinf}, 'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetMessageHandler',
                    'kind': 'code', 'addr': addrs['gmsghandler_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None],
                    'default': {'ret': baldur + o['handler']},
                    'inline_ok': True})
        m.add_stub({'name': 'CGameObject::GetId', 'kind': 'code',
                    'addr': addrs['getid_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': spriteid}, 'inline_ok': True})

    for s in stubs:
        if s.get('rets') is None:
            s.pop('rets', None)
        m.add_stub(s)
    return m
