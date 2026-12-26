"""CASE 0x465110 CGameAIBase::TakePartyGold() -> SHORT (action 117 TAKEPARTYGOLD).

Vanilla listing (each offset verified against the disassembly):
  465110  mov eax,[0x8CF6DC]              g_pBaldurChitin
  465119  mov ecx,[eax+0x1C54]            chitin -> game (m_pObjectGame)
  46511F  mov eax,[ecx+0x4238]            game -> m_nPartyGold (gameSave+0xC)
  465125  mov esi,[edi+0x52C]             gold = m_curAction.m_specificID
  46512B  cmp eax,esi / jae / mov esi,eai clamp gold (unsigned) to m_nPartyGold
  465131  cmp byte [edi+4],0x31 / jne     TYPE_SPRITE tag
  465137  add [edi+0x5B8],esi             base m_gold += gold
  46513D  add [edi+0x988],esi             derived m_nGold += gold
  465143  push 0x12 / call 0x7FC95B       operator new 18 (CMessagePartyGold)
  46514D  test eax,eax / je               VC6 null check (dead: stub rets MSG)
  465151  [eax+8]=[eax+4]=m_id, [eax]=0x848C20 vtable, +0x10/+0x11 = 1
  46515C  neg esi / [eax+0xC]=esi         message gold = -gold
  465171  push 0 / push msg; [0x8CF6DC]+0x4980 -> 0x4F7500  AddMessage(msg, FALSE)
  465185  mov ax, word [0x8485C4]         ACTION_DONE (-1) in AX only

ours ?TakePartyGold@CGameAIBase@@QAEFXZ, src/CGameAIBase.cpp:4350: same
sequence.  Two structural notes proven by sets:
- the clamp runs BEFORE the type gate (unlike GivePartyGold 0x4651A0,
  where the whole block sits inside the gate): the nonsprite sets still
  post the CLAMPED gold in the message -- 0x465135 jne lands ahead of the
  allocation, so a non-sprite takes the new/ctor/AddMessage path with
  base m_gold and derived m_nGold untouched;
- the message posts unconditionally (ours has no gate around the new
  either), gold carried as -static_cast<LONG>(gold) vs the exe's neg.

Fixture: noise-filled CGameSprite blob (0x990); heap-allocated chitin
and CInfGame blobs (game pointer planted at chitin+0x1C54, m_nPartyGold
at game+0x4238) -- both sides walk the real chain.  ours resolves the
same two offsets from the live PDB and asserts them equal to the exe
literals; GetObjectGame/GetMessageHandler run as real (trivial) ours
functions where the exe inlined the loads.  The message block (0x12) is
the operator-new ret on both sides; vptr_norm absorbs the vtable stamp
(exe inline vs ours out-of-line base ctor).  AddMessage's handler this
is masked (known CBaldurChitin layout delta: exe inline lea +0x4980,
ours getter +0x49A4 -- task-109b).  Returns u16 (exe writes only AX).
No CString work on either side.

No ours-side struct offsets pinned; blob addresses come from the mapped
heap allocator, exe image constants are exe-side literals.
"""
import struct
from pathlib import Path

CHITIN_CELL = 0x8CF6DC   # exe g_pBaldurChitin cell

CASE = {
    'name': 'CGameAIBase::TakePartyGold', 'short': 'TakePartyGold',
    'exe': 0x465110,
    'ours': ('map', '?TakePartyGold@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall', 'returns': 'u16',
    'this_class': None, 'this_size': 0x990,
    'members': (), 'field_mapped': False, 'vptr_norm': True,
    'extra': {
        'gchitin_orig': CHITIN_CELL,
        'addmsg_orig': 0x4F7500,      # CMessageHandler::AddMessage(msg, BOOL)
        'newobj_orig': 0x7FC95B,      # operator new
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'addmsg_ours': ('map',
                        '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'newobj_ours': ('map', '??2@YAPAXI@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'msetiat_ours': ('import', 'memset'),
    },
}

SETS = {
    # no clamp: gold 500 <= m_nPartyGold 10000 -> both counters gain 500,
    # message gold -500
    'baseline': dict(type=0x31, spec=500, pg=10000, bg=100, dg=80,
                     mid=0x1234),
    # clamp: 99999 > 1234 -> gold 1234, base 0+1234, derived 0+1234,
    # message -1234
    'clamp': dict(type=0x31, spec=99999, pg=1234, bg=0, dg=0, mid=0x2222),
    # jae edge: gold == m_nPartyGold -> NO clamp (both spent to the coin)
    'pgold-equal': dict(type=0x31, spec=0x3210, pg=0x3210, bg=1, dg=2,
                        mid=0x3333),
    # m_nPartyGold 0 clamps anything to 0: adds of 0, message 0
    'pgold-zero': dict(type=0x31, spec=7, pg=0, bg=500, dg=600, mid=0x4444),
    'spec-zero': dict(type=0x31, spec=0, pg=5000, bg=500, dg=600,
                      mid=0x5555),
    # type gate, clamp BEFORE it: non-sprite skips both adds but still
    # posts the CLAMPED gold (-15000) -- proves the exe's jne lands ahead
    # of the allocation and ours' unconditional message matches
    'nonsprite': dict(type=0x30, spec=20000, pg=15000, bg=7000, dg=60,
                      mid=0x6666),
    'nonsprite-32': dict(type=0x32, spec=3, pg=9, bg=7000, dg=60,
                         mid=0x6767),
    # unsigned extremes: clamp to 0x80000000; base wraps 0xFFFFFFFF +=
    # 0x80000000 -> 0x7FFFFFFF; derived 1 -> 0x80000001; neg of the clamp
    # value stays 0x80000000 in the message field
    'extreme': dict(type=0x31, spec=0xFFFFFFFF, pg=0x80000000,
                    bg=0xFFFFFFFF, dg=1, mid=0x8888),
    # no clamp at the 0x7FFFFFFF edge; -0x7FFFFFFF = 0x80000001 in the
    # message; id pair carries high bits
    'extreme-ids': dict(type=0x31, spec=0x7FFFFFFF, pg=0x7FFFFFFF, bg=4,
                        dg=5, mid=0xFFFF0001),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    pack_into = struct.pack_into
    a = lambda n: addrs[n + '_orig' if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'orig':
        # exe offsets, each verified against the listing quoted above
        off_type, off_id, off_spec = 0x4, 0x5C, 0x52C
        off_bg, off_dg = 0x5B8, 0x988
        off_pg, off_pgold = 0x1C54, 0x4238
    else:
        import layout
        go = layout.our_offsets(pdb, 'CGameObject')
        off_type = go['m_objectType'][0]
        off_id = go['m_id'][0]
        off_spec = layout.nested_offset(
            pdb, 'CGameAIBase', ('m_curAction', 'm_specificID'))
        off_bg = layout.nested_offset(
            pdb, 'CGameSprite', ('m_baseStats', 'm_gold'))
        off_dg = layout.nested_offset(
            pdb, 'CGameSprite', ('m_derivedStats', 'm_nGold'))
        off_pg = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        off_pgold = layout.nested_offset(
            pdb, 'CInfGame', ('m_gameSave', 'm_nPartyGold'))
        # ours must walk the same roles the exe listing reads
        assert (off_type, off_id, off_spec) == (0x4, 0x5C, 0x52C)
        assert (off_bg, off_dg) == (0x5B8, 0x988)
        assert (off_pg, off_pgold) == (0x1C54, 0x4238)

    TH = blk_alloc(0x990)
    CH = blk_alloc(0x1C60)      # chitin blob: game ptr at +0x1C54
    GAME = blk_alloc(0x4300)    # CInfGame blob: m_nPartyGold at +0x4238
    MSG = blk_alloc(0x12)

    # deterministic per-offset noise (same bytes both sides): any
    # wrong-member read by ours diverges from the exe instead of matching
    # on shared zeros
    th = bytearray(((i * 0x9D + 0x37) & 0xFF) for i in range(0x990))
    pack_into('<B', th, off_type, inp['type'])
    pack_into('<I', th, off_id, inp['mid'])
    pack_into('<I', th, off_spec, inp['spec'])
    pack_into('<I', th, off_bg, inp['bg'])
    pack_into('<I', th, off_dg, inp['dg'])

    ch = bytearray(((i * 0x9D + 0x37) & 0xFF) for i in range(0x1C60))
    pack_into('<I', ch, off_pg, GAME)          # chitin -> game
    game = bytearray(((i * 0x9D + 0x37) & 0xFF) for i in range(0x4300))
    pack_into('<I', game, off_pgold, inp['pg'])

    m = Machine(side, pe, addrs[side], CASE['convention'], TH, 0x990, [])
    m.uc.mem_write(TH, bytes(th))
    m.uc.mem_write(a('gchitin'), pack('<I', CH))
    m.uc.mem_write(CH, bytes(ch))
    m.uc.mem_write(GAME, bytes(game))
    m.this_init = bytes(m.uc.mem_read(TH, 0x990))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    stub('AddMessage', a('addmsg'), 'thiscall', 2, 8,
         arg_masks=[0, 0xFFFFFFFF, 0xFFFFFFFF], default={'ret': 0})
    stub('??2', a('newobj'), 'cdecl', 1, 0, rets=[MSG])

    if side == 'ours':
        # /GS cookie + silent compat copies (c44cc70 kit); no string lanes
        stub('malloc', a('malloc'), 'cdecl', 1, 0, kind='iat',
             rets=[0x10050000 + 0x40 * (i + 1) for i in range(8)],
             inline_ok=True)
        stub('free', a('free'), 'cdecl', 1, 0, kind='iat',
             inline_ok=True, default={'ret': 0})
        stub('mcpyiat', a('mcpyiat'), 'cdecl', 3, 0, kind='iat',
             action='copy', inline_ok=True, default={'ret': 0})
        stub('msetiat', a('msetiat'), 'cdecl', 3, 0, kind='iat',
             action='fill', inline_ok=True, default={'ret': 0})
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)
    return m
