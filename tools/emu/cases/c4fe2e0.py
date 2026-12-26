"""0x4FE2E0 CMessageEnterDialog::Run -- deny loop, sprite gate,
m_internalLoadedDialog.EnterDialog, ReleaseDeny; exe's multiplayer
prologue gate removed in ours per ADR 0002.

exe (annotated listing /tmp/t185/4FE2E0.txt): a PROLOGUE GATE first --
`mov eax,[0x8CF6D8]` (exe g_pChitin), `mov cl,[eax+0x1033]; test;
jne 0x4fe312`, else `mov eax,[eax+0x96e]; cmp [0x85E65C]; je 0x4fe312`,
else `mov ecx,[0x8CF6DC]; add ecx,0x4888; call 0x436C00` (thiscall, no
stack args).  0x436C00 is the multiplayer host-grant notify: ours omits
the whole gate per ADR 0002 (comment precedent CMessage.cpp:29302,
CInfGame.cpp:9581, CScreenWorld.cpp:4264 -- "name here (0x436C00).
Multiplayer is removed (ADR 0002)").  DELIBERATE DEVIATION: ours is
kept; the case shapes around it -- every set suppresses the gate
exe-side (byte [chitin+0x1033] = 1), and the dedicated 'gate-fires' set
opens it (byte = 0, provider dword [chitin+0x96e] = 1 != native
[0x85E65C] = 0) with an EXE-SIDE-ONLY inline_ok stub at 0x436C00
(c56fed0/c4fd830 precedent): the one-sided call is ignored by the call
compare, so that set proves the omission is the ONLY divergence -- all
other observables still match with the gate firing.

Then the deny loop -- GetDeny(m_targetId, THREAD_ASYNCH, &pObject,
INFINITE) on receiver game+0x372C ([0x8CF6DC] -> +0x1C54 -> +0x372C),
retried while the return equals the SHARED (0x851870) / DENIED
(0x851871) cells; any other non-SUCCESS status exits WITHOUT the
release.  On SUCCESS (rc == cell 0x85186C): vcall [vptr+4]
(GetObjectType) and `cmp al,0x31` -- the exe folds TYPE_SPRITE to the
immediate 49, ours loads its ?TYPE_SPRITE@CGameObject@@2EB cell (49
natively in both images -- no plant).  Hit: EnterDialog(m_entryNum,
pObject, field_10) on receiver [0x8CF6DC] -> +0x1C88 (m_pEngineWorld)
-> +0xEB0 (CScreenWorld::m_internalLoadedDialog); the exe zero-extends
field_10 cleanly (`xor ecx,ecx; mov cl,[esi+0x10]` 0x4fe37c) and
THREAD_ASYNCH too (`xor edx,edx; mov dl,[0x851873]`), so all args
compare raw.  Finally ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE)
on SUCCESS only.  ret (cdecl-clean, no stack args).

Constants are NOT planted -- both images hold them natively and they
agree: exe .rdata bytes 0x85186C/0x851870/0x851871/0x851873 =
SUCCESS 0 / SHARED 4 / DENIED 5 / THREAD_ASYNCH 0, ours'
?SUCCESS@/?SHARED@/?DENIED@/?THREAD_ASYNCH@CGameObjectArray@@2EB
declared 0/4/5/0 in CGameObjectArray.cpp; gate cmp static [0x85E65C] =
0 both-invisible (exe-only read, native 0).  (c4fe230 precedent:
native image reads of static consts.)

Fixture: fake sprite with a hand-built vtable (GetObjectType stub at
+0x4, ret compared; c4fa840 precedent); EnterDialog stubbed at the exe
image address 0x483EB0 vs ours' ?EnterDialog@CGameDialogSprite@
@QAEHIPAVCGameSprite@@H@Z (call count + raw args are the observables);
chitin seams -- ours' real GetObjectGame/GetObjectArray run natively
over [chitin + m_pObjectGame] = game + (0x372C - live m_cObjectArray)
so ours' GetDeny receiver matches the exe's, and the EnterDialog
receiver is matched by planting ours' m_pEngineWorld cell to
engine + (0xEB0 - live m_internalLoadedDialog) so both sides call
engine+0xEB0 (c4f9590 pad precedent); rets scripts drive the retry
loop.  The pobj block doubles as the chitin: exe cells 0x1033 / 0x96E
/ 0x1C54 / 0x1C88 coexist inside one allocation (exe's g_pChitin
0x8CF6D8 and g_pBaldurChitin 0x8CF6DC alias the same object upcast) --
keeps the pool under its 0x8000 assert.  m_sourceId is never read in
Run (wire format only) -- preseeded, state-stable.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CMessageEnterDialog::Run',
    'short': 'deny loop -> sprite gate -> EnterDialog on '
             'm_internalLoadedDialog -> ReleaseDeny; exe MP prologue '
             'gate omitted in ours (ADR 0002)',
    'exe': 0x4FE2E0,
    'ours': 'CMessageEnterDialog::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageEnterDialog',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_sourceId', 'm_entryNum', 'field_10'),
    'field_mapped': True,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ed_orig': 0x483EB0,
        'ed_ours': ('map',
                    '?EnterDialog@CGameDialogSprite@@QAEHIPAVCGameSprite'
                    '@@H@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # exe-only: g_pChitin cell the prologue gate dereferences
        'gpchitin_orig': 0x8CF6D8,
    },
    'strings': [],
    'returns': 'void',
    'sets': ['full-path', 'gate-fires-mp-omitted', 'non-sprite',
             'deny-miss', 'deny-retry', 'deny-denied', 'extreme-members'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    GTOT = STUB_PAGE + 0x100            # sprite vtable +0x04 GetObjectType

    this = blk_alloc(0x14)
    # The pobj block doubles as the chitin: the exe's g_pChitin
    # (0x8CF6D8, prologue gate) and g_pBaldurChitin (0x8CF6DC) alias the
    # same object upcast, so the gate cells 0x1033 / 0x96E and
    # m_pObjectGame 0x1C54 / m_pEngineWorld 0x1C88 live inside one
    # allocation -- keeps the pool under its 0x8000 assert.
    pobj = blk_alloc(0x1D00)            # covers exe cell 0x1C88 + 4
    sprvt = blk_alloc(0x10)             # sprite vtable (slot 1 GetObjectType)
    game = blk_alloc(0x10)              # fictive CInfGame (receiver only)
    engine = blk_alloc(0x10)            # fictive CScreenWorld (receiver only)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    off = ctx['off'][side]

    # Per-image layout seam (exe frozen; ours live from the PDB so a
    # main layout change can not rot the fixture).  c4f9590 precedent.
    EXE_ARRAY_OFF = 0x372C              # CInfGame m_cObjectArray
    EXE_GAME_IN_CHITIN = 0x1C54         # CBaldurChitin m_pObjectGame
    EXE_EW_IN_CHITIN = 0x1C88           # CBaldurChitin m_pEngineWorld
    EXE_DIALOG_IN_EW = 0xEB0            # CScreenWorld m_internalLoadedDialog
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ob = layout.our_offsets(pdb, 'CBaldurChitin')
        game_in_chitin = ob['m_pObjectGame'][0]
        ew_in_chitin = ob['m_pEngineWorld'][0]
        dialog_in_ew = (layout.our_offsets(pdb, 'CScreenWorld')
                        ['m_internalLoadedDialog'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        game_pad = EXE_ARRAY_OFF - array_off
        ew_pad = EXE_DIALOG_IN_EW - dialog_in_ew
    else:
        game_in_chitin = EXE_GAME_IN_CHITIN
        ew_in_chitin = EXE_EW_IN_CHITIN
        game_pad, ew_pad = 0, 0

    # Message blob = `this`: vt dummy, m_targetId +4, m_sourceId +8,
    # m_entryNum +0xC, field_10 +0x10 (byte).
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_targetId'], struct.pack('<I', inp['tid']))
    m.set_this(off['m_sourceId'], struct.pack('<I', inp['sid']))
    m.set_this(off['m_entryNum'], struct.pack('<I', inp['entry']))
    m.set_this(off['field_10'], struct.pack('<B', inp['f10']))

    # Fake sprite: vtable (GetObjectType stub at +0x4).
    m.uc.mem_write(pobj, struct.pack('<I', sprvt))
    m.uc.mem_write(sprvt + 0x04, struct.pack('<I', GTOT))

    # Chitin seams: [chitin cell] = pobj; m_pObjectGame -> the game
    # object placed so ours' GetDeny/ReleaseDeny receiver equals the
    # exe's game+0x372C; m_pEngineWorld -> the CScreenWorld placed so
    # ours' EnterDialog receiver equals the exe's engine+0xEB0.
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', pobj))
    m.uc.mem_write(pobj + game_in_chitin,
                   struct.pack('<I', game + game_pad))
    m.uc.mem_write(pobj + ew_in_chitin,
                   struct.pack('<I', engine + ew_pad))

    # Exe-only prologue gate: [0x8CF6D8] (g_pChitin) = the pobj block,
    # gate byte at +0x1033 and provider dword at +0x96E per set.  The
    # gate fires when the byte is 0 AND the provider != [0x85E65C]
    # (native 0).  'off' suppresses it (ADR 0002: ours has no gate);
    # 'fires' opens it for the dedicated deviation set -- the exe call
    # is absorbed by the exe-side inline_ok stub below.
    if side == 'orig':
        m.uc.mem_write(addrs['gpchitin_orig'], struct.pack('<I', pobj))
        if inp['gate'] == 'fires':
            m.uc.mem_write(pobj + 0x1033, bytes([0]))
            m.uc.mem_write(pobj + 0x96E, struct.pack('<I', 1))
        else:
            m.uc.mem_write(pobj + 0x1033, bytes([1]))

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['deny'] == 'miss':
        gd['default'] = {'ret': 2}
    else:
        gd['default'] = {'writes': [(2, [pobj])], 'ret': 0}
        if inp['deny'] == 'retry':
            gd['rets'] = [4, 4]
        elif inp['deny'] == 'denied':
            gd['rets'] = [4, 5]
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': GTOT, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': inp['otype']}})

    # CGameDialogSprite::EnterDialog(int nEntryNum, CGameSprite*,
    # int) -- 3 stack args, all pushed clean (field_10 and the sprite
    # pointer included), so raw compare; receiver is the matched
    # engine+0xEB0 seam.  Call count is a primary observable (1 iff
    # SUCCESS and GetObjectType == TYPE_SPRITE).
    m.add_stub({'name': 'CGameDialogSprite::EnterDialog', 'kind': 'code',
                'addr': addrs['ed_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})

    # Exe-only: the ADR-0002-removed multiplayer host-grant notify
    # (0x436C00 on [g_pBaldurChitin+0x4888]) -- inline_ok so the
    # one-sided exe call is ignored in the 'gate-fires' set and the
    # rest of that set still compares (c56fed0/c4fd830 precedent).
    if side == 'orig':
        m.add_stub({'name': 'MP host-grant notify (0x436C00, ADR 0002)',
                    'kind': 'code', 'addr': 0x436C00, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})

    return m


W = dict(tid=0x1234, sid=0x55667788, entry=0x51, f10=1, otype=0x31,
         deny='hit', gate='off')

SETS = {
    # Deny hit on first try, sprite object: EnterDialog(0x51, pobj, 1)
    # + ReleaseDeny; gate suppressed (byte [chitin+0x1033] = 1).
    'full-path': dict(W),
    # ADR-0002 deviation set: gate open (byte 0, provider 1 != native
    # [0x85E65C] 0) -- the exe fires the 0x436C00 host-grant notify
    # (inline_ok, one-sided, ignored) while ours omits the gate; every
    # COMPARED observable (deny loop, sprite gate, EnterDialog args,
    # release) still matches, proving the omission is the only
    # divergence.
    'gate-fires-mp-omitted': dict(W, gate='fires'),
    # GetObjectType != TYPE_SPRITE: straight to ReleaseDeny, zero
    # EnterDialog calls.
    'non-sprite': dict(W, otype=0x30),
    # GetDeny returns the miss status (2): single call, no release,
    # no EnterDialog.
    'deny-miss': dict(W, deny='miss'),
    # SHARED twice then SUCCESS: two loop rounds, then the full path.
    'deny-retry': dict(W, deny='retry'),
    # SHARED then DENIED then SUCCESS: both retry gates exercised.
    'deny-denied': dict(W, deny='denied'),
    # Extreme member widths: m_targetId / m_entryNum full dwords,
    # field_10 byte 0xFF -- raw arg compare across the wire.
    'extreme-members': dict(W, tid=0xFFFFFFFF, entry=0xFFFFFFFF, f10=0xFF),
}
