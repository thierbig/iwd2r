"""0x5705D0 SendScreenShakeMessage(nId) -- the screen-shake send
factory: new CMessageScreenShake(30, 10, -20, FALSE, nId, nId), then
g_pBaldurChitin->m_cMessageHandler.AddMessage(pMessage, TRUE).

exe end (listing): push 0x12; call 0x7fc95b (operator new); test
eax / je 0x570602 (NULL arm: xor eax,eax); [eax+8] = [esp+4],
[eax+4] = [esp+4], [eax] = 0x8488a8 (vptr), word [eax+0xc] = 0x1e,
byte [eax+0xe] = 0xa, byte [eax+0xf] = 0xec, byte [eax+0x10] = 0
(bOverride FALSE) -- the message ctor fully inlined; then push
1 / push eax; mov eax,[0x8cf6dc]; lea ecx,[eax+0x4980]; call
0x4f7500 (CMessageHandler::AddMessage, thiscall); ret 4.
ours src/CProjectileArea.cpp:462; compiled 0x6d8c90 -- same shape
with these deviations: VC8 EH frame (fs:[0] prologue, dead for the
compare), operator new 0x14 (ours pads the 0x11-byte tail to 0x14;
exe 0x12 -- sizes differ, contents don't: both sides zero-fill the
block they asked for and then write the same 0x11 payload bytes),
the ctor a REAL out-of-line call (ILT 0x41c26a -> the compiled
CMessageScreenShake ctor; no stub, so it is unrecorded traffic and
the exe's inlined stores face ours' real ctor stores under
vptr_norm), and cdecl tail plain `ret` (exe's `ret 4` pops; the
harness compares seq/state/calls/ret, not esp balance).

vptr_norm is on (machine.py norm_vptr): a heap-constructed message
stores its own image's vtable at +0 (exe 0x8488a8 vs ours' own
vtable), which the two images can never agree on; zeroing own-image
pointers turns the claim into "a vptr was stored at +0" plus the
compared data fields -- the FadeToColor precedent named in
machine.py's docstring.

Stubbed (identical names both sides):
  operator new -- exe 0x7fc95b / ours map ??2@YAPAXI@Z, cdecl,
    nargs 1, pop 0, action bump_new (not inline_ok: the returned
    pointer is the compared AddMessage arg and the heap state).
  CMessageHandler::AddMessage -- exe 0x4f7500 / ours map
    ?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z, thiscall,
    nargs 2, pop 8, all args compared (handler `this`, message
    pointer, TRUE), default {'ret': 0}.  Its body is the measured
    surface of the handler lane, not of this send factory.

Layout: no field_map -- the message fields sit at the same offsets
both sides (exe inline stores +0/4/8/0xc/0xe/0xf/0x10 = ours'
CMessage vptr / m_lCaller / m_lTarget / WORD duration / CHAR
magnitudeX / CHAR magnitudeY / BOOLEAN bOverride).  Seam: chitin ->
message handler, reconciled c56ecf0-style: exe [[0x8cf6dc]+0x4980],
ours g_pBaldurChitin / CBaldurChitin.m_cMessageHandler resolved
live from the build PDB; a synthetic handler block is planted at
the exe offset and at ours' (different) offset so both sides hand
AddMessage the SAME absolute `this`.

Arms: the only branch is new -> NULL, driven as set 'new-null': the
new stub swaps its bump_new ACTION for the action-free PLAIN form
with default {'ret': 0} (an action stub returns from the action
unconditionally -- machine.py ignores 'default' when 'action' is
set), so both sides take their test/je into AddMessage(NULL, TRUE)
-- exe xor eax,eax at 0x570602, ours the same test/je shape at
0x6d8cc7; the ctor stores are skipped on both sides.

Undriven, by design: the exe caller 0x575c99 sits in the
unexported chunk 0x532f00-0x5335ff (src/CProjectileArea.h NOTE), so
no ported caller exercises this function yet; the factory itself is
fully covered.

Precedents: c504c40 (message-class surface), c56ecf0 (chitin seam
plant), c405f60 (bump_new + compared-pointer discipline).

Expected verdict: EQUAL(state) per set -- 'returns' is 'void'; the
payload writes land at identical heap offsets under vptr_norm; the
compared calls are operator new + AddMessage on both sides.  The
state lane, not the raw write sequence, is the honest claim: ours'
real ctor issues TWO own-image vptr stores (base CMessage vptr from
0x40c7a2's body, then the derived 0xc5c9e8 store) against the exe's
single inline vptr store, so the kept-write lists differ by that
zapped duplicate -- the c529ce0 precedent (same class, accepted
3-vs-2), invisible to final_state under vptr_norm.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'SendScreenShakeMessage',
    'short': 'SendScreenShake',
    'exe': 0x5705D0,
    'ours': 'SendScreenShakeMessage',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'am_orig': 0x4F7500,
        'am_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAV'
                    'CMessage@@H@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

EXE_HANDLER_OFF = 0x4980


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x10)                     # nominal; cdecl never reads ECX
    nblk = blk_alloc(4)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'cdecl', this, CASE['this_size'],
                [('nId', nblk, 4, 'val')])
    m.uc.mem_write(nblk, struct.pack('<I', inp['id'] & 0xFFFFFFFF))

    # Chitin -> handler seam: m_cMessageHandler is EMBEDDED in CBaldurChitin
    # (lea ecx,[chitin+off]), so plant a PER-SIDE global value such that both
    # sides compute the same absolute AddMessage `this` (chitin + 0x4980).
    chitin_plant = chitin
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        handler_off = (layout.our_offsets(pdb, 'CBaldurChitin')
                       ['m_cMessageHandler'][0])
        chitin_plant = chitin + EXE_HANDLER_OFF - handler_off
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin_plant))

    # size arg fully masked: exe asks 0x12, ours 0x14 (struct tail padding
    # -- documented divergence); the compared claim is the returned block.
    # bump_new allocates unconditionally (machine.py's action branch sets
    # retval from the action, 'default' is only consulted by PLAIN stubs),
    # so the NULL-new arm needs the action-free form: a plain stub whose
    # default pins eax to 0, driving both sides' test/je into the
    # AddMessage(NULL, TRUE) arm.
    if inp['null_new']:
        new_spec = {'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_' + side], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}}
    else:
        new_spec = {'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_' + side], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'action': 'bump_new'}
    m.add_stub(new_spec)

    # nargs 2 stack args; masks cover this + both (all compared).
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['am_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'default': {'ret': 0}})

    return m


W = dict(id=0x1234, null_new=False)

SETS = {
    # Ordinary id: new + inline/real ctor + AddMessage(msg, TRUE).
    'ok': dict(W),
    # Zero id, full-dword pass-through on both sides.
    'ok-zero': dict(W, id=0),
    # Negative LONG: the raw dword must survive the factories.
    'ok-neg': dict(W, id=0x80000001),
    # operator new returns NULL: AddMessage(NULL, TRUE) on both sides.
    'new-null': dict(W, null_new=True),
}
