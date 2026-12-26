"""0x433150 CBaldurMessage::SetSignalDefaultSecondsToTimeout().

Client-timeout ini loader (ours src/CMessage.cpp:5266).  Listing
0x433150..0x433184 (exe, all boundaries verified):

    mov esi, [esp+4]?                   no -- receiver in ECX only
    mov ecx, [0x8cf6dc]                 g_pBaldurChitin
    mov eax, [ecx]
    call [eax+0xa0]                     virtual GetIniFileName() -> eax
    push eax                            lpFileName
    push dword [0x84cfc4]               nDefault (SIGNAL_SECONDSTOMPTIMEOUT)
    push 0x8a778c                       "Client Timeout"
    push 0x8a7194                       "Multiplayer"
    call [0x847310]                     GetPrivateProfileIntA (pop 16)
    cmp eax, 0x1e / jbe default         <= 30 -> default arm
    cmp eax, 0x270f / ja  default       > 9999 -> default arm
    0x43317c: mov [esi+0xf0], eax       keep arm: store GPPI result
    default:  mov edx, [0x84cfc4]
              mov [esi+0xf0], edx       clamp to 200
    ret                                 void

ours' source matches 1:1 (same GPPI arg order, same two clamp
comparisons, same store).  Ours' m_dwSignalSecondsToTimeout lives at
0xF0 (CMessage.h:557 pin); build() asserts ours' live PDB offset ==
0xF0.  SIGNAL_SECONDSTOMPTIMEOUT: exe dword [0x84CFC4] asserted 200;
ours' public static ?SIGNAL_SECONDSTOMPTIMEOUT@CBaldurMessage@@2HB
asserted 200 too (ours folds it into immediates, c436df0 rule -- the
assert pins the folded value against the exe data).

Comparison surface = call stream + cstr lanes + the this+0xF0 store
lane:

* GetIniFileName stubbed at its real address both sides (exe
  0x422de0 / ours map ?GetIniFileName@@UAEPBDXZ) over a fake vtable
  planted on a g_pBaldurChitin pocket object (c424bd0 shape: this+0
  -> blk table, slot +0xa0 -> the stub), default ret = a planted
  "chitin.ini" blk so the lpFileName lane is live data;
* kernel32!GetPrivateProfileIntA -- exe iat slot 0x847310 (stdcall
  pop 16) vs ours code cdecl ?GetPrivateProfileIntA@@YAIPBD0H0@Z pop
  0 (c424180 SleepEx rule); the three LPCSTR lanes compared by
  arg_cstr (section/key/ini path), the nDefault lane unmasked raw
  (exe pushes its planted 200, ours folds 200);
* the stub ret IS the clamp input: per-set ret flips which arm fires
  (keep stores the ret, default arms store 200) -- the this+0xF0
  write value carries the difference, control-flow flip proven per
  set.

`this` is one 0xF8 blk (real sizeof CBaldurMessage, pack(2)); the
only store lands at +0xF0 and stays unmasked.

Expected verdicts: all five sets EQUAL -- same arm per set, same
stored dword.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::SetSignalDefaultSecondsToTimeout',
    'short': 'ini loader: Multiplayer/Client Timeout clamped to [31,9999]',
    'exe': 0x433150,
    'ours': ('map',
             '?SetSignalDefaultSecondsToTimeout@CBaldurMessage@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'baldur_orig': 0x8CF6DC,   # exe ?g_pBaldurChitin@@3PAVCBaldurChitin@@A
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getini_orig': 0x422DE0,   # exe CBaldurChitin::GetIniFileName
        'getini_ours': ('map', '?GetIniFileName@CBaldurChitin@@UAEPBDXZ'),
        'gppi_orig': 0x847310,     # KERNEL32!GetPrivateProfileIntA IAT slot
        'gppi_ours': ('map', '?GetPrivateProfileIntA@@YAIPBD0H0@Z'),
        'sec_orig': 0x84CFC4,      # exe SIGNAL_SECONDSTOMPTIMEOUT dword
        'sec_ours': ('map',
                     '?SIGNAL_SECONDSTOMPTIMEOUT@CBaldurMessage@@2IB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n + '_' + side]
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']
    this = blk_alloc(size)
    vt = blk_alloc(0x10)
    ini = blk_alloc(0x20)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, [])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['sec_orig'], 4) == struct.pack('<I', 200)
    else:
        assert m.uc.mem_read(addrs['sec_ours'], 4) == struct.pack('<I', 200)
        import layout
        assert layout.our_offsets(
            pdb, 'CBaldurMessage')['m_dwSignalSecondsToTimeout'][0] == 0xF0

    # -- plants ------------------------------------------------------------
    pocket = blk_alloc(0x10)          # fake CBaldurChitin receiver pocket
    m.uc.mem_write(a('baldur'), struct.pack('<I', pocket))
    m.uc.mem_write(pocket, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0xA0, struct.pack('<I', a('getini')))
    m.uc.mem_write(ini, b'chitin.ini\x00')

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CBaldurChitin::GetIniFileName', 'kind': 'code',
                'addr': a('getini'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': ini}})
    m.add_stub({'name': 'kernel32!GetPrivateProfileIntA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('gppi'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl', 'nargs': 4,
                'pop': 16 if side == 'orig' else 0,
                'arg_cstr': [True, True, False, True],
                'default': {'ret': inp['gppi']}})
    return m


def m_img(pe, addr, n):
    return bytes(pe.uc.mem_read(addr, n))


W = dict(gppi=200)

SETS = {

    # keep arm: 30 < v <= 9999 stores the GPPI ret
    'keep':        dict(gppi=60),
    'keep-max':    dict(gppi=9999),
    # default arms: <= 30 or > 9999 store 200
    'default-30':  dict(gppi=30),
    'default-0':   dict(gppi=0),
    'default-high': dict(gppi=10000),
}
