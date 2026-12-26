"""0x503150 CMessagePartyGold::Run -- differential emu case.

exe (docs/evidence/503150.md + disasm): if this+0x10 /*m_bAdjustment*/
== 1 (cmp al,1 at 0x50315B) and this+0x11 /*m_bFeedback*/ != 0
(test al at 0x503162), read the inlined session flags off the chitin
global -- [g_pChitin(0x8CF6D8)+0x1032] == 0 means session closed and
[g_pChitin+0x1033] != 1 means not hosting -- and on
(!open || hosting) call CInfGame::FeedBack at 0x503198 (direct call
0x5C2630) with (feedBackId, m_gold, TRUE); feedBackId is read LIVE
from the static word [0x8518BE] (mov cx at 0x503189), i.e. exe's
CInfGame::FEEDBACK_GOLD.  Then the gold store: m_gold >= 0 ->
[game+0x4238] += m_gold, m_gold < 0 -> if (uint)-m_gold > [game+0x4238]
(cmp/jbe at 0x5031BB -- unsigned, strict >) clamp to 0 else +=; and
m_bAdjustment != 1 -> plain [game+0x4238] = m_gold (0x5031DC).  game
is [baldur(0x8CF6DC)+0x1C54] inlined; 0x4238 is CInfGame::m_gameSave
(+0x422C) + CGameSave::m_nPartyGold (+0xC).  Tail: engine =
[baldur+0x3C4]; if non-null tail-jmp [engine vptr + 0x10C] at
0x503202 -- UpdatePartyGoldStatus, no stack args.  Ours
(src/CMessage.cpp:15709) is the same shape via real accessors:
cNetwork.GetSessionOpen()/GetSessionHosting(), GetObjectGame(),
GetGameSave(), FeedBack(CInfGame::FEEDBACK_GOLD, ...), and the
negative path as a signed-to-unsigned compare -- ours writes
(static_cast<DWORD>(-m_gold) > pg) ? 0 : pg + m_gold, provably the
same predicate as exe's neg/cmp/jbe (jbe == NOT(>) on the same
unsigned pair), on every input.  NOTE (ours source): the unsigned
compare is deliberate -- nothing about it is compared loosely; the
sub-exact/sub-clamp sets pin both sides of the boundary.

Fixture:
- this blob 0x14 (m_gold @0xC i4, m_bAdjustment @0x10 u1,
  m_bFeedback @0x11 u1 -- offsets proven by the 0x503040/0x5030E0
  cases, live-asserted here vs the ours PDB).
- chitin/baldur/game blobs planted through the exe-side global
  literals (0x8CF6D8/0x8CF6DC) and the ours-side map symbols
  (?g_pChitin@@3PAVCChitin@@A / ?g_pBaldurChitin@@3PAVCBaldurChitin@@A);
  exe reads [baldur+0x1C54] / [game+0x4238] / flags [chitin+0x1032..
  0x1033] inline -- ours goes through accessors, stubbed ours-side-only
  inline_ok with per-set scripted rets (default={'ret': inp[...]}).
- m_gameSave is EMBEDDED in CInfGame: ours GetGameSave stub rets
  game + m_gameSave offset taken live from the ours PDB and asserted
  == 0x422C so the party-gold store lands at exe's game+0x4238.
- FeedBack is a symmetric CHECKED stub at the real per-side addresses
  (exe 0x5C2630 / ours map); masks per c42dcf0 (feedBackId: exe
  zero-extends word [0x8518BE] vs ours SHORT push with stale high
  word; a3: BOOLEAN byte vs exe full-dword 1).  The feedBackId compare
  pairs exe's live static read with ours' FEEDBACK_GOLD (both
  live-asserted == 1).
- engine blob's vptr is a FAKE vtable whose byte slot 0x10C holds a
  stub-lane address (c578970 precedent), so UpdatePartyGoldStatus is
  a symmetric CHECKED stub dispatched through MY table on both sides;
  presence/absence of the call is the engine-null observable, the
  receiver compare pins exe's [baldur+0x3C4] against ours'
  GetActiveEngine().
"""
import struct
from pathlib import Path

EXE_RUN = 0x503150
EXE_G_CHITIN = 0x8CF6D8
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_OPEN_FLAG = 0x1032        # inlined CNetwork session-open byte
EXE_HOST_FLAG = 0x1033        # inlined CNetwork session-hosting byte
EXE_FEEDBACK = 0x5C2630       # exe direct call target (0x503198)
EXE_FBGOLD_ADDR = 0x8518BE    # exe CInfGame::FEEDBACK_GOLD (word, live-read)
EXE_GS_REL = 0x422C           # CInfGame::m_gameSave (embedded)
EXE_GS_NGOLD = 0x4238         # + CGameSave::m_nPartyGold (0xC)
EXE_ENGINE_REL = 0x3C4        # CBaldurChitin -> active engine
EXE_UPGOLD_SLOT = 0x10C       # vtable byte offset UpdatePartyGoldStatus

CASE = {
    'name': 'CMessagePartyGold::Run',
    'short': 'msg partygold run',
    'exe': EXE_RUN,
    'ours': ('map', '?Run@CMessagePartyGold@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessagePartyGold',
    'this_size': 0x14,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'baldur_orig': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getobj_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getgsave_ours': ('map', '?GetGameSave@CInfGame@@QAEPAVCGameSave@@XZ'),
        'getaeng_ours': ('map', '?GetActiveEngine@CBaldurChitin@@QAEPAVCBaldurEngine@@XZ'),
        'getopen_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gethost_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'feedback_orig': EXE_FEEDBACK,
        'feedback_ours': ('map', '?FeedBack@CInfGame@@QAEXFHE@Z'),
        'fbgold_orig': EXE_FBGOLD_ADDR,
        'fbgold_ours': ('map', '?FEEDBACK_GOLD@CInfGame@@2FB'),
    },
}

_BASE = dict(adj=1, fb=0, gold=30, pg=100, open=0, host=0, eng=1)

SETS = {
    # plain add; upgold fires
    'add':        dict(_BASE),
    # m_bAdjustment != 1: absolute assign (feedback branch skipped
    # even though m_bFeedback = 1 -- both gates tested)
    'abs':        dict(_BASE, adj=0, gold=777, fb=1),
    # feedback: session closed -> fires
    'fb-open0':   dict(_BASE, fb=1, gold=5, pg=1000, open=0, host=0),
    # feedback: hosting -> fires; negative gold goes through the
    # neg/cmp path after the call
    'fb-host':    dict(_BASE, fb=1, gold=-5, pg=1000, open=1, host=1),
    # feedback: open + not hosting -> skipped (no FeedBack call)
    'fb-skip':    dict(_BASE, fb=1, gold=5, pg=1000, open=1, host=0),
    # negative gold, partial: -30 vs 100 -> += -> 70
    'sub-add':    dict(_BASE, gold=-30),
    # negative gold, underflow: -30 vs 10 -> clamp 0
    'sub-clamp':  dict(_BASE, gold=-30, pg=10),
    # negative gold, exact boundary: -30 vs 30 -> exe jbe taken (ADD)
    # == ours NOT(30 > 30) -> 0 via += -- pins the predicate edges
    'sub-exact':  dict(_BASE, gold=-30, pg=30),
    # null active engine: no UpdatePartyGoldStatus dispatch
    'noengine':   dict(_BASE, gold=-5, pg=10, eng=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x1040)   # flags at +0x1032/+0x1033
    baldur = blk_alloc(0x1C58)   # game ptr +0x1C54, engine ptr +0x3C4
    game = blk_alloc(0x4240)     # CGameSave::m_nPartyGold @+0x4238
    engine = blk_alloc(0x110)    # engine blob (vptr only is read)
    vt = blk_alloc(0x110)        # fake engine vtable (slot 0x10C)
    vt_upgold = blk_alloc(0x10)  # stub-lane target for slot 0x10C

    # Run() takes no stack args (UAEXXZ)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [])

    # message fields: m_gold/m_bAdjustment/m_bFeedback
    m.uc.mem_write(this + 0xC, struct.pack('<i', inp['gold']))
    m.uc.mem_write(this + 0x10, bytes([inp['adj']]))
    m.uc.mem_write(this + 0x11, bytes([inp['fb']]))

    # global pointers + inline chains
    m.uc.mem_write(addrs['chitin_' + ('orig' if o else 'ours')],
                   struct.pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_OPEN_FLAG, bytes([inp['open']]))
    m.uc.mem_write(chitin + EXE_HOST_FLAG, bytes([inp['host']]))
    m.uc.mem_write(addrs['baldur_' + ('orig' if o else 'ours')],
                   struct.pack('<I', baldur))
    m.uc.mem_write(baldur + EXE_CH_GAME, struct.pack('<I', game))
    eng = engine if inp['eng'] else 0
    m.uc.mem_write(baldur + EXE_ENGINE_REL, struct.pack('<I', eng))
    m.uc.mem_write(engine, struct.pack('<I', vt))
    m.uc.mem_write(vt + EXE_UPGOLD_SLOT, struct.pack('<I', vt_upgold))
    # the observable store target: party gold seed
    m.uc.mem_write(game + EXE_GS_NGOLD, struct.pack('<I', inp['pg']))

    # live asserts: FEEDBACK_GOLD (exe reads it live at 0x503189)
    got = bytes(m.uc.mem_read(addrs['fbgold_' + ('orig' if o else 'ours')], 2))
    assert got == struct.pack('<H', 1), (side, 'FEEDBACK_GOLD', got.hex())
    if o:
        assert bytes(m.uc.mem_read(EXE_FBGOLD_ADDR, 2)) == \
            struct.pack('<H', 1)
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ig = layout.our_offsets(pdb, 'CInfGame')
        gs = layout.our_offsets(pdb, 'CGameSave')
        msg = layout.our_offsets(pdb, 'CMessagePartyGold')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert ig['m_gameSave'][0] == EXE_GS_REL, 'm_gameSave moved'
        assert gs['m_nPartyGold'][0] == EXE_GS_NGOLD - EXE_GS_REL
        assert EXE_GS_REL + gs['m_nPartyGold'][0] == EXE_GS_NGOLD
        assert msg['m_gold'][0] == 0xC
        assert msg['m_bAdjustment'][0] == 0x10
        assert msg['m_bFeedback'][0] == 0x11
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # symmetric CHECKED pairs -- the semantic observables: whether the
    # feedback gate fired (presence + args) and whether the engine tail
    # dispatched UpdatePartyGoldStatus (presence + receiver)
    stub('CInfGame::FeedBack', addrs['feedback_' + ('orig' if o else 'ours')],
         'thiscall', 3, 12, arg_masks=[None, 0xFFFF, None, 0xFF],
         default={'ret': 0})
    stub('CBaldurEngine::UpdatePartyGoldStatus', vt_upgold, 'thiscall',
         0, 0, default={'ret': 0})

    if not o:
        # exe inlines [baldur+0x1C54] / [baldur+0x3C4] / the session
        # flag bytes / GetGameSave; ours uses the real accessors --
        # script them to the same planted values
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, inline_ok=True, default={'ret': game})
        stub('CInfGame::GetGameSave', addrs['getgsave_ours'],
             'thiscall', 0, 0, inline_ok=True,
             default={'ret': game + EXE_GS_REL})
        stub('CBaldurChitin::GetActiveEngine', addrs['getaeng_ours'],
             'thiscall', 0, 0, inline_ok=True,
             default={'ret': engine if inp['eng'] else 0})
        stub('CNetwork::GetSessionOpen', addrs['getopen_ours'],
             'thiscall', 0, 0, inline_ok=True,
             default={'ret': inp['open']})
        stub('CNetwork::GetSessionHosting', addrs['gethost_ours'],
             'thiscall', 0, 0, inline_ok=True,
             default={'ret': inp['host']})
    return m
