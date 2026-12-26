"""0x43F4C0 CBaldurProjector::TimerAsynchronousUpdate()

One tick of the movie player, under the chitin's lock at +0x3AC.  The Bink
calls, the network messages, PlayMovieInternal and the subtitle teardown are
stubbed and recorded in order.

Read from the exe:
  0x43f4d6  +0x146 set: the movie is over.  A client of an open session sends
            SIGNAL_SERVER, SIGNAL_END_MAJOR_EVENT (0x43f51f); a host with a
            real provider gives the join option back from the world screen's
            +0x1151 (0x43f562); then SelectEngine(pLastEngine)
  0x43f58f  while the projector is the active engine: the movie ends on the
            screen's own flag 0x8CFF2C with a click, on a click outside
            multiplayer when +0x144 or +0x145 allows it, or on its last frame
  0x43f5f8  otherwise a frame is drawn when BinkWait says so
  0x43f61a  the end: the flag cleared, Bink closed, the subtitles unloaded and
            freed (0x43f637), then the queued movies until one opens; none:
            +0x146 = 1
"""

import struct

from vid_small import object_case, p32, side_addr, small

_FN = {
    'enter': (0x8472CC, '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'leave': (0x8472C8, '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'signal': (0x4333C0, '?SendSignal@CBaldurMessage@@QAEEEE@Z'),
    'listen': (0x519040, '?SetListenToJoinOption@CMultiplayerSettings@@QAEXEE@Z'),
    'frame': (0x43E300, '?sub_43E300@CBaldurProjector@@QAEXPAUBINK@@@Z'),
    'play': (0x43F230, '?PlayMovieInternal@CBaldurProjector@@QAEXABVCResRef@@H@Z'),
    'unload': (0x43F900, '?Unload@CProjectorSubtitles@@QAEXXZ'),
    'delete': (0x7FC984, '??3@YAXPAX@Z'),
    'head': (0x7FBE77, '?RemoveHead@?$CTypedPtrList@VCPtrList@@PAVCResRef@@@@QAEPAVCResRef@@XZ'),
    'chitin': (0x8CF6D8, '?g_pChitin@@3PAVCChitin@@A'),
    'baldur': (0x8CF6DC, '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    'skip': (0x8CFF2C, '?byte_8CFF2C@CBaldurProjector@@2EA'),
    'subs': (0x8CFF30, '?pProjectorSubtitles@CBaldurProjector@@2PAVCProjectorSubtitles@@A'),
}
CASE = small('CBaldurProjector::TimerAsynchronousUpdate', 0x43F4C0,
             '?TimerAsynchronousUpdate@CBaldurProjector@@UAEXXZ', 'CBaldurProjector', 0x6A2,
             'void', extra={
                 **{k: v[0] for k, v in _FN.items()},
                 **{k + '_ours': ('map', v[1]) for k, v in _FN.items()},
                 'sized_ours': ('map', '??3@YAXPAXI@Z'),
             })
CASE['image'] = [{'name': n, 'orig': _FN[k][0], 'ours': ('map', _FN[k][1]), 'size': size}
                 for n, k, size in (('byte_8CFF2C', 'skip', 1), ('pProjectorSubtitles', 'subs', 4))]


def _offsets(side, pe):
    if side == 'orig':
        return dict(eng=0x3C4, cs=0x3AC, provider=0x96E, open=0x1032, host=0x1033, game=0x1C54,
                    world=0x1C88, message=0x4888, settings=0x1BB2, join=0x1151)
    from pathlib import Path

    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    ch, net = layout.our_offsets(pdb, 'CChitin'), layout.our_offsets(pdb, 'CNetwork')
    bal = layout.our_offsets(pdb, 'CBaldurChitin')
    at = ch['cNetwork'][0]
    return dict(eng=ch['pActiveEngine'][0], cs=ch['field_3AC'][0],
                provider=at + net['m_nServiceProvider'][0],
                open=at + net['m_bConnectionEstablished'][0], host=at + net['m_bIsHost'][0],
                game=bal['m_pObjectGame'][0], world=bal['m_pEngineWorld'][0],
                message=bal['m_cBaldurMessage'][0],
                settings=layout.our_offsets(pdb, 'CInfGame')['m_multiplayerSettings'][0],
                join=layout.our_offsets(pdb, 'CScreenWorld')['m_bEndMajorEventListenToJoin'][0])


def fixture(m, side, inp, addrs, this, alloc):
    a = lambda n: side_addr(addrs, side, n)
    w = m.uc.mem_write
    # no 'conv' here: record() takes it positionally and a kwarg clash raises at bind time
    kernel = {'kind': 'iat', 'pop': 4} if side == 'orig' else \
        {'kind': 'code', 'pop': 0}
    off = _offsets(side, m.pe)
    chitin, vtable, bink = alloc(0x2000), alloc(0x400), alloc(0x10)
    # stand-ins for the big objects: only addresses inside them are used
    space = 0x15000000
    m.uc.mem_map(space, 0x40000)
    baldur, game, world = space, space + 0x10000, space + 0x20000
    w(a('chitin'), p32(chitin))
    w(a('baldur'), p32(baldur))
    w(baldur + off['game'], p32(game))
    w(baldur + off['world'], p32(world))
    w(world + off['join'], bytes([inp.get('join', 1)]))
    w(chitin + off['eng'], p32(this if inp.get('active', 1) else 0x770))
    w(chitin + off['provider'], p32(inp.get('provider', NULL)))
    w(chitin + off['open'], bytes([inp.get('open', 1)]))
    w(chitin + off['host'], bytes([inp.get('host', 1)]))
    w(a('skip'), bytes([inp.get('skip', 0)]))
    subs = alloc(0x24)
    w(a('subs'), p32(subs if inp.get('subs') else 0))

    w(this, p32(vtable))
    w(vtable + 0x2C, p32(vtable + 0x200))
    w(this + 8, p32(0x4C617374))
    w(this + 0x112, p32(inp.get('click', 0)))
    w(this + 0x144, bytes([inp.get('b144', 0), inp.get('b145', 0), inp.get('over', 0), 0]))
    w(bink, struct.pack('<4I', 640, 480, 100, inp.get('at', 50)))
    w(this + 0x64A, p32(bink if inp.get('bink', 1) else 0))
    w(this + 0x672, p32(vtable + 0x210))
    w(this + 0x68A, p32(vtable + 0x220))
    # the queue: a real CPtrList node chain.  Ours inlines CPtrList::RemoveHead
    # here (walks the nodes itself, frees each one), so the planted list must be
    # walkable; the exe still calls the stubbed RemoveHead, whose action mirrors
    # the walk's stores into the write log.  The opens flag rides in the planted
    # CResRef's first byte so the PlayMovieInternal stub learns it on both sides.
    nodes = [(alloc(12), alloc(8) if ref else 0, opens) for ref, opens in inp.get('queue', ())]
    for i, (nd, rf, opens) in enumerate(nodes):
        if rf:
            w(rf, bytes([opens]) + b'\0' * 7)
    for i, (nd, rf, _opens) in enumerate(nodes):
        nxt = nodes[i + 1][0] if i + 1 < len(nodes) else 0
        w(nd, p32(nxt) + p32(0) + p32(rf))    # CPtrList::CNode {pNext, pPrev, data}
    w(this + 0x12C, p32(nodes[0][0] if nodes else 0))
    w(this + 0x130, p32(nodes[-1][0] if nodes else 0))
    w(this + 0x134, p32(len(nodes)))

    def record(name, addr, conv, nargs, action=None, **more):
        conv = more.pop('conv', conv)   # side kernels override (iat stdcall vs code cdecl)
        spec = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv, 'nargs': nargs,
                'pop': 0 if conv == 'cdecl' else 4 * nargs}
        spec['arg_masks'] = [None] * (nargs + (conv == 'thiscall'))
        if action:
            spec['action'] = action
        m.add_stub({**spec, **more})

    lock = lambda _m, args: (0, [args[0] - chitin - off['cs']])
    record('EnterCriticalSection', a('enter'), 'cdecl', 1, lock, **kernel)
    record('LeaveCriticalSection', a('leave'), 'cdecl', 1, lock, **kernel)
    record('CBaldurMessage::SendSignal', a('signal'), 'thiscall', 2,
           lambda _m, args: (1, [args[0] - baldur - off['message'], args[1] & 0xFF, args[2] & 0xFF]))
    record('CMultiplayerSettings::SetListenToJoinOption', a('listen'), 'thiscall', 2,
           lambda _m, args: (0, [args[0] - game - off['settings'], args[1] & 0xFF, args[2] & 0xFF]))
    record('SelectEngine', vtable + 0x200, 'thiscall', 1)
    record('BinkClose', vtable + 0x210, 'stdcall', 1)
    record('BinkWait', vtable + 0x220, 'stdcall', 1, ret=inp.get('wait', 0))
    record('CBaldurProjector::sub_43E300', a('frame'), 'thiscall', 1)
    record('CProjectorSubtitles::Unload', a('unload'), 'thiscall', 0)
    record('operator delete', a('delete'), 'cdecl', 1, inline_ok=True)
    if side == 'ours':
        # action-less (default ret 0): an action that returns a custom rec
        # forces the record's inline_ok False (machine.py keeps [name, rec,
        # None, False]), which would re-add ours' frees to the compared
        # stream while the exe's stay dropped.
        record('operator delete', a('sized'), 'cdecl', 2, inline_ok=True)
    def head(mach, args):
        i = len(head.popped)
        head.popped.append(i)
        rf = nodes[i][1]
        nxt = nodes[i + 1][0] if i + 1 < len(nodes) else 0
        puts = [(this + 0x12C, p32(nxt)),
                (nxt + 4, p32(0)) if nxt else (this + 0x130, p32(0)),
                (this + 0x134, p32(len(nodes) - i - 1))]
        for addr, data in puts:
            mach.uc.mem_write(addr, data)      # the exe's own loop reads these
            mach._rec_write_bytes(addr, data)  # ours makes the same stores for real
        return rf, None  # auto rec + inline_ok -> dropped (ours inlines the walk)
    head.popped = []

    def play(mach, args):
        if mach.uc.mem_read(args[1], 1)[0]:
            mach.uc.mem_write(this + 0x64A, p32(bink))
        return 0, [mach._norm(args[0]), mach._norm(args[1]), args[2]]

    # inline_ok: ours walks the list inline (no RemoveHead call to record) and
    # frees nodes/refs through the sized operator delete, while the exe's frees
    # hide inside this stub / use the unsized entry -- the delete records cannot
    # pair, so all three drop out of the compared stream (see evidence Notes).
    # Both stubs record through the auto path (action rec None); a custom rec
    # would pin inline_ok False and keep the records in the stream.
    record('CPtrList::RemoveHead', a('head'), 'thiscall', 0, head, inline_ok=True)
    record('PlayMovieInternal', a('play'), 'thiscall', 2, play)


NULL = 0                        # CNetwork::SERV_PROV_NULL
TCP = 2
END = dict(at=100)
build = object_case(0x6A2, fixture=fixture)

SETS = {
    'over': dict(over=1, active=0),
    'over-open-no-host': dict(over=1, active=0, host=0),
    'over-closed-no-host': dict(over=1, active=0, host=0, open=0),
    'over-host-network': dict(over=1, active=0, provider=TCP),
    'over-host-network-no-join': dict(over=1, active=0, provider=TCP, join=0),
    'over-client-network': dict(over=1, active=0, provider=TCP, host=0),
    'over-and-active': dict(over=1, bink=0),
    'not-active': dict(active=0),
    'no-movie': dict(bink=0),
    'waits': dict(wait=1),
    'draws': dict(),
    'last-frame': dict(END),
    'last-frame-subtitles': dict(END, subs=1, b145=1, click=1),
    'click-not-allowed': dict(click=1),
    'click-144': dict(click=1, b144=1),
    'click-145': dict(click=1, b145=1),
    'click-network': dict(click=1, b144=1, provider=TCP),
    'click-no-provider': dict(click=1, b144=1, provider=0xFFFFFFFF),
    'click-screen-flag': dict(click=1, skip=1, provider=TCP),
    'screen-flag-only': dict(skip=1),
    'next-opens': dict(END, queue=[(1, 1), (1, 1)]),
    'next-fails': dict(END, queue=[(1, 0)]),
    'second-opens': dict(END, queue=[(1, 0), (0, 0), (1, 1)]),
}
