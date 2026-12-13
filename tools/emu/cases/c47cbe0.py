"""emu case 0x47CBE0 CGameContainer::AddEffect (ours 0x53EFC0).

AddEffect(pEffect, list, noSave, immediateApply) is the container trap
handler: it dispatches on pEffect->m_effectID (DWORD at effect+0xC) --
KNOCK 0x7D / DETECTTRAPS 0x96 / CASTSPELL 0x92 / SUMMON 0x43 / default.
KNOCK gates on m_lockDifficulty == 100 (0x88C vs 0x64): locked ->
CBaldurMessage::DisplayTextRef on [gbc+0x4888] with the 0x84C960 strref
arg ((LONG)-1) and a plain delete; unlocked -> `and DWORD [m_dwFlags],
0xfffffffe` at 0x47CC1F, then the SHARED CMessageContainerStatus send
(inline fill at 0x47CF36..0x47CF76, vtable 0x848EF0, flags/det/act at
+0xC/+0x10/+0x12) through the chitin handler.  DETECTTRAPS gates:
m_trapActivated == 0 -> plain delete (0x47CC6D); m_trapDetected != 0 OR
m_trapDetectionDifficulty >= 100 OR flags bit8 clear -> the shared
drawPoly block (0x47CEB0); else the SetTrigger chain: local CAITrigger
ctor 0x420D10 on the stack, new(0x62) CMessageSetTrigger built INLINE
(inner ctor 0x420DC0 + operator= 0x466480, two vtables 0x847B40/0x847BB8),
AddMessage, m_trapDetected = 1 (0x47CD44), new(0x14) CMessageTriggerStatus
(vtable 0x848C3C), AddMessage, bTrapTriggered = 1 (0x47CDA7), then
sub_40CCA0 on &m_typeAI whose NULL return (0x47CDB5 je) skips the
sprite-matching block and lands on the three local CAIObjectType dtors
0x7FCC1A at 0x47CE6E.  The shared drawPoly block: m_drawPoly == 400 is
store-only, CBaldurMessage::m_bInMessageSetDrawPoly (byte at gbc+0x497E)
gates the new(0xE) CMessageSetDrawPoly send (ctor 0x47D7B0), and the
m_drawPoly = 400 store at 0x47CF24 runs on every path; then
bTrapTriggered != 1 -> plain delete (0x47CF2B jne 0x47D770), == 1 -> the
shared ContainerStatus send (confirming ours' break-fallthrough) and
delete.

Waivers (all listing-verified against /tmp/t97n/47cbe0*.asm):

 1. KNOWN-DIVERGENCE, same packing family as c4cd650 (and the exe side
    of this very case): ours sizeof(CMessageSetTrigger)=0x68 vs exe 0x62
    and ours sizeof(CAITrigger)=0x5C vs exe 0x56 (exe 2-byte struct
    packing / CResHelper CObject base family), so the full DETECTTRAPS
    set 'dt-full-chain' stays DIFF on the fresh SetTrigger block (size
    tail, bump-pointer divergence for the blocks allocated after it, and
    write order: exe builds the message INLINE at 0x47CCBA..0x47CD24
    while ours runs its real CMessageSetTrigger ctor).  CMessageTrigger
    Status 0x14 and CMessageSetDrawPoly 0xE match sizes on both sides,
    so every message-free or SetDrawPoly/ContainerStatus-only set must
    be EQUAL.  Do not make the full chain EQUAL by stepping around.
    Disposition mirrors the c4cd650 precedent (a346661b1): the case is
    committed with the KNOWN-DIFF set as the measured artifact and
    docs/evidence/47CBE0.md stays kind: read-only -- evidence.write_all
    converts only all-EQUAL cases, and the divergence is sanctioned to
    stay DIFF with waiver.

 2. CAITrigger ctor/copy pieces are stubbed plain BOTH sides (inline_ok),
    the c4cd650 stub set verbatim: exe local ctor 0x420D10, exe inner
    ctor 0x420DC0, exe trigger operator= 0x466480, ours local ctor
    ??0CAITrigger@@QAE@FABVCAIObjectType@@H@Z, ours inner ctor
    ??0CAITrigger@@QAE@FH@Z, ours copy ctor ??0CAITrigger@@QAE@ABV0@@Z,
    ours CAITrigger::operator= ??4CAITrigger@@QAEAAV0@ABV0@@Z (ours' real
    CMessageSetTrigger ctor embeds an operator= of its own).  Left real,
    ours' ctor runs CString copies and crashes.  With these stubbed both
    sides leave the local trigger and the message's embedded trigger
    ZEROED; the payload difference is inside waiver 1's known-DIFF block
    and no other set constructs a CAITrigger.

 3. sub_40CCA0 returns 0 on both sides (recorded, not inline_ok): the
    sprite-matching block behind it needs a live party sprite and is
    skipped deterministically by the exe's own `test edi,edi; je
    0x47CE6E`.  Ours' port documents the whole block as the trap-
    activator-animation HACK and never calls it, so the recorded call is
    one-sided -- acceptable only inside the already-waived DIFF set
    ('dt-full-chain').  The three 0x7FCC1A dtor calls at 0x47CE6E run on
    the subcca-NULL path with subcca stubbed to NULL, so the aiodtor
    stub (inline_ok) covers them; the no-op DETECTTRAPS gates
    (0x47CC7D/0x47CC8B/0x47CC98) jump around 0x47CE6E entirely, so
    message-free sets never hit a dtor stub on either side.

 4. The effect is a fake object: [eff+0] -> fake vtable whose slot 0 is
    ONE shared code stub at STUB_PAGE+0xD00 used by BOTH sides (the exe
    epilogue's `push 1; mov ecx,ebx; call *(%edx)` and ours' `delete
    pEffect` both go through the vtable; machine.py takes a code-stub
    'addr' verbatim).  Recorded, not inline_ok: every set deletes the
    effect exactly once and the call args match.

 5. Chitin trick (c4cd650 precedent): the chitin is placed per side as
    (BLK_LO+0x2000+0x4980) - handler_offset so BOTH AddMessage `this`
    pointers land on one address (exe inlines lea ecx,[gbc+0x4980];
    ours reads g_pBaldurChitin and takes &m_cMessageHandler at its own
    PDB offset).  The m_bInMessageSetDrawPoly flag byte sits at
    handler-2 on BOTH sides (exe 0x497E vs handler 0x4980; ours
    m_cBaldurMessage + m_bInMessageSetDrawPoly, i.e. handler-2 --
    asserted in _geo; the pack(2) CBaldurMessage fix moved ours' handler
    0x49D0 -> 0x49CC, so the flag byte sits at 0x49CA), so ONE plant at
    t1-2 serves both sides' drawPoly gate.  The exe's KNOCK DisplayText
    Ref `this` is [gbc]+0x4888 while ours is chitin+m_cBaldurMessage
    (0x48D4): the dispref stub masks arg 0 ('arg_masks': [0]).

 6. DisplayTextRef is stubbed recorded BOTH sides (knock-locked only):
    for real it derefs the live TLK, un-fixture-able.  exe 0x43E0E0 with
    7 stack args (strref (LONG)-1 from ds:0x84C960, 0x5A81, 0, 0xD7C8A0,
    m_id, m_id), ours ?DisplayTextRef@CBaldurMessage@@QAEHIIIIHHH@Z with
    the same transcription ((STRREF)-1, 0x5A81, 0, 0xD7C8A0, (LONG)-1,
    m_id, m_id).

 7. Arm coverage: CASTSPELL (op 0x92 -> 0x47CF7B arm) does a virtual
    GetAIType on `this` through [this] (`mov (%esi),%edx; call *0x10
    (%edx)`) which would need a fake this-vtable for that set only --
    not covered.  SUMMON (op 0x43 -> 0x47D1DC) needs the live
    CCreatureFile/CRes/area spawn chain -- un-fixture-able, no set.
    The exe else-arm gates `jne 0x47CF7B` (non-0x96) then `cmp $0x92;
    jne 0x47D1DC` then the SUMMON compare, so unknown opcodes share
    ours' `default: break` -> set 'other-opcode' covers it.  The
    'dt-in-messageset' set is the one that justifies fix 53f4dc7dd: pre
    -fix ours sent CMessageSetDrawPoly with the flag byte set, the exe
    gates it off.

 8. Dispatch constants parity, checked against the exe -- no plants:
    KNOCK 0x7D, DETECTTRAPS 0x96, CASTSPELL 0x92, SUMMON 0x43, the lock
    sentinel 0x64, the drawPoly sentinel 0x190, flags bit8 0x8, and the
    message size literals 0x62/0x14/0xE.

 9. EH frame: the exe prologue/epilogue push a SEH handler (0x80D50B)
    around fs:[0]; machine.py provides fs and nothing faults in the
    covered sets, so the frame never fires.
"""

import struct
from pathlib import Path

import layout

EXE_LOCK = 0x88C
EXE_FLAGS = 0x88E
EXE_DIFF = 0x892
EXE_ACT = 0x896
EXE_DET = 0x898
EXE_DP = 0x8D0
EXE_MID = 0x5C
EXE_HANDLER = 0x4980
EXE_FLAGBYTE = 0x497E
MID_V = 0x1234
STUB_PAGE = 0x61000000          # machine.STUB_PAGE
VT_EFF = STUB_PAGE + 0xC00
DELDTOR = STUB_PAGE + 0xD00

CASE = {
    'name': 'CGameContainer::AddEffect',
    'short': 'ContainerAddEffect',
    'exe': 0x47CBE0,
    'ours': ('map', '?AddEffect@CGameContainer@@UAEXPAVCGameEffect@@EHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameContainer',
    'this_size': 0x8D2,         # exe extent 0x8D0+2 (drawPoly WORD)
    'members': (),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'dispref_orig': 0x43E0E0,
        'dispref_ours': ('map',
                         '?DisplayTextRef@CBaldurMessage@@QAEHIIIIHHH@Z'),
        'trigctor_orig': 0x420D10,
        'trigctor_ours': ('map', '??0CAITrigger@@QAE@FABVCAIObjectType@@H@Z'),
        'triginner_orig': 0x420DC0,
        'triginner_ours': ('map', '??0CAITrigger@@QAE@FH@Z'),
        'trigcopy_orig': 0x466480,
        'trigcopy_ours': ('map', '??0CAITrigger@@QAE@ABV0@@Z'),
        'trigassign_ours': ('map', '??4CAITrigger@@QAEAAV0@ABV0@@Z'),
        'aiobjctor_orig': 0x40AE80,
        'aiobjctor_ours': ('map',
                           '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'subcca_orig': 0x40CCA0,
        'subcca_ours': ('map',
                        '?sub_40CCA0@CAIObjectType@@QBEPAVCGameObject@@'
                        'PAVCGameAIBase@@H@Z'),
        'aiodtor_orig': 0x7FCC1A,
        'aiodtor_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
        'trigdtor_ours': ('map', '??1CAITrigger@@QAE@XZ'),
        'addmsg_orig': 0x4F7500,
        'addmsg_ours': ('map',
                        '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

_GEO = {}


def _geo(side, pe):
    if side == 'orig':
        assert EXE_HANDLER - EXE_FLAGBYTE == 2
        return {'lock': EXE_LOCK, 'flags': EXE_FLAGS, 'diff': EXE_DIFF,
                'act': EXE_ACT, 'det': EXE_DET, 'dp': EXE_DP,
                'mid': EXE_MID, 'handler': EXE_HANDLER}
    pdb = Path(pe.path).with_suffix('.pdb')
    gc = layout.our_offsets(pdb, 'CGameContainer')
    ge = layout.our_offsets(pdb, 'CGameEffect')
    ch = layout.our_offsets(pdb, 'CBaldurChitin')
    bm = layout.our_offsets(pdb, 'CBaldurMessage')
    assert ge['m_effectID'] == (0xC, 4)
    assert gc['m_lockDifficulty'] == (0x87C, 2)
    assert gc['m_dwFlags'] == (0x880, 4)
    assert gc['m_trapDetectionDifficulty'] == (0x884, 2)
    assert gc['m_trapActivated'] == (0x888, 2)
    assert gc['m_trapDetected'] == (0x88A, 2)
    assert gc['m_drawPoly'] == (0x8C8, 2)
    assert gc['m_id'] == (0x60, 4)
    assert gc['m_typeAI'][0] == 0x24
    handler = ch['m_cMessageHandler'][0]
    # absolute pin (was 0x49D0 before the pack(2) CBaldurMessage fix
    # shrank sizeof 0xFC -> 0xF8); the geometric assert below is what
    # the chitin trick actually relies on
    assert handler == 0x49CC
    # the drawPoly flag byte sits at handler-2 on this side too, so the
    # shared plant at t1-2 lands on m_cBaldurMessage.m_bInMessageSetDrawPoly
    assert handler - ch['m_cBaldurMessage'][0] - \
        bm['m_bInMessageSetDrawPoly'][0] == 2
    return {'lock': gc['m_lockDifficulty'][0],
            'flags': gc['m_dwFlags'][0],
            'diff': gc['m_trapDetectionDifficulty'][0],
            'act': gc['m_trapActivated'][0],
            'det': gc['m_trapDetected'][0], 'dp': gc['m_drawPoly'][0],
            'mid': gc['m_id'][0], 'handler': handler}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    eff = blk_alloc(0x40)
    blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('eff', eff, 0x40, 'ref')])
    geo = _geo(side, pe)

    # container state + id (exe reads flags as a DWORD, the rest as WORDs)
    m.uc.mem_write(this + geo['lock'],
                   struct.pack('<H', inp.get('lock', 50)))
    m.uc.mem_write(this + geo['flags'],
                   struct.pack('<I', inp.get('flags', 0)))
    m.uc.mem_write(this + geo['diff'],
                   struct.pack('<H', inp.get('diff', 50)))
    m.uc.mem_write(this + geo['act'], struct.pack('<H', inp.get('act', 1)))
    m.uc.mem_write(this + geo['det'], struct.pack('<H', inp.get('det', 0)))
    m.uc.mem_write(this + geo['dp'], struct.pack('<H', inp.get('dp', 0)))
    m.uc.mem_write(this + geo['mid'], struct.pack('<I', MID_V))

    # fake effect: vtable slot 0 -> shared deleting-dtor stub (waiver 4);
    # the head dispatch reads the effect id DWORD at +0xC on both sides
    m.uc.mem_write(eff, struct.pack('<I', VT_EFF))
    m.uc.mem_write(eff + 0xC, struct.pack('<I', inp['op']))
    m.uc.mem_write(VT_EFF, struct.pack('<I', DELDTOR))
    m.add_stub({'name': 'CGameEffect::~CGameEffect(delete)', 'kind': 'code',
                'addr': DELDTOR, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0})

    # chitin trick (waiver 5): one shared AddMessage `this` address; the
    # drawPoly flag byte at t1-2 is shared too
    t1 = BLK_LO + 0x2000 + EXE_HANDLER
    chitin = t1 - geo['handler']
    assert BLK_LO <= chitin < BLK_LO + 0x8000, hex(chitin)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(t1 - 2, struct.pack('<B', inp.get('flag', 0)))

    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new', 'ret': 0,
                'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dl_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'plain', 'ret': 0,
                    'inline_ok': True})

    # DisplayTextRef (waiver 6): recorded both sides, this masked -- the
    # exe calls it on [gbc+0x4888], ours on chitin+m_cBaldurMessage
    m.add_stub({'name': 'CBaldurMessage::DisplayTextRef', 'kind': 'code',
                'addr': addrs['dispref_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28, 'action': 'plain', 'ret': 0,
                'arg_masks': [0]})

    # CAITrigger ctor/copy pieces, zero on both sides (waiver 2)
    for nm, key, nargs, pop, action in (
            ('CAITrigger::CAITrigger', 'trigctor', 3, 12, 'plain'),
            ('CAITrigger::CAITrigger(embedded)', 'triginner', 2, 8,
             'plain'),
            ('CAITrigger::operator=', 'trigcopy', 1, 4, 'assign_ecx'),
            ('CAITrigger::operator=(assign)', 'trigassign', 1, 4,
             'assign_ecx'),
            ('CAIObjectType::CAIObjectType', 'aiobjctor', 11, 44,
             'plain')):
        akey = key + '_' + side
        if akey not in addrs:
            continue        # side-extras guard (all keys exist on both sides)
        m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[akey],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': pop,
                    'action': action, 'ret': 'ecx', 'inline_ok': True})
    for nm, key in (('CAIObjectType::~CAIObjectType', 'aiodtor'),
                    ('CAITrigger::~CAITrigger', 'trigdtor')):
        if key + '_' + side in addrs:
            m.add_stub({'name': nm, 'kind': 'code',
                        'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                        'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0,
                        'inline_ok': True})

    # recorded calls: AddMessage always-counted, sub_40CCA0 scripted NULL
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': 'plain', 'ret': 0})
    m.add_stub({'name': 'CAIObjectType::sub_40CCA0', 'kind': 'code',
                'addr': addrs['subcca_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'rets': [0]})
    return m


SETS = {
    # unknown opcode: exe else-arm `jne 0x47CF7B` -> CASTSPELL/SUMMON
    # compares miss -> plain delete; ours' `default: break` shares it.
    'other-opcode': dict(op=0x33),
    # KNOCK with m_lockDifficulty == 100: DisplayTextRef on the chitin's
    # embedded CBaldurMessage, then plain delete (no ContainerStatus).
    'knock-locked': dict(op=0x7D, lock=100),
    # KNOCK unlocked: flags bit1 cleared, then the SHARED ContainerStatus
    # send through the handler, then delete.
    'knock-unlocked': dict(op=0x7D, lock=50),
    # trap not activated: first DETECTTRAPS gate -> plain delete only.
    'dt-not-activated': dict(op=0x96, act=0),
    # difficulty >= 100: routes to the shared drawPoly block with
    # det == 0 -> bTrapTriggered gate -> plain delete, no store.
    'dt-diff-100': dict(op=0x96, act=1, det=0, diff=100),
    # flags bit8 clear: same route -> plain delete.
    'dt-flag8-clear': dict(op=0x96, act=1, det=0, diff=50),
    # already detected, not yet drawn, flag byte clear: the shared
    # drawPoly block sends new(0xE) CMessageSetDrawPoly and stores 400,
    # then the bTrapTriggered gate -> plain delete.
    'dt-detected': dict(op=0x96, act=1, det=1, dp=0, flag=0),
    # already detected AND already drawn (0x190): store-only path, no
    # message.
    'dt-drawpoly-400': dict(op=0x96, act=1, det=1, dp=400),
    # already detected, in a message SetDrawPoly (flag byte at handler-2):
    # the chitin flag gate skips the SetDrawPoly message -> store only
    # (this set justifies fix 53f4dc7dd).
    'dt-in-messageset': dict(op=0x96, act=1, det=1, dp=0, flag=1),
    # full DETECTTRAPS chain: SetTrigger + TriggerStatus messages,
    # m_trapDetected = 1, sub_40CCA0 (NULL, exe-only), the three 0x7FCC1A
    # dtors, SetDrawPoly message, drawPoly = 0x190, then the shared
    # ContainerStatus send (KNOWN-DIFF, waiver 1).
    'dt-full-chain': dict(op=0x96, act=1, flags=8, det=0, diff=50,
                          dp=0, flag=0),
}
