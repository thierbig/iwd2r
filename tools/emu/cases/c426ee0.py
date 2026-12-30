"""0x426EE0 CBaldurChitin::GetMultiplayerGameSpyPort() -> WORD.

GameSpy ini probe (survey row; ours src/CBaldurChitin.cpp:2429).
Listing 0x426ee0..0x426f23 (exe, all boundaries verified) vs ours
0x48d2a0..:

    push esi / mov esi, ecx             thiscall, receiver -> esi
    mov eax, [esi]                      vtable ptr, this+0
    call dword ptr [eax + 0xa0]         GetIniFileName() (slot 0xa0,
                                        0x426ee6; ecx still = this --
                                        `mov esi,ecx` does not clobber;
                                        ours' header pin CBaldurChitin.h:134
                                        `/* 00A0 */ GetIniFileName override`)
                                        exe 0x422de0 `mov eax,0x8a6d80; ret`
                                        static-path getter (receiver unused)
    mov edi, [0x847310]                 KERNEL32!GetPrivateProfileIntA IAT
                                        slot hoisted into edi (0x426eec)
    push eax / push 0 /                 ("GameSpy" 0x8a7068, "Enabled"
        push 0x8a7060 /                 0x8a7060, nDefault 0, ini path)
        push 0x8a7068 / call edi        0x426eff
    cmp ax, 1 / jne 0x426f23            miss arm: `xor ax,ax; pop edi;
                                        pop esi; ret` (0x426f23)
    mov edx, [esi] / mov ecx, esi       second virtual getter, receiver
        call [edx + 0xa0]               re-set to this (0x426f0b)
    push eax / push 0 /                 ("GameSpy", "Port" 0x8a71a0)
        push 0x8a71a0 / push 0x8a7068 / call edi    0x426f1e
    pop edi / pop esi / ret             hit path returns eax (AX)

ours' source matches the shape 1:1 -- no src change.  The function is
pure ini plumbing, so the comparison surface = call stream + the
string/value lanes + the WORD return:

* the virtual getter is stubbed REAL both sides (exe code 0x422de0 /
  ours map ?GetIniFileName@CBaldurChitin@@UAEPBDXZ), receiver lane
  LIVE (`this` at both call sites), default ret = a planted
  "chitin.ini" blk so the lpFileName lane stays a live data flow;
* kernel32!GetPrivateProfileIntA -- exe iat slot 0x847310 (stdcall pop
  16) vs ours code cdecl ?GetPrivateProfileIntA@@YAIPBD0H0@Z pop 0
  (c424180 SleepEx rule; ours' wrapper is cdecl, YA vs YG);
  LPCSTR lanes compared by arg_cstr (machine.py _rec_args): each side
  pushes its own .rdata literal address, the honest comparison is the
  pointed-to bytes -- 'GameSpy' / 'Enabled' / 'Port' / ini path must
  match as cstr: tokens, a wrong arm is a real DIFF;
* rets scripted per set: [enabled, port]; the miss sets fire only the
  Enabled lookup (one call), the port-zero set pins the hit path
  returning 0 with TWO calls (distinct from the xor miss arm).

REREAD FINDING (enabled-word-lane set): exe gates the Port lookup with
a 16-bit compare -- `cmp ax,0x1` at 0x426f01 on the UINT return --
while ours compares the full UINT (`cmp eax,1` at ours 0x4c43f0; src
compares `!= 1` uncast).  An ini Enabled value with low word 1 but
high bits set (e.g. 65537 = 0x10001) reaches exe's Port lookup and is
rejected by ours.  The set scripts rets=[0x10001, 7777]: exe = two
lookups returning 7777, ours (pre-fix) = one lookup returning 0 --
DIFF; after the src WORD-narrow fix both sides take the hit path and
return 7777.

`this` is one chitin blk with a planted fake vtable (this+0 -> blk
table, slot +0xa0 -> the per-side getter stub address, c42ffd0 pocket
slot rule) because the body dispatches the virtual getter through
[this+0] on both sides; no other image memory is touched.

Expected verdicts: all five sets EQUAL -- same call stream, same cstr
lanes, same AX return.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurChitin::GetMultiplayerGameSpyPort',
    'short': 'GetMPSpyPort',
    'exe': 0x426EE0,
    'ours': ('map', '?GetMultiplayerGameSpyPort@CBaldurChitin@@UAEGXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'extra': {
        'getini': 0x422DE0,        # exe CBaldurChitin::GetIniFileName
        'getini_ours': ('map', '?GetIniFileName@CBaldurChitin@@UAEPBDXZ'),
        'gppii': 0x847310,         # KERNEL32!GetPrivateProfileIntA IAT slot
        'gppii_ours': ('map', '?GetPrivateProfileIntA@@YAIPBD0H0@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vt = blk_alloc(0x10)
    ini = blk_alloc(0x20)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, [])

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(this, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0xA0, struct.pack('<I', a('getini')))
    m.uc.mem_write(ini, b'chitin.ini\x00')

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CBaldurChitin::GetIniFileName', 'kind': 'code',
                'addr': a('getini'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': ini}})
    m.add_stub({'name': 'kernel32!GetPrivateProfileIntA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('gppii'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl', 'nargs': 4,
                'pop': 16 if side == 'orig' else 0,
                'arg_cstr': [True, True, None, True],
                'default': {'ret': 0}, 'rets': list(inp['rets'])})
    return m


W = dict(rets=[])

SETS = {
    # Enabled=1, Port=5120 -> returns 5120 (0x1400), two lookups
    'port-5120': dict(W, rets=[1, 5120]),
    # Enabled=0 -> early miss arm (xor ax,ax), ONE lookup
    'disabled': dict(W, rets=[0]),
    # Enabled=2 (not 1) -> same miss arm, ONE lookup
    'enabled-not-1': dict(W, rets=[2]),
    # Enabled=1 but Port=0 -> HIT path returns 0 with TWO lookups
    'port-zero': dict(W, rets=[1, 0]),
    # 16-bit lane sanity: max WORD port through the hit path
    'alt-port': dict(W, rets=[1, 0xFFFF]),
    # Enabled low word 1 with high bits set: exe cmp ax,1 takes the hit
    # path (two lookups, returns 7777); pre-fix ours cmp eax,1 misses
    'enabled-word-lane': dict(W, rets=[0x10001, 7777]),
}
