"""CASE 0x599700 CDungeonMaster::EngineDeactivated (ours
?EngineDeactivated@CDungeonMaster@@UAEXXZ, src/CDungeonMaster.cpp:36; vtable
slot 0018: when the DM engine deactivates, pause the world if a network
session is open AND hosted AND the service provider is not NULL:
  if (CChitin::byte_8FB950 && cNetwork.GetSessionOpen()==TRUE
      && cNetwork.GetSessionHosting()==TRUE
      && cNetwork.GetServiceProvider()!=CNetwork::SERV_PROV_NULL)
      g_pBaldurChitin->m_pEngineWorld->TogglePauseGame(0, 1, 0);

exe body 0x599700-0x599749 vs ours 0x4bd2a0-0x4bd303 -- same gate chain, two
compiler-traffic shape differences:

  byte gate      exe: mov al,[0x8fb950]; test / ours: cmp byte
                 [?byte_8FB950@CChitin@@2EA 0xed3d34],0   (same static both)
  getters        exe INLINES all three as reads at chitin+0x1032 (byte,
                 GetSessionOpen), +0x1033 (byte, GetSessionHosting), +0x96e
                 (dword, GetServiceProvider); ours CALLS the real getters
                 (ILTs 0x40eeb7/0x418b51/0x41d566 -> 0x6ad810/0x6ad7c0/
                 0x6ad730, each a one-instruction read of cNetwork+
                 0x6e0/0x6e1/0x1c with ecx = &cNetwork = chitin+0x952, i.e.
                 the SAME absolute offsets +0x1032/+0x1033/+0x96e -- getter
                 bodies listed).  One fake chitin feeds both sides, NO
                 getter stubs; ours' calls execute real code.
  SERV_PROV_NULL exe: cmp eax,[0x85e65c] (image data = 0) / ours: cmp eax,
                 [?SERV_PROV_NULL@CNetwork@@2HB 0xc63474] (image data = 0) --
                 real image reads both sides, no planting.
  TogglePause    exe: mov ecx,[0x8cf6dc]; mov ecx,[ecx+0x1c88]; push 0/push
                 ecx(1)/push 0; call 0x68dfd0 / ours: mov ecx,
                 [?g_pBaldurChitin@@3PAVCBaldurChitin@@A 0xecc284]; push 0/
                 push 1/push 0; mov ecx,[ecx+0x1c88]; call ILT 0x41e39e ->
                 ?TogglePauseGame@CScreenWorld@@QAEHDDH@Z 0x7c5780.  Same
                 args (0,1,0), m_pEngineWorld at +0x1C88 both sides (pinned
                 src/CBaldurChitin.h:176); stubbed as a compared pair at the
                 per-side targets (ours' ILT jmp lands on the stub).

Fixture: fake chitin blk (fields at +0x96e/+0x1032/+0x1033), fake
CBaldurChitin blk (+0x1C88 -> fake world blk = the tpg `this`), gate static
planted 0/1 per side.  this = CDungeonMaster blk (0x106) -- never read by the
body (globals only), so it normalizes equal.

Sets: ed-gate-off (byte gate 0, everything else armed) / ed-notopen /
ed-nothost / ed-servnull (provider == SERV_PROV_NULL) -- each stops at a
different je, NO calls -- and ed-fire (all pass -> tpg(this=world, 0,1,0)).
"""
import struct

CASE = {
    'name': 'CDungeonMaster::EngineDeactivated',
    'short': 'DmDeact',
    'exe': 0x599700,
    'ours': ('map', '?EngineDeactivated@CDungeonMaster@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CDungeonMaster',
    'this_size': 0x106,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'image': [],
    'extra': {
        'gate': 0x8FB950,
        'gate_ours': ('map', '?byte_8FB950@CChitin@@2EA'),
        'gpchitin': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gpbaldur': 0x8CF6DC,
        'gpbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'tpg': 0x68DFD0,
        'tpg_ours': ('map', '?TogglePauseGame@CScreenWorld@@QAEHDDH@Z'),
    },
}

ON = dict(gate=1, open=1, host=1, prov=3)
SETS = {
    'ed-gate-off': dict(ON, gate=0),
    'ed-notopen': dict(ON, open=0),
    'ed-nothost': dict(ON, host=0),
    'ed-servnull': dict(ON, prov=0),
    'ed-fire': dict(ON),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc, BLK_LO, BLK_PTR

    # per-SIDE cursor reset (c786E50 precedent): pins the tpg `this` (world
    # blk) at the same blk offset both sides -- run.py resets per SET only.
    BLK_PTR[0] = BLK_LO

    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x1100)
    baldur = blk_alloc(0x1D00)
    world = blk_alloc(0x10)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'thiscall', this, CASE['this_size'], [])
    m.uc.mem_write(a('gate'), pack('<B', inp['gate']))
    m.uc.mem_write(a('gpchitin'), pack('<I', chitin))
    m.uc.mem_write(a('gpbaldur'), pack('<I', baldur))
    m.uc.mem_write(chitin + 0x96E, pack('<I', inp['prov']))
    m.uc.mem_write(chitin + 0x1032, pack('<B', inp['open']))
    m.uc.mem_write(chitin + 0x1033, pack('<B', inp['host']))
    m.uc.mem_write(baldur + 0x1C88, pack('<I', world))
    m.add_stub({'name': 'tpg', 'kind': 'code',
                'addr': a('tpg'), 'conv': 'thiscall', 'nargs': 3, 'pop': 0xC,
                'rets': [1]})
    return m
