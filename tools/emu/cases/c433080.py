"""0x433080 CBaldurMessage::OnChatMessage(nMsgFrom, pByteMessage,
dwSize) -- session-gated chat payload -> CChatBuffer::AddMessage (exe
0x433080, ret 0xc, byte return; ours src/CMessage.cpp:5236).  Sibling
of 0x42D600 (c42d600.py, same guard/gate shape) with the CString temp
in place of KickPlayer.

Shape, verified instruction-by-instruction (listing
/tmp/t227/batch1.txt): SEH scope entry 0x433080-0x43308e (dead weight
-- machine.py maps FS at the TIB).  Default-constructed CString at
[esp+4]: `mov eax,[0x8c1758]` @0x433096 (afxEmptyString.m_pchData
static, INLINED default ctor -- no ctor call) / `mov [esp+4],eax`
@0x43309e.  Session guard: `mov ecx,[0x8cf6d8]` @0x4330a2 (g_pChitin),
`mov al,[ecx+0x1032]` @0x4300a8 (cNetwork.GetSessionOpen INLINED as the
session byte, same fold as c42cff0/c42d600), `test al,al` /
`jne 0x4330df` @0x4330ae/b8.  Early-out (session closed): dtor 0x7fcc1a
@0x4330c6, `xor al,al` @0x4330cb, ret 0xc @0x4330dc -- FALSE.
Session path: CString(pByteMessage+1, dwSize-1): `mov eax,[esp+0x1c]` /
`inc eax` @0x4330e3/e9, `mov edx,[esp+0x20]` / `dec edx`
@0x4330df/e7-0x4330e8, ctor 0x7fa7f5 @0x4330ef (thiscall, (char*, int)
= 2 stack args pop 8, VC6 ctor returns this in eax); `push eax`
@0x4330f4 forwards the temp as op=CString 0x7fcd07 @0x4330fe's arg
(thiscall, 1 arg pop 4); temp dtor 0x7fcc1a @0x43310c; THE observable:
`lea ecx,[esi+8]` @0x433116 (m_cChatBuffer at this+0x8, src/CMessage.h
comment `/* 0008 *`) + `push ecx` (the CString& arg) + call
CChatBuffer::AddMessage 0x442C30 (src/CChatBuffer.cpp:32,
?AddMessage@CChatBuffer@@QAEXABVCString@@Z, thiscall 1 arg pop 4)
@0x433119; sChatString dtor 0x7fcc1a @0x43312a; `mov al,1` @0x433133 /
ret 0xc @0x433140 -- TRUE (byte return -> returns 'u8', matching ours'
BOOLEAN).  nMsgFrom is never read by either side.

Deliberate non-comparison (mechanism, not port): the CString VALUE
(m_pchData token) is not comparable -- the exe's MFC internals
(AllocBinary/CRT heap) are stubbed at the image thunks 0x7fa7f5/
0x7fcd07/0x7fcc1a and ours' compat CString (compat/mfc_string.cpp)
likewise at its map symbols, so the string BYTES never flow anywhere
(AddMessage's body is out of scope both sides by symmetry anyway).
What IS measured: the ctor's (src, len) stack args = (pByteMessage+1,
dwSize-1) at full width, the presence/order of ctor / op= / dtor /
AddMessage in the recorded streams, AddMessage's receiver (this+0x8,
identical plant addresses both sides -- proves the live-offset fold),
and the u8 return per set.  All CString stubs carry inline_ok so the
streams do not depend on which side inlines which compat wrapper
(c403fb0/c4043e0 precedent); ours-only ??0CString@@QAE@XZ absorbs the
default-ctor call ours may make where the exe inlines it
(mov eax,[0x8c1758]).

Stub plan:
  CString::ctor(char*,int) (exe 0x7fa7f5 / ours
    ??0CString@@QAE@PBDH@Z): RECORDED both sides, arg_masks
    [0, None, None] -- this (temp slot) is a per-image stack token,
    (src, len) compare.  default ret shared token (never read).
  CString::op=CString (exe 0x7fcd07 / ours ??4CString@@QAEAAV0@ABV0@@Z):
    RECORDED, arg_masks [0, 0] -- this AND the CString& token are
    per-image stack garbage (stubs write nothing); only call presence
    compares.
  CString::dtor (exe 0x7fcc1a / ours ??1CString@@QAE@XZ): RECORDED,
    arg_masks [0], 0 args pop 0 (c4043e0 pattern).
  CChatBuffer::AddMessage (exe 0x442C30 / ours map): RECORDED,
    arg_masks [None, 0] -- receiver compares (this+0x8 both sides),
    CString& token masked.
  ours-only inline_ok: CString::ctor() ??0CString@@QAE@XZ (exe
    inlines the default ctor; ours may call it).

Sets: pass (payload "HI!", dsize=4 -> len=3), dsize-1 (len=0 edge),
dsize-8 (8-byte payload), session-closed (FALSE, no ctor/AddMessage,
one dtor), nmsg-diff (nMsgFrom unread), msg-null (pByteMessage=NULL --
stubbed ctor never derefs), payload-bytes (non-ASCII payload).  All
return values and call streams compare; no mapped state is written.

Expected verdict EQUAL per set.

Precedents: c42d600 (same guard fold +0x1032, ret 0xc signature),
c403fb0 (exe MFC thunk <-> ours map CString stub pairing), c4043e0
(dtor pairing under one name), c42d6e0/c42d7a0 (live-offset asserts).
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8        # g_pChitin
EXE_NET_OPEN = 0x1032          # [chitin] cNetwork session byte (GetSessionOpen)
EXE_EMPTYSTR = 0x8C1758        # afxEmptyString.m_pchData (inline default ctor)
EXE_CCTOR = 0x7FA7F5           # CString::CString(char*, int)
EXE_OPEQ = 0x7FCD07            # CString::operator=(const CString&)
EXE_DTOR = 0x7FCC1A            # CString::~CString
EXE_ADDMSG = 0x442C30          # CChatBuffer::AddMessage(const CString&)

CASE = {
    'name': 'CBaldurMessage::OnChatMessage',
    'short': 'session-gated chat payload -> CChatBuffer::AddMessage',
    'exe': 0x433080,
    'ours': ('map', '?OnChatMessage@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # AddMessage receiver at this+0x8
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: mov al,1 / xor al,al both sides
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'addmsg_orig': EXE_ADDMSG,
        'addmsg_ours': ('map', '?AddMessage@CChatBuffer'
                              '@@QAEXABVCString@@@Z'),
        'cctor_orig': EXE_CCTOR,
        'cctor_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'opeq_orig': EXE_OPEQ,
        'opeq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'dtor_orig': EXE_DTOR,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        # ours-only mechanical (exe inlines the default ctor)
        'dctor_ours': ('map', '??0CString@@QAE@XZ'),
    },
}

W = dict(session=1, dsize=4, msg=b'HI!\x00', nmsg=7)
SETS = {
    'pass':           dict(W),                       # TRUE, len=3
    'dsize-1':        dict(W, dsize=1),              # ctor len=0 edge
    'dsize-8':        dict(W, dsize=8, msg=b'\x01\x7f abcdef'),  # len=7
    'session-closed': dict(W, session=0),            # FALSE early-out
    'nmsg-diff':      dict(W, nmsg=0x2A),            # nMsgFrom unread
    'msg-null':       dict(W, msg=None),             # ctor never derefs
    'payload-bytes':  dict(W, dsize=6, msg=b'\x80\x81\x82\x83\x84\x85'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel + layout.our_offsets(pdb, 'CNetwork')[
            'm_bConnectionEstablished'][0] == EXE_NET_OPEN
        assert layout.our_offsets(pdb, 'CBaldurMessage')[
            'm_cChatBuffer'][0] == 8, 'm_cChatBuffer'

    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x1100)   # spans the session byte at 0x1032
    pdata = blk_alloc(16)        # payload blob, identical address both sides
    b_nmsg = blk_alloc(4)
    b_pdata = blk_alloc(4)
    b_dws = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nMsgFrom', b_nmsg, 4, 'val'),
                 ('pByteMessage', b_pdata, 4, 'val'),
                 ('dwSize', b_dws, 4, 'val')])
    m.set_arg('nMsgFrom', 0, pack('<i', inp['nmsg']))
    msg = inp['msg']
    if msg is not None:
        m.uc.mem_write(pdata, msg)
        m.set_arg('pByteMessage', 0, pack('<I', pdata))
    else:
        m.set_arg('pByteMessage', 0, pack('<I', 0))
    m.set_arg('dwSize', 0, pack('<I', inp['dsize']))

    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['session']]))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # CString temp mechanics -- RECORDED presence, values masked (see
    # docstring); (src, len) of the (char*, int) ctor compare at width.
    stub('CString::ctor(char*,int)', addrs['cctor_' + side], 'thiscall',
         2, 8, arg_masks=[0, None, None], default={'ret': 0x7FA70})
    stub('CString::op=CString', addrs['opeq_' + side], 'thiscall',
         1, 4, arg_masks=[0, 0], default={'ret': 0x7FCD0})
    stub('CString::dtor', addrs['dtor_' + side], 'thiscall',
         0, 0, arg_masks=[0], default={'ret': 0})

    # THE observable: forwarded once, receiver = m_cChatBuffer (this+8,
    # same address both sides), CString& token masked.
    stub('CChatBuffer::AddMessage', addrs['addmsg_' + side], 'thiscall',
         1, 4, arg_masks=[None, 0], default={'ret': 0})

    if side == 'ours':
        stub('CString::ctor()', addrs['dctor_ours'], 'thiscall',
             0, 0, default={'ret': 0x7FA60}, inline_ok=True)
    return m
