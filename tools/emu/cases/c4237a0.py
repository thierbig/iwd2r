"""Differential emu case for exe 0x4237A0 CBaldurChitin::AsynchronousUpdate
-- the WM_TIMER async-update dispatcher (ours src/CBaldurChitin.cpp under
`// 0x4237A0`).  Shape, verified on the exe listing (0x4237a0..0x4237ee,
/tmp/task116b/4237A0.asm) and ours' compiled body (0x48ca60):

  gate byte CChitin::m_bReInitializing [this+0xE0] (exe 0x4237a3 test /
  ours 0x48ca67 cmp); zero -> CMessageHandler::AsynchronousUpdate() on the
  m_cMessageHandler subobject (exe this+0x4980 at 0x4237ad, call 0x4EE020
  / ours this+0x49A4 at 0x48ca70, ILT 0x40312a -> 0x671660).

  Then the 5-arg verbatim forward to CChitin::AsynchronousUpdate 0x78F0E0
  (exe reloads arg4/arg3/arg2 into eax/ecx/edx then pushes arg4, arg3,
  arg2, arg1, arg0 right-to-left at 0x4237c4..0x4237d0, ecx=this at
  0x4237d1; ours pushes [ebp+0x18]..[ebp+8] = arg4..arg0 at
  0x48ca7b..0x48ca89) -- all five stack args forwarded in order.

  Same gate again (exe 0x4237d8 / ours 0x48ca91) -> CMessageHandler::
  PostAsynchronousUpdate() (0x4F7110 / ours ILT 0x417b93 -> 0x68d8f0);
  ret 0x14 (5 stack args, both sides).

Stub design: the two CMessageHandler calls are stubbed at the real
bodies (exe direct calls / ours ILT-thunked -- c78eef0 pattern) as
thiscall 0-arg stubs with the RECEIVER LANE MASKED: the subobject sits
at exe this+0x4980 vs ours this+0x49A4 (pre-existing member-layout
drift upstream of m_cMessageHandler; ours' m_dwCloseConfirmationStrId
already sat at +0x49CC vs exe +0x49A6 in c422ca0), and _norm turns
in-block receivers into distinct blk+0x.. tokens.  The gate + call
stream is the behavior; the subobject address is not.  CChitin::
AsynchronousUpdate is stubbed with all FIVE arg lanes recorded (this
normalizes to 'this' both sides) so the verbatim forward pins per set.

SETS: 'full' (m_bReInitializing=0: MH::AU -> 5-arg forward -> MH::Post)
and 'reinit' (flag=1: both CMessageHandler calls gated off, only the
forward runs, with different arg sentinels).  'active' sets m_bEngineActive
as well, which only ours looks at: it then calls iwd2r's own
gamepad::SampleWorld, left out of the stream.
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (0x4237a0 listing)
EXE_REINIT_OFF = 0xE0     # CChitin::m_bReInitializing (0x4237a3/0x4237d8)
EXE_ACTIVE_OFF = 0x48     # CChitin::m_bEngineActive
EXE_MH_OFF = 0x4980       # CBaldurChitin::m_cMessageHandler (0x4237ad lea)

CASE = {
    'name': 'CBaldurChitin::AsynchronousUpdate',
    'short': 'CBaldurChitin-AsynchronousUpdate',
    'exe': 0x4237A0,
    'ours': ('map', '?AsynchronousUpdate@CBaldurChitin@@UAEXIIIII@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x4B00,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'mh_au': 0x4EE020,
        'mh_au_ours': ('map', '?AsynchronousUpdate@CMessageHandler@@QAEXXZ'),
        'mh_post': 0x4F7110,
        'mh_post_ours': ('map', '?PostAsynchronousUpdate@CMessageHandler@@QAEXXZ'),
        'sample_ours': ('map', '?SampleWorld@gamepad@platform@@YAXXZ'),
        'ch_au': 0x78F0E0,
        'ch_au_ours': ('map', '?AsynchronousUpdate@CChitin@@UAEXIIIII@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    reinit_rel, active_rel = EXE_REINIT_OFF, EXE_ACTIVE_OFF
    if side == 'ours':
        import layout
        # m_bReInitializing is CChitin's own member; CChitin is the first
        # (only) base of CBaldurChitin, so the class-relative offset is the
        # this-relative one (exe reads [esi+0xE0] on the CBaldurChitin this)
        chitin = layout.our_offsets(pdb, 'CChitin')
        reinit_rel, active_rel = chitin['m_bReInitializing'][0], chitin['m_bEngineActive'][0]

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    names = ('nTimerID', 'uMsg', 'dwUser', 'dw1', 'dw2')
    ablocks = []
    for nm in names:
        b = blk_alloc(4)
        ablocks.append((nm, b, 4, 'val'))
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, ablocks)
    for nm, val in zip(names, (inp['a0'], inp['a1'], inp['a2'],
                               inp['a3'], inp['a4'])):
        m.set_arg(nm, 0, struct.pack('<I', val))

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(this + reinit_rel, bytes([inp['reinit'] & 0xFF]))
    m.uc.mem_write(this + active_rel, struct.pack('<I', inp['active']))

    # -- stubs -------------------------------------------------------------
    # CMessageHandler::AsynchronousUpdate / PostAsynchronousUpdate: 0-arg
    # thiscall on the m_cMessageHandler subobject (exe this+0x4980 / ours
    # this+0x49A4 -- receiver lane masked, see header)
    m.add_stub({'name': 'CMessageHandler::AsynchronousUpdate', 'kind': 'code',
                'addr': a('mh_au'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CMessageHandler::PostAsynchronousUpdate',
                'kind': 'code',
                'addr': a('mh_post'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [0], 'default': {'ret': 0}})
    if side == 'ours':      # iwd2r's own call, left out of the stream
        m.add_stub({'name': 'gamepad::SampleWorld', 'kind': 'code',
                    'addr': addrs['sample_ours'], 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'action': lambda _m, _raw: (0, None)})
    # CChitin::AsynchronousUpdate: the 5-arg verbatim forward -- receiver is
    # this ('this' token both sides); all five arg lanes recorded
    m.add_stub({'name': 'CChitin::AsynchronousUpdate', 'kind': 'code',
                'addr': a('ch_au'), 'conv': 'thiscall', 'nargs': 5,
                'pop': 20, 'default': {'ret': 0}})
    return m


W = dict(reinit=0, active=0, a0=0x1A2B3C01, a1=0x03020100, a2=0x55667788,
         a3=0x99AABBCC, a4=0xDDEEFF01)

SETS = {
    # flag 0: MH::AU -> 5-arg forward -> MH::Post, arg sentinels pin the order
    'full': dict(W),
    # flag 1: both CMessageHandler calls gated off; only the forward runs
    'reinit': dict(W, reinit=1, a0=0x11111111, a1=0x22222222,
                   a2=0x33333333, a3=0x44444444, a4=0x55555555),
    'active': dict(W, active=1),
    'active-reinit': dict(W, active=1, reinit=1),
}
