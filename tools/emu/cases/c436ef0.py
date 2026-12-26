"""0x436EF0 CBaldurMessage::OnReformPartyAnnounce(nMsgFrom, pData, dwSize)
-> BOOLEAN.

The client-side reform-party announce receiver (survey row 35; ours
src/CMessage.cpp:7116, evidence docs/evidence/436EF0.md):

    CLIENT gate: [chitin+0x1032] != 0 AND [chitin+0x1033] != 1, else
        FALSE (exe inline byte tests at 0x436ef5/0x436eff; ours calls
        its real out-of-line accessors -- no stubs, c4352a0 rule).
    if (g_pChitin->pActiveEngine [+0x3C4, pinned both sides] != pWorld
        [bchitin+0x1C88, pinned]): SelectEngine(pWorld) -- the exe
        dispatches VIRTUALLY through the active engine's vtable slot
        +0x2C (call [eax+0x2c] at 0x436f21); ours does the same (its
        CBaldurEngine::SelectEngine is virtual, slot comment /* 002C
        */).  The vtable is fixture-planted: slot +0x2C = each side's
        own SelectEngine stub address, and the one other dereferenced
        slot +0xFC (CBaldurEngine::CheckEnableLeftPanel, ours' header
        comment /* 00FC */) = each side's own CheckEnableLeftPanel
        stub address -- every unplanted slot reads 0, so a slot drift
        fails LOUD, never silently.  Stub receiver = the active
        engine blob, arg = the world blob -- both planted equal, all
        comparable (no masks); which arms fire is per-set proof.
    m_bPausedBeforePickParty [world+0x152] = m_bPaused [world+0x13E]
        -- runs REAL both sides (exe zero-extends the byte into the
        dword at 0x436f26/0x436f2c; ours reads/writes BOOL members).
        m_bPaused is BOOL in ours' header too; its upper 3 planted
        bytes are 0, so the 4-byte writes are value-identical.
        Offsets pinned both sides: ours' static_asserts hold 0x152
        (CScreenWorld.h:276) and the live PDB assert holds 0x13E.
    CheckEnableLeftPanel() on pWorld -- exe calls it DIRECTLY
        (0x436f32 mov ecx,esi / 0x436f34 call 0x799ca0; the port
        originally spelled this callee CWarp::TimerSynchronousUpdate,
        the documented asm waiver on 436EF0 -- fixed in
        src/CMessage.cpp, ours now calls CheckEnableLeftPanel).
        STUBBED (not run real) so the recorded stream PROVES the call
        site on both sides -- the callee bodies are empty on both
        sides (exe 0x799CA0 is the ICF fold of the empty function,
        ours CBaldurEngine.cpp:899 is an empty body; 0x799CA0 has its
        own emu case already), so only the stubbed stream name can
        distinguish call/no-call.  ours' virtual dispatch runs through
        planted slot +0xFC.
    return TRUE (bails FALSE).  nMsgFrom/pData/dwSize never read
        either side.

No CString, no watched lanes.  The two empty callees are stubbed for
stream proof, not masked bodies.

Expected verdicts: all four sets EQUAL or EQUAL(state).
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
GUARD_OPEN = 0x1032      # [chitin] CNetwork::m_bConnectionEstablished
GUARD_HOST = 0x1033      # [chitin] CNetwork::m_bIsHost
PAE_REL = 0x3C4          # CChitin::pActiveEngine (static_assert-pinned)
WORLD_REL = 0x1C88       # CBaldurChitin::m_pEngineWorld
PAUSED_REL = 0x13E       # CScreenWorld::m_bPaused
PAUSED_BEFORE_REL = 0x152    # CScreenWorld::m_bPausedBeforePickParty
VT_SEL = 0x2C            # vtable slot: CBaldurEngine::SelectEngine
VT_CEL = 0xFC            # vtable slot: CBaldurEngine::CheckEnableLeftPanel

CASE = {
    'name': 'CBaldurMessage::OnReformPartyAnnounce',
    'short': 'OnReformPartyAnnounce',
    'exe': 0x436EF0,
    'ours': ('map', '?OnReformPartyAnnounce@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbchitin': 0x8CF6DC,
        'gbchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gsel': 0x427990,   # CBaldurEngine::SelectEngine (evidence 427990)
        'gsel_ours': ('map', '?SelectEngine@CBaldurEngine@@UAEXPAVCWarp@@@Z'),
        'cel': 0x799CA0,    # CBaldurEngine::CheckEnableLeftPanel
        'cel_ours': ('map', '?CheckEnableLeftPanel@CBaldurEngine@@UAEXXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    # offsets pinned both sides (assert ours live; drift loud)
    if side == 'ours':
        import layout
        net = layout.our_offsets(pdb, 'CNetwork')
        ch = layout.our_offsets(pdb, 'CChitin')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        sw = layout.our_offsets(pdb, 'CScreenWorld')
        net_rel = ch['cNetwork'][0]
        assert net_rel == 0x952
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST
        assert ch['pActiveEngine'][0] == PAE_REL
        assert bc['m_pEngineWorld'][0] == WORLD_REL
        assert sw['m_bPaused'][0] == PAUSED_REL
        assert sw['m_bPausedBeforePickParty'][0] == PAUSED_BEFORE_REL

    BLK_PTR[0] = BLK_LO
    # ONE chitin blob for BOTH globals (CBaldurChitin IS-A CChitin: one
    # runtime object, c436b60 pattern) sized to cover the guards
    # (+0x1032/+0x1033), the CChitin::pActiveEngine slot (+0x3C4 -- the
    # exe reads it through the BaldurChitin pointer at 0x436f0d) and
    # m_pEngineWorld (+0x1C88); then world/active for the pause copy and
    # the fake vtable (slot 0xFC)
    chitin = blk_alloc(0x1C90)
    world = blk_alloc(0x200)
    active = blk_alloc(0x200)    # pActiveEngine when != world
    vtable = blk_alloc(0x100)
    idblk = blk_alloc(4)
    msgblk = blk_alloc(4)
    dszblk = blk_alloc(4)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('nMsgFrom', idblk, 4, 'val'),
                 ('pData', msgblk, 4, 'val'),
                 ('dwSize', dszblk, 4, 'val')])

    # -- plants -------------------------------------------------------------
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['nmsgfrom']))
    m.set_arg('pData', 0, struct.pack('<I', msgblk))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['dwsize']))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    m.uc.mem_write(chitin + WORLD_REL, struct.pack('<I', world))
    # pActiveEngine: the world blob itself (already active) or a
    # separate engine blob, per set
    engine = world if inp['active_is_world'] else active
    m.uc.mem_write(chitin + PAE_REL, struct.pack('<I', engine))
    # the engine's fake vtable: the two slots either side dereferences;
    # every other slot stays 0 -> slot drift fails loud.  plant it in
    # BOTH the active engine and the world blob: the exe dereferences
    # only pActiveEngine (SelectEngine, virtual) -- its
    # CheckEnableLeftPanel call is DIRECT (0x436f32/0x436f34) -- but
    # ours dispatches CheckEnableLeftPanel virtually through pWorld
    # (call [eax+0xfc] at ours 0x689f89), which the exe folded away
    m.uc.mem_write(world + 0, struct.pack('<I', vtable))
    if engine != world:
        m.uc.mem_write(engine + 0, struct.pack('<I', vtable))
    m.uc.mem_write(vtable + VT_SEL, struct.pack('<I', a('gsel')))
    m.uc.mem_write(vtable + VT_CEL, struct.pack('<I', a('cel')))
    # m_bPaused BOOL: byte value, upper 3 bytes 0 (exe zero-extends the
    # byte; ours reads the BOOL -- identical 4-byte write either way)
    m.uc.mem_write(world + PAUSED_REL, struct.pack('<I', inp['paused']))

    # -- stubs --------------------------------------------------------------
    # SelectEngine(pWorld) on the active engine -- receiver + arg both
    # planted equal, fully comparable
    m.add_stub({'name': 'CBaldurEngine::SelectEngine', 'kind': 'code',
                'addr': a('gsel'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': 0}})
    # CheckEnableLeftPanel() on pWorld -- stubbed so the stream proves
    # the call site (bodies are empty both sides; 799CA0 has its own case)
    m.add_stub({'name': 'CBaldurEngine::CheckEnableLeftPanel',
                'kind': 'code', 'addr': a('cel'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


W = dict(open=1, host=0, nmsgfrom=1, dwsize=4, paused=1, active_is_world=0)

SETS = {
    # inactive -> SelectEngine, pause copy, CheckEnableLeftPanel, TRUE
    'select': dict(W),
    # world already active -> NO SelectEngine, still copy + CheckEnable
    'already-active': dict(W, active_is_world=1),
    # m_bPaused = 0 exercises the zero copy
    'paused-0': dict(W, paused=0, active_is_world=1),
    # session closed -> FALSE, nothing touched
    'closed': dict(W, open=0),
    # hosting -> FALSE (client-side receiver)
    'hosting': dict(W, host=1),
}
