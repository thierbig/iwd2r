"""CASE 0x4651A0 CGameAIBase::GivePartyGold() -> SHORT (action 118 GIVEPARTYGOLD).

Vanilla listing (each offset verified against the disassembly):
  4651A3  cmp byte [esi+4], 0x31          TYPE_SPRITE tag
  4651B0  cmp word [esi+0x476], 0x76      m_curAction.m_actionID == GIVEPARTYGOLD
  4651BA  mov eax,[esi+0x988]             derived m_nGold
  4651C0  cmp eax,edi / jae / mov edi,eax clamp gold (unsigned) to m_nGold
  4651C6  sub [esi+0x5b8],edi             base m_gold -= gold
  4651CC  sub [esi+0x988],edi             derived m_nGold -= gold
  4651D2  push 0x12 / call 0x7FC95B       operator new 18 (CMessagePartyGold)
  4651E5  [eax+8]=[eax+4]=m_id, [eax]=0x848C20 vtable, +0x10/+0x11 = 1
  4651F7  [eax+0xC]=edi (gold)            inline CMessagePartyGold ctor
  4651FE  push 0 / push msg; [0x8CF6DC]+0x4980 -> 0x4F7500  AddMessage(msg, FALSE)
  465211  mov ax, word [0x8485C4]         ACTION_DONE (-1) in AX only

ours ?GivePartyGold@CGameAIBase@@QAEFXZ, src/CGameAIBase.cpp:4376: same
sequence; GetBaseStats()/GetDerivedStats() run as real (trivial) ours
functions where the exe inlined the loads; the message ctor is out of
line.  Ours ALSO gates the whole sprite block on
m_curAction.m_actionID == CAIAction::GIVEPARTYGOLD -- the exe does the
same (0x4651B0 jne 0x4651D2 skips clamp AND both subtractions), proven by
the wrong-action sets: the message still posts with the UNCLAMPED
specificID even when m_nGold < gold.

Fixture: noise-filled CGameSprite blob (0x990, deterministic per-offset
pattern -- a wrong-member read diffs); per-role plants at exe offsets on
the orig side and LIVE PDB offsets on ours (asserted equal to the exe
values below).  The message block (0x12) is the operator-new ret on both
sides; vptr_norm absorbs the vtable stamp (exe inline vs ours out-of-line
base ctor).  AddMessage's handler this is masked (known CBaldurChitin
layout delta: exe inline lea +0x4980, ours getter +0x49A4 -- task-109b).
Returns u16 (exe writes only AX).  No CString work on either side.

No ours-side struct offsets pinned; exe image constants are exe-side
literals (allowed).
"""
import struct
from pathlib import Path

CHITIN = 0x1C000000  # planted g_pBaldurChitin cell value (never deref'd)

CASE = {
    'name': 'CGameAIBase::GivePartyGold', 'short': 'GivePartyGold',
    'exe': 0x4651A0,
    'ours': ('map', '?GivePartyGold@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall', 'returns': 'u16',
    'this_class': None, 'this_size': 0x990,
    'members': (), 'field_mapped': False, 'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6DC,     # g_pBaldurChitin cell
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
    # clamp inactive: gold 500 <= m_nGold 8000 -> both counters drop by 500
    'baseline': dict(type=0x31, act=0x76, spec=500, bg=10000, dg=8000,
                     mid=0x1234),
    # type gate: byte != 0x31 skips clamp AND subtractions (gold 1000
    # posts unclamped even though m_nGold 4000 could not cover it)
    'nonsprite': dict(type=0x30, act=0x76, spec=1000, bg=5000, dg=4000,
                      mid=0x2222),
    'nonsprite-32': dict(type=0x32, act=0x76, spec=1000, bg=5000, dg=4000,
                         mid=0x2323),
    # action gate: != 0x76/0x77 skips the sprite block, message still
    # posts with the unclamped gold (m_nGold 100 < gold 7000 would clamp)
    'wrong-action': dict(type=0x31, act=0x75, spec=7000, bg=9000, dg=100,
                         mid=0x3131),
    'wrong-action-77': dict(type=0x31, act=0x77, spec=7000, bg=9000, dg=100,
                            mid=0x3232),
    # unsigned clamp: 9000 > 8000 -> gold 8000, base 20000-8000, derived 0
    'clamp-to-derived': dict(type=0x31, act=0x76, spec=9000, bg=20000,
                             dg=8000, mid=0x4444),
    # jae edge: gold == m_nGold -> NO clamp, derived hits exactly 0
    'derived-equal': dict(type=0x31, act=0x76, spec=0x1234, bg=0x9999,
                          dg=0x1234, mid=0x5555),
    # m_nGold 0 clamps anything to 0: nothing subtracted, message 0
    'derived-zero': dict(type=0x31, act=0x76, spec=5, bg=7000, dg=0,
                         mid=0x6666),
    'spec-zero': dict(type=0x31, act=0x76, spec=0, bg=7000, dg=6000,
                      mid=0x7777),
    # unsigned-compare extremes; m_gold message field carries 0x80000000
    'extreme': dict(type=0x31, act=0x76, spec=0xFFFFFFFF, bg=0xFFFFFFFF,
                    dg=0x80000000, mid=0x8888),
    'extreme-ids': dict(type=0x31, act=0x76, spec=0x7FFFFFFF, bg=0x80000000,
                        dg=0x7FFFFFFF, mid=0xFFFF0001),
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
        off_type, off_id, off_act, off_spec = 0x4, 0x5C, 0x476, 0x52C
        off_bg, off_dg = 0x5B8, 0x988
    else:
        import layout
        go = layout.our_offsets(pdb, 'CGameObject')
        off_type = go['m_objectType'][0]
        off_id = go['m_id'][0]
        off_act = layout.nested_offset(
            pdb, 'CGameAIBase', ('m_curAction', 'm_actionID'))
        off_spec = layout.nested_offset(
            pdb, 'CGameAIBase', ('m_curAction', 'm_specificID'))
        off_bg = layout.nested_offset(
            pdb, 'CGameSprite', ('m_baseStats', 'm_gold'))
        off_dg = layout.nested_offset(
            pdb, 'CGameSprite', ('m_derivedStats', 'm_nGold'))
        # ours must walk the same roles the exe listing reads
        assert (off_type, off_id) == (0x4, 0x5C)
        assert (off_act, off_spec) == (0x476, 0x52C)
        assert (off_bg, off_dg) == (0x5B8, 0x988)

    TH = blk_alloc(0x990)
    MSG = blk_alloc(0x12)

    # deterministic per-offset noise (same bytes both sides): any
    # wrong-member read by ours diverges from the exe instead of matching
    # on shared zeros
    th = bytearray(((i * 0x9D + 0x37) & 0xFF) for i in range(0x990))
    pack_into('<B', th, off_type, inp['type'])
    pack_into('<I', th, off_id, inp['mid'])
    pack_into('<H', th, off_act, inp['act'])
    pack_into('<I', th, off_spec, inp['spec'])
    pack_into('<I', th, off_bg, inp['bg'])
    pack_into('<I', th, off_dg, inp['dg'])

    m = Machine(side, pe, addrs[side], CASE['convention'], TH, 0x990, [])
    m.uc.mem_write(TH, bytes(th))
    # g_pBaldurChitin cell: only read, then lea'd +0x4980 (AddMessage stub
    # masks the receiver -- see docstring)
    m.uc.mem_write(a('gchitin'), pack('<I', CHITIN))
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
