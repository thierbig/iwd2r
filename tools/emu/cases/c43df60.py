"""CBaldurMessage::DisplayText (exe 0x43DF60) - BOOL thiscall(const CString&, const CString&,
COLORREF, COLORREF, LONG marker, LONG caller, LONG target), ret 0x1C.

While a game loads (CInfGame+0x1B82, compared with 1) nothing is shown: FALSE.
Otherwise a new CMessageDisplayText (0x22 bytes) with
  +4 target, +8 source (the caller), +0xC name, +0x10 text, +0x14 name colour,
  +0x18 text colour, +0x1C marker, +0x20 move-to-top 0 (one byte)
goes to CMessageHandler::AddMessage (0x4F7500, g_pBaldurChitin+0x4980) with
bForcePassThrough FALSE, and the answer is TRUE whatever that returns.

The message constructor runs for real on both sides.  AddMessage is stubbed and
records the message by content; the class is compared through its vtable
(exe 0x848230).  CString and operator new run on lib_model.
"""
import struct

import lib_model

CASE = {
    'name': 'CBaldurMessage::DisplayText',
    'short': 'CBaldurMessage DisplayText',
    'exe': 0x43DF60,
    'ours': ('map', '?DisplayText@CBaldurMessage@@QAEHABVCString@@0IIHHH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gbaldur_orig': 0x8CF6DC, 'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'add_orig': 0x4F7500,
        'add_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'vt_orig': 0x848230, 'vt_ours': ('map', '??_7CMessageDisplayText@@6B@'),
        'new_orig': 0x7FC95B, 'new_ours': ('map', '??2@YAPAXI@Z'),
        **lib_model.extra('cstring'),
    },
    'returns': 'u32',
}

PARAMS = ('name', 'text', 'nameColor', 'textColor', 'marker', 'caller', 'target')


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    off = {'game': 0x1C54, 'handler': 0x4980, 'loading': 0x1B82, 'm_targetId': 4, 'm_sourceId': 8,
           'm_name': 0xC, 'm_text': 0x10, 'm_nameColor': 0x14, 'm_textColor': 0x18, 'm_marker': 0x1C,
           'm_moveToTop': 0x20}
    if side == 'ours':
        import layout
        chitin_o = layout.our_offsets(ctx['pdb'], 'CBaldurChitin')
        msg = {**layout.our_offsets(ctx['pdb'], 'CMessage'),
               **layout.our_offsets(ctx['pdb'], 'CMessageDisplayText')}
        off = {**{n: msg[n][0] for n in off if n in msg}, 'game': chitin_o['m_pObjectGame'][0],
               'handler': chitin_o['m_cMessageHandler'][0],
               'loading': layout.our_offsets(ctx['pdb'], 'CInfGame')['m_bInLoadGame'][0]}
    this = blk_alloc(0xF8)
    args = [(n, blk_alloc(4), 4, 'ref' if n in ('name', 'text') else 'val') for n in PARAMS]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xF8, args)
    lib = lib_model.Lib(m, side, addrs)
    chitin, game = lib.big_block(0x4A00), lib.big_block(0x1C00)
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off['game'], struct.pack('<I', game))
    m.uc.mem_write(game + off['loading'], bytes([inp.get('loading', 0)]))
    for n in PARAMS:
        v = inp[n]
        m.set_arg(n, 0, struct.pack('<I', lib.new_chars(v) if isinstance(v, bytes) else v & 0xFFFFFFFF))

    def add(mach, a):
        msg = a[1]
        rec = [a[0] == chitin + off['handler'], a[2], lib.u32(msg) == addrs['vt_' + side]]
        for n in ('m_targetId', 'm_sourceId', 'm_name', 'm_text', 'm_nameColor', 'm_textColor', 'm_marker'):
            text = n in ('m_name', 'm_text')
            rec.append((n, lib.get(msg + off[n]) if text else hex(lib.u32(msg + off[n]))))
        rec.append(('m_moveToTop', mach.uc.mem_read(msg + off['m_moveToTop'], 1)[0]))
        return inp.get('added', 1), rec

    m.add_stub({'name': 'AddMessage', 'kind': 'code', 'addr': addrs['add_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'action': add})
    m.add_stub({'name': 'operator new', 'kind': 'code', 'addr': addrs['new_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': new_block})
    return m


def new_block(m, a):
    """A dirty block, so a member the constructor leaves out shows."""
    ptr = m._bump(a[0])
    m.uc.mem_write(ptr, b'\xEE' * a[0])
    return ptr, ['room for the message', a[0] >= 0x21]


BASE = dict(name=b'Ann', text=b'Hello', nameColor=0x00112233, textColor=0x00445566, marker=-1,
            caller=0x101, target=0x202)
SETS = {
    'shown': dict(BASE),
    'loading': dict(BASE, loading=1),
    'loading-other-byte': dict(BASE, loading=2),
    'marker': dict(BASE, marker=7, caller=-1, target=-1),
    'handler-refuses': dict(BASE, added=0),
    'empty': dict(BASE, name=b'', text=b''),
}
