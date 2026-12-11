"""0x436F50 CBaldurMessage::WeatherBroadcast(wWeatherFlags)
-- the host-side weather broadcast (exe 0x436F50, ret 4; ours
src/CMessage.cpp:7094, evidence docs/evidence/436F50.md).  Host-only:
session open AND hosting, otherwise FALSE.  Success: write the flag
WORD into the send static buffer, build an empty CString name,
CNetwork::SendSpecificMessage(name, SEND_ALL_PLAYERS | SEND_GUARANTEED,
MSG_TYPE_WEATHER, MSG_SUBTYPE_WEATHER_BROADCAST, buffer, 2), TRUE.

Shape, verified instruction-by-instruction on both listings
(/tmp/t97e/436f50.asm, /tmp/t97e/ours6a7b20.asm): guards [g_pChitin]
+0x1032 != 0 (test/je) and [chitin]+0x1033 != 0 (test/je -- HOST-only,
different polarity from 0x435040's client `cmp 1`), shared bail tail
xor al,al / ret 4.  SEH frames on both sides touch only stack + TIB
(dropped from the diff unless --strict).

Static buffer, mechanism divergence with the same semantics (the
c431140 waiver-1 precedent): the exe branches on its runtime global
[0x8ABE0C] (STATIC_MESSAGE_BUFFER_SIZE, real image value 0x4000 >= 2
so the operator_new arm at 0x436f97 is dead and the operator_delete
tail at 0x437019 is skipped by the `cmp esi, 0x8d8fe4 / je` -- CreateBuffer/
DestroyBuffer are inlined and the static arm always wins) and stores
the flag WORD into its STATICBUFFER 0x8D8FE4; ours folded
CreateBuffer/DestroyBuffer COMPLETELY -- the compiled body has no
threshold branch, no operator_new/delete and no CRT import, just the
unconditional store `mov word ptr [0xEDC3D8], ax` into its own
?STATICBUFFER@@3PAEA.  The store addresses differ per side, which is
the documented image-write verdict ceiling: those bytes are kept in
the write-sequence compare but excluded from final_state (which only
replays this/arg/heap snapshots), so every success set lands
EQUAL(state); the CASE['image'] watch compares the two written bytes
by content for real (unequal => DIFF), so the payload value is
positively pinned per set.  Neither side is driven down the exe's
operator_new arm (planting [0x8ABE0C] < 2 would run the exe's real CRT
operator_new over an unmapped IAT; ours has no such arm at all), and
the `test esi, esi / je FALSE` NULL-buffer bail is equally unreachable
on both sides (static address vs unconditional store).

Message constants, the c431140 waiver-8 pattern: the exe loads its
.rdata/.data statics -- type from 0x84CFD1, subtype from 0x84CFD2
(xor-zeroed regs, so the pushed dwords are clean), flags
[0x85E660] | [0x85E664] = SEND_ALL_PLAYERS | SEND_GUARANTEED = 0x300;
ours compiles type/subtype as the literals 0x57/0x77 and reads its own
flags statics (0xc5d068 | 0xc5d06c).  The recorded SendSpecificMessage
event compares the composed values for real: flags == wWeatherFlags |
0x300, type 0x57, subtype 0x77, size 2 on every success set.

The name CString: the exe copy-constructs a STACK-local from its
empty-string static 0x8C5CF8 (ctor 0x7fcc88, 1 arg pop 4); ours
LPCTSTR-constructs over the REUSED wWeatherFlags ARG SLOT (VC6-style
slot reuse -- the flag word is copied out to the buffer at 0x6a7b8a
first, then `lea ecx, [ebp+8]` reuses the slot, ctor 0x40c950 /
`??0CString@@QAE@PBD@Z` from its "" literal 0xc434cb, dtor 0x42058b).
Both ctors/dtors are stubbed inline_ok so the temp's storage (exe:
stack, filtered; ours: the arg region) never diverges; the name
pointer arg is masked to 0 in the SendSpecificMessage event (stack
slot vs arg slot, differs per side), as is the buffer pointer (per-side
image address -- waiver 1 above); receiver, flags, type, subtype and
size compare unmasked.

Stub plan -- identical stub NAME per side so the recorded call streams
compare:
  ours-only mechanical stubs, inline_ok (invisible in call lists,
  c435040/c436d40 precedent): CNetwork::GetSessionOpen /
  CNetwork::GetSessionHosting (ILT 0x40f06a / 0x418dc2) -- exe tests
  the guard bytes inline (0x436f6a/0x436f79) while ours calls the real
  accessors; rets scripted from the same planted bytes that drive the
  exe's inline tests, so each guard's outcome is measured identically
  by the branch taken.  No CRT imports anywhere on either side of this
  row (exe: static arm + stubbed callees; ours: fully folded buffer
  path) -- no 'iat' stubs needed.
  CNetwork::SendSpecificMessage (exe 0x7a84f0 / ours ILT 0x401041 ->
  ?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z): RECORDED,
  6 args, THE observable -- arg_masks [None, 0, None, None, None, 0,
  None] (c431140 precedent) leaves receiver/flags/type/subtype/size
  compared and masks only the name and buffer pointers.  Body out of
  scope both sides.

No CList node-pool traffic (the name CString is a stubbed temp, no
list ops on either side) -- the parked mfc_list rewrite is out of
scope.

Expected verdict: EQUAL on the two guard sets (both sides write only
stack/TIB -- kept-writes empty, call streams empty, FALSE in al) and
EQUAL(state) on every success set (the only kept divergence is the
per-side static-buffer image write; state snapshots stay empty, the
call streams reduce to [SendSpecificMessage], the image lane pins the
payload bytes, and the u8 return is 1 on both sides).
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_NET_HOST = 0x1033            # [chitin] cNetwork.m_bIsHost
EXE_BUF_SIZE_G = 0x8ABE0C        # STATIC_MESSAGE_BUFFER_SIZE (real 0x4000)
EXE_STATIC_BUF = 0x8D8FE4        # exe STATICBUFFER
EXE_SSM = 0x7A84F0               # CNetwork::SendSpecificMessage
EXE_CTOR = 0x7FCC88              # CString ctor (copy from empty static)

CASE = {
    'name': 'CBaldurMessage::WeatherBroadcast',
    'short': 'host weather broadcast: host-only guards, flag WORD into '
             'the send static buffer, SendSpecificMessage(name=""), '
             'ALL_PLAYERS|GUARANTEED, WEATHER/WEATHER_BROADCAST, buf, 2',
    'exe': 0x436F50,
    'ours': ('map', '?WeatherBroadcast@CBaldurMessage@@QAEEG@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: mov al,1 / xor al,al both sides
    'image': [{'name': 'wxbuf', 'orig': EXE_STATIC_BUF,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 2}],
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ssm_orig': EXE_SSM,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        # the name-CString temp: exe copy ctor from the empty-string
        # static into a stack slot, ours LPCTSTR ctor over the reused
        # arg slot -- same 1-arg arity both sides, both inline_ok
        'cto_orig': EXE_CTOR,
        'cto_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctd_orig': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # ours-only mechanical calls (exe does these inline; see stub plan)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
    },
}

W = dict(session=1, host=1, flags=0x1234)
SETS = {
    'happy':          dict(W),
    'flags-zero':     dict(W, flags=0x0000),
    'flags-max':      dict(W, flags=0xFFFF),   # full payload WORD pin
    'session-closed': dict(W, session=0),      # guard 1 -> FALSE
    'not-host':       dict(W, host=0),         # guard 2 -> FALSE
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)   # spans 0x1032/0x1033
    b_wx = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('wWeatherFlags', b_wx, 4, 'val')])
    m.set_arg('wWeatherFlags', 0, pack('<I', inp['flags']))

    # ours-side offsets, all read live (never literal): the exe offsets
    # above are listing literals; ours' must fold to the same guard
    # bytes and are pinned where the compiled code reads them
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == EXE_NET_OPEN
        assert net_rel + net['m_bIsHost'][0] == EXE_NET_HOST

    # plants
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['session']]))
    m.uc.mem_write(chitin + EXE_NET_HOST, bytes([inp['host']]))
    # NOTE: no plant of the exe's [0x8ABE0C] (buffer-size global) -- it
    # keeps its REAL image value 0x4000, which is what makes the exe take
    # the static-buffer arm (and skip operator_new / operator_delete);
    # ours has no such branch at all (see docstring).

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        # ours-only mechanical calls -- the exe runs these INLINE (byte
        # tests at 0x436f6a/0x436f79) while ours calls the real accessors
        # through the ILT (0x40f06a/0x418dc2).  Mechanism divergence, not
        # a port diff; inline_ok keeps them out of the call streams and
        # the scripted rets come from the same planted bytes that drive
        # the exe's inline tests, so each guard's outcome is measured
        # identically by the branch taken.
        stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 'thiscall',
             0, 0, default={'ret': inp['session']}, inline_ok=True)
        stub('CNetwork::GetSessionHosting', addrs['gsh_ours'], 'thiscall',
             0, 0, default={'ret': inp['host']}, inline_ok=True)

    # THE observable, recorded: receiver = chitin+0x952 (the embedded
    # cNetwork, same planted blob both sides -- compares unmasked);
    # flags/type/subtype/size compose from each side's own constants and
    # compare for real; only the name pointer (exe stack slot vs ours
    # reused arg slot) and the buffer pointer (per-side image address)
    # are masked -- the buffer bytes are pinned by the CASE['image']
    # lane instead.  Body out of scope both sides.
    stub('CNetwork::SendSpecificMessage', addrs['ssm_' + side],
         'thiscall', 6, 24,
         arg_masks=[None, 0, None, None, None, 0, None],
         default={'ret': 1})
    # the name-CString temp, inline_ok both sides (same 1-arg arity this
    # time: exe copy ctor from its "" static, ours LPCTSTR ctor from its
    # "" literal) -- storage never diverges: exe builds into a stack
    # slot (filtered), ours over its own reused arg slot
    stub('CString::CString', addrs['cto_' + side], 'thiscall',
         1, 4, arg_masks=[None, 0], default={'ret': 0}, inline_ok=True)
    stub('CString::~CString', addrs['ctd_' + side], 'thiscall',
         0, 0, arg_masks=[None], default={'ret': 0}, inline_ok=True)
    return m
