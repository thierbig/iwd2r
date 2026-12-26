"""0x585380 IcewindMisc::sub_585380 -> CGameEffect* [static].  CGE gate A.

Thin CreateEffectDamage forwarder (end 0x5853AC, cdecl, 6 stack args,
returns eax).  Loads its args into eax/ecx/edx with esp-shifted reads
while pushing the earlier loads, so the callee receives:
  arg1 pObject      <- [orig+0x04]  (reloaded after 5 pushes, 0x585397)
  arg2 dwFlags      <- literal 0x400000 (0x58539d)  -- THE file constant
  arg3 numDice      <- [orig+0x08]  (0x585392)
  arg4 diceSize     <- [orig+0x0C]  (0x58538d)
  arg5 effectAmount <- [orig+0x10]  (0x585388, LONG)
  arg6 spellLevel   <- [orig+0x14]  (0x585384, BYTE)
  arg7 savingThrow  <- [orig+0x18]  (0x585380)
then `call 0x585440` (0x5853a3), `add esp,0x1c` (0x5853a8), `ret`.
Matches ours sub_585380 (src/IcewindMisc.cpp): the same 6-arg forwarder
with 0x400000.

Wrapper doctrine (Task 204): CreateEffectDamage is a same-named stub on
both sides (exe 0x585440 / ours ('map', ...), cdecl nargs 7 pop 0,
default ret = planted efx anchor), so the compared surface is the
recorded 7-arg call stream (per-set distinct sentinels prove the full
forwarding incl. the constant flags lane) plus the returned anchor.
spellLevel stays <= 0xFF in every set so exe's full-dword re-push and
ours' zero-extended re-push record identically.
"""

import struct

CASE = {
    'name': 'IcewindMisc::sub_585380',
    'short': 'sub_585380',
    'exe': 0x585380,
    'ours': ('map', '?sub_585380@IcewindMisc@@SAPAVCGameEffect@@PAVCGameObject@@IIHEI@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x100,         # fake pObject1 blob (arg1 + state anchor)
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'vptr_norm': False,
    'extra': {
        'ced_orig': 0x585440,
        'ced_ours': ('map', '?CreateEffectDamage@IcewindMisc@@SAPAVCGameEffect@@PAVCGameObject@@IIIHEI@Z'),
    },
}

_DWFLAGS = 0x400000  # exe literal at 0x58539d


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    pobj1 = blk_alloc(0x100)    # fake object for set obj=1 (state anchor)
    pobj2 = blk_alloc(0x100)    # fake object for set obj=2
    efx = blk_alloc(0x40)       # stubbed callee's fixed return anchor
    cells = blk_alloc(24)       # 6 scalar/ptr arg cells

    m = Machine(side, pe, addrs[side], 'cdecl', pobj1, 0x100,
                [('pObject', cells, 4, 'val'),
                 ('numDice', cells + 4, 4, 'val'),
                 ('diceSize', cells + 8, 4, 'val'),
                 ('effectAmount', cells + 12, 4, 'val'),
                 ('spellLevel', cells + 16, 4, 'val'),
                 ('savingThrow', cells + 20, 4, 'val')])
    objs = (pobj1, pobj2)
    m.uc.mem_write(cells, pack('<IIIIII', objs[inp['obj'] - 1],
                               inp['nd'], inp['ds'], inp['ea'] & 0xFFFFFFFF,
                               inp['sl'], inp['st']))

    m.add_stub({'name': 'IcewindMisc::CreateEffectDamage', 'kind': 'code',
                'addr': addrs['ced_' + side], 'conv': 'cdecl',
                'nargs': 7, 'pop': 0, 'default': {'ret': efx}})
    return m


_BASE = dict(obj=1, nd=0, ds=0, ea=0, sl=0, st=0)

SETS = {k: dict(_BASE, **v) for k, v in {
    # typical in-game damage packet.
    's1-typical':   dict(obj=1, nd=2, ds=6, ea=10, sl=3, st=16),
    's2-all-zero':  dict(obj=1, nd=0, ds=0, ea=0, sl=0, st=0),
    # negative LONG effectAmount, second object anchor.
    's3-negative':  dict(obj=2, nd=1, ds=4, ea=-25, sl=1, st=0),
    # extremes: max-byte spellLevel, full-range savingThrow.
    's4-extremes':  dict(obj=2, nd=10, ds=20, ea=999, sl=255, st=0x7FFFFFFF),
}.items()}
