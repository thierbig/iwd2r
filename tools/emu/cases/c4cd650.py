"""emu case 0x4CD650 CGameTrigger::AddEffect (ours 0x617390).

AddEffect(pEffect, bCheckArea, nCheck1, nCheck2) is the trap-trigger
handler: it dispatches on pEffect->m_effectID (DWORD at effect+0xC) --
DETECTTRAPS 0x96 / CASTSPELL 0x92 / SUMMON 0x43 / default -> the shared
epilogue that virtually deletes the effect (`push 1; call *(%edx)` at
0x4ce15c, `ret $0x10`).  The DETECTTRAPS arm gates on this->m_trapActivated
(WORD, zero -> epilogue), flags bit8 0x100 (set -> epilogue), then
m_trapDetected non-zero or difficulty >= 100 or flags bit2 clear route to
the drawPoly arm; otherwise the main body runs: local CAITrigger + three
messages (CMessageSetTrigger 0x62/0x68, CMessageTriggerStatus 0x14,
later CMessageSetDrawPoly 0xE) through the chitin's message handler,
m_trapDetected = 1, the sprite-matching block behind sub_40CCA0 (here
always NULL), and the drawPoly arm stores 0x190 (400) into m_drawPoly.

Waivers (all listing-verified against /tmp/task97-nsb9f listings):

 1. The message struct sizes match the exe on this head: #246 part B
    packed CMessageSetTrigger 0x62 and CAITrigger 0x56; CMessageTriggerStatus
    is 0x14 and CMessageSetDrawPoly now packs to the exe's new(0xE) at
    0x4cd914.  The full DETECTTRAPS set 'full-detected-chain' is
    EQUAL(state,layout): final state and all recorded calls match,
    including the sub_40CCA0 receiver at this+0x20 (CGameObject::m_typeAI
    after the pack(2) layout).  The write-seq STILL differs on heap
    store order only, and that is MSVC2022 codegen, not state: the exe's
    VC6 inlined CMessage base ctor stores its vptr before the caller/
    target LONGs (0x4cd707/0x4cd70d/0x4cd710) where ours stores the vptr
    after them, and the exe's CMessageSetDrawPoly ctor 0x47d7b0 stores
    one vptr where ours stores the base then derived vptr.  The verdict
    stays EQUAL* (state and calls equal; write order is the layout lane),
    which is what trace_source measures.

 2. CAITrigger ctor/copy pieces are stubbed plain BOTH sides (inline_ok):
    exe local ctor 0x420d10, exe inner ctor 0x420dc0, exe trigger
    operator= 0x466480, ours local ctor
    ??0CAITrigger@@QAE@FABVCAIObjectType@@H@Z, ours inner ctor
    ??0CAITrigger@@QAE@FH@Z (called from ours' real CMessageSetTrigger
    ctor 0x66f3a0 via ILT 0x41d1b0 -> 0x4899b0 -- left real it ran its
    CString copies and crashed in ??4CString@@QAEAAV0@ABV0@@Z, hence the
    stub), ours copy ctor ??0CAITrigger@@QAE@ABV0@@Z and ours
    CAITrigger::operator= ??4CAITrigger@@QAEAAV0@ABV0@@Z (the SECOND call
    in ours' real SetTrigger ctor, ILT 0x41717f -> 0x489ad0 -- the exe
    inline-build uses its operator= 0x466480 while ours' ctor embeds one
    too, same assign_ecx treatment).  With these
    stubbed, both sides leave the local trigger and
    the message's embedded trigger ZEROED -- mirroring them for real
    would drag CString copies of static exe strings into the fixture
    with exe-side-only allocation sizes; the payload difference is
    inside waiver 1's known-DIFF block anyway, and the message-free
    sets never construct a CAITrigger at all.

 3. sub_40CCA0 returns 0 on both sides (recorded, not inline_ok): the
    sprite-matching block (CAIObjectType ctor 0x40ae80, virtual
    GetAIType through the returned object's vtable, seven inline
    compares, AutoPause) needs a live party sprite and is skipped
    deterministically by the exe's own `test edi,edi; je` at 0x4cd7ef.
    Un-fixture-able in a hermetic harness -- documented, not a finding.

 4. The effect is a fake object: [eff+0] -> fake vtable whose slot 0 is
    ONE shared code stub at STUB_PAGE+0xD00 used by BOTH sides (the exe
    epilogue's `push 1; mov ecx,ebx; call *(%edx)` and ours'
    `delete pEffect` both go through the vtable; machine.py takes a
    code-stub 'addr' verbatim, so the fake vtable slot can live on
    STUB_PAGE).  Recorded, not inline_ok: every set deletes the effect
    exactly once and the call args match.

 5. Chitin trick (c4c83f0 precedent): the chitin is placed per side as
    (BLK_LO+0x2000+0x4980) - handler_offset so BOTH AddMessage `this`
    pointers land on one address (exe inlines lea ecx,[chitin+0x4980];
    ours reads g_pBaldurChitin and takes &m_cMessageHandler at its own
    PDB offset).  The m_bInMessageSetDrawPoly flag byte sits at
    handler-2 on BOTH sides (exe 0x497E vs handler 0x4980; ours
    m_cBaldurMessage + sizeof(CBaldurMessage), i.e. handler-2 -- asserted
    in _geo; the pack(2) CBaldurMessage fix moved ours' handler
    0x49D0 -> 0x49CC, so the flag byte sits at 0x49CA), so ONE plant at
    t1-2 serves both sides' drawPoly gate.
    m_pObjectGame is NOT read in any covered set; no plant.

 6. Arm coverage: SUMMON (op 0x43 -> 0x4cdbda) needs the live
    CCreatureFile/CRes/area chain -- un-fixture-able, no set.  CASTSPELL
    (op 0x92 -> 0x4cd97x) does a virtual GetAIType on `this` through
    [this] (`mov (%esi),%edx; call *0x10(%edx)`) which would need a
    fake this-vtable for that set only -- not covered.  The exe's
    else-arm gates on `cmp $0x43; jne 0x4ce150`, so unknown opcodes
    share ours' `default: break` -> set 'other-opcode' covers it.

 7. Dispatch constants parity, checked against the exe -- no plants:
    DETECTTRAPS 0x96, CASTSPELL 0x92, SUMMON 0x43, the drawPoly
    sentinel 0x190, the difficulty gate 0x64, flags bit8 0x100 /
    bit2 0x8, and the message size literals 0x62/0x14/0xE.

 8. EH frame: the exe prologue/epilogue push a SEH handler (0x81414b)
    around fs:[0]; machine.py provides fs and nothing faults in the
    covered sets, so the frame never fires.
"""

import struct
from pathlib import Path

import layout

EXE_FLAGS = 0x5D6
EXE_DIFF = 0x60E
EXE_ACT = 0x612
EXE_DET = 0x614
EXE_DP = 0x626
EXE_MID = 0x5C
EXE_MTAI = 0x20
EXE_HANDLER = 0x4980
EXE_FLAGBYTE = 0x497E
MID_V = 0x1234
STUB_PAGE = 0x61000000          # machine.STUB_PAGE
VT_EFF = STUB_PAGE + 0xC00
DELDTOR = STUB_PAGE + 0xD00

CASE = {
    'name': 'CGameTrigger::AddEffect',
    'short': 'TriggerAddEffect',
    'exe': 0x4CD650,
    'ours': ('map', '?AddEffect@CGameTrigger@@UAEXPAVCGameEffect@@EHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameTrigger',
    'this_size': 0x628,         # exe extent 0x626+2 (drawPoly WORD)
    'members': (),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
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
        return {'flags': EXE_FLAGS, 'diff': EXE_DIFF, 'act': EXE_ACT,
                'det': EXE_DET, 'dp': EXE_DP, 'mid': EXE_MID,
                'handler': EXE_HANDLER}
    pdb = Path(pe.path).with_suffix('.pdb')
    tr = layout.our_offsets(pdb, 'CGameTrigger')
    ge = layout.our_offsets(pdb, 'CGameEffect')
    ch = layout.our_offsets(pdb, 'CBaldurChitin')
    bm = layout.our_offsets(pdb, 'CBaldurMessage')
    assert ge['m_effectID'] == (0xC, 4)
    assert tr['m_dwFlags'] == (EXE_FLAGS, 4)
    assert tr['m_trapDetectionDifficulty'][0] == EXE_DIFF
    assert tr['m_trapActivated'][0] == EXE_ACT
    assert tr['m_trapDetected'][0] == EXE_DET
    assert tr['m_drawPoly'][0] == EXE_DP
    assert tr['m_id'][0] == EXE_MID
    assert tr['m_typeAI'][0] == EXE_MTAI
    handler = ch['m_cMessageHandler'][0]
    # no absolute pin: the handler offset moves with layout (0x49D0 ->
    # 0x49CC after the pack(2) CBaldurMessage fix); only the geometric
    # assert below is what the chitin trick relies on
    # the drawPoly flag byte sits at handler-2 on this side too, so the
    # shared plant at t1-2 lands on m_cBaldurMessage.m_bInMessageSetDrawPoly
    assert handler - ch['m_cBaldurMessage'][0] - \
        bm['m_bInMessageSetDrawPoly'][0] == 2
    return {'flags': tr['m_dwFlags'][0],
            'diff': tr['m_trapDetectionDifficulty'][0],
            'act': tr['m_trapActivated'][0],
            'det': tr['m_trapDetected'][0], 'dp': tr['m_drawPoly'][0],
            'mid': tr['m_id'][0], 'handler': handler}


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

    # trigger state + id (exe reads flags as a DWORD, the rest as WORDs)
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
    # unknown opcode: exe else-arm `cmp $0x43; jne 0x4ce150` and ours'
    # `default: break` share the epilogue -> delete only.
    'other-opcode': dict(op=0x33),
    # trap not activated: first gate -> epilogue, delete only.
    'not-activated': dict(op=0x96, act=0),
    # flags bit8 (0x100) set: second gate -> epilogue.
    'flags-bit8': dict(op=0x96, act=1, flags=0x100),
    # already detected AND already drawn (0x190): drawPoly arm takes the
    # `cmp %di,[m_drawPoly]; je` store-only path, no message.
    'already-detected-drawn': dict(op=0x96, act=1, flags=0, det=1, dp=400),
    # already detected, in a message SetDrawPoly (flag byte at handler-2):
    # the chitin flag gate skips the SetDrawPoly message -> store only.
    'in-message-set': dict(op=0x96, act=1, flags=0, det=1, dp=0, flag=1),
    # difficulty >= 100 (0x64): routes to the drawPoly arm with det==0 ->
    # back to the epilogue, delete only.
    'difficulty-high': dict(op=0x96, act=1, flags=0, det=0, diff=100),
    # flags bit2 clear: last gate also routes to the drawPoly arm ->
    # det==0 -> epilogue.
    'flag2-clear': dict(op=0x96, act=1, flags=0, det=0, diff=50),
    # full DETECTTRAPS chain: SetTrigger + TriggerStatus messages,
    # trapDetected = 1, SetDrawPoly message, drawPoly = 0x190
    # (EQUAL(state,layout); waiver 1).
    'full-detected-chain': dict(op=0x96, act=1, flags=8, det=0, diff=50,
                                dp=0, flag=0),
}
