# Emulator case: CProjectileWallOfMoonlight::OnArrival (exe 0x5820B0) --
# the loop-sound start of the two stationary walls.  The exe folds ONE
# function onto both wall vtables (0x8514CC+0x70 and 0x851664+0x70 both
# hold 0x5820B0); ours spells two identical bodies (0x4016D0 ICF
# precedent) -- the case targets the moonlight one, the fire twin is the
# same text (c581ca0 covered its ctor).
#
# Shape (docs/evidence/5820B0.md): thiscall, 0 stack args.
#   if (field_2B2 != 0) { field_2B2 = 1; field_1DE = 1; return; }
#   -- early exit 0x5821F6 rewrites the byte to exactly 1 and raises
#   field_1DE; the sound is not touched.
#   m_loopSound.SetResRef(CResRef("ARE_P22"), TRUE, TRUE) -- the exe
#   inlines the whole CResHelper<CResWave,4>::SetResRef body at
#   0x5820C6-0x5821B2:
#     CResRef temp("ARE_P22")                       0x78A990 from 0x8AF610
#     inline 8-byte compare cResRef(this+0x31C) vs temp  0x5820D4-0x5820F4
#       equal -> 0x5821B2 (skip the whole helper body)
#     if pRes(+0x318) && cResRef != ""(0x8C5CF8)    0x78AB40
#        && bLoading(+0x314) -> CRes::CancelRequest 0x77E370 on pRes
#     if temp == "" (0x78ABB0) -> pRes=0 + op=(empty)   [dead: literal
#        temp is never "" -- both sides unreachable]
#     else GetResObject(&temp, 4 /*wave*/, TRUE)    0x786DF0 on
#        g_pChitin(0x8CF6D8)+0x542
#       hit: pRes=eax, bLoading=1, CRes::Request 0x77E610, op=(temp)
#       0x78AC30   miss: pRes=0, op=(empty) 0x78AD40
#   m_loopSound(+0x310).SetFireForget(1)            0x7A8F60
#   m_loopSound.SetChannel(0xF, m_pArea(+0xEA))     0x7AA4B0  (the
#     CProjectile shadow m_pArea at +0xEA, not CGameObject's +0x12)
#   m_loopSound.Play(m_pos.x(+6), m_pos.y(+0xA), 0, 0)  0x7A9DB0
#   latch: field_2B2 = 1 (bl), field_1DE = 1 (ebx); plain ret.
#
# Fixture policy:
#   - every callee is stubbed; the compared set proves the call grammar:
#     CResRef ctor, the gate compare/assign family, GetResObject (args
#     &temp/4/TRUE on g_pChitin+0x542; the per-set ret drives the hit and
#     miss branches), CRes::Request, CRes::CancelRequest (tripwire: fires
#     only in rerequest-cancel), and the three CSound calls whose args
#     carry the m_pos/m_pArea proofs.  The first compare needs NO stub on
#     the exe side -- the exe inlines the 8-byte compare (0x5820D4) and
#     the branch is driven by the preseeded cResRef bytes alone; ours'
#     VC2015 build may call the operators instead, so both directions
#     (??8/??9 ABV0/PBD) are stubbed on ours with complementary per-set
#     defaults that reproduce the exe's inline outcome whatever ours
#     chose.  Same for the two "" compares: exe op!= 0x78AB40 / op==
#     0x78ABB0 get defaults matching the preseeded (non-empty) bytes;
#     ours gets both ??9PBD (ret 1) and ??8PBD (ret 0).
#   - the CSound receivers are masked (arg_masks[0]): the loop-sound
#     embed drifts by name (exe +0x310, ours +0x30C -- our wall map is
#     4 bytes shorter, c5802b0/c581ca0 documented drift).  The ARGUMENTS
#     stay strictly compared: SetFireForget's 1, SetChannel's (0xF,
#     m_pArea sentinel) and Play's (x, y, 0, 0) come out of the wall's
#     m_pos/m_pArea preseeds, so a wrong ours-side read offset flips them.
#   - fixture offsets are exe-derived claims pinned from the
#     disassembly: embed +0x310 with inner bLoading/pRes/cResRef at
#     +0x314/+0x318/+0x31C (0x5821B2 / 0x582114 / 0x5820FA / 0x5820D8),
#     chitin->cDimm +0x542 (0x582166 add ecx,0x542 -- ours static_asserts
#     the same offset, CChitin.h:283), m_pos +6/+0xA and m_pArea +0xEA.
#     On ours the CSound-internal offsets are read from the build PDB
#     (layout.our_offsets 'CSound': bLoading/pRes/cResRef of the
#     CResHelper base) and the wall members through ctx['off'] -- no
#     ours-side numeric layout pins.
#   - the live stores the compared sets observe through the member
#     ranges: the latch (field_2B2 byte, field_1DE dword) on every set,
#     and on hit sets the pRes/bLoading stores into the sound embed
#     (the cResRef copy goes through the stubbed sret op= on both
#     sides, records dropped -- c5819b0 precedent).

import struct

CASE = {
    'name': 'CProjectileWallOfMoonlight::OnArrival',
    'short': 'WallOfMoonlight::OnArrival',
    'exe': 0x5820B0,
    'ours': ('map', '?OnArrival@CProjectileWallOfMoonlight@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileWallOfMoonlight',
    'this_size': 0x374,
    'members': ('field_2B2', 'field_1DE', 'm_loopSound', 'm_pos',
                'm_pArea'),
    'field_mapped': True,
    'vptr_norm': True,
    'image': [
        {'name': 'are_p22_literal',
         'orig': 0x8AF610,
         'ours': ('map', '??_C@_07CPOELDJD@ARE_P22@'),
         'size': 8},
    ],
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'crref_ctor_orig': 0x78A990,          # CResRef::CResRef(char const*)
        'crref_ctor_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
        'crref_ne_abv_ours': ('map', '??9CResRef@@QBEHABV0@@Z'),
        'crref_eq_abv_ours': ('map', '??8CResRef@@QBEHABV0@@Z'),
        'crref_ne_pbd_orig': 0x78AB40,        # op!= empty (char*)
        'crref_ne_pbd_ours': ('map', '??9CResRef@@QBEHPBD@Z'),
        'crref_eq_pbd_ours': ('map', '??8CResRef@@QBEHPBD@Z'),
        'crref_eq_abv_orig': 0x78ABB0,        # op== empty (CResRef)
        'crref_assign_abv_orig': 0x78AC30,    # op= (const CResRef&) sret
        'crref_assign_abv_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'crref_assign_pbd_orig': 0x78AD40,    # op= (const char*) sret
        'crref_assign_pbd_ours': ('map', '??4CResRef@@QAE?AV0@PBD@Z'),
        'getresobject_orig': 0x786DF0,
        'getresobject_ours': ('map',
                              '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'res_request_orig': 0x77E610,
        'res_request_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'res_cancel_orig': 0x77E370,
        'res_cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'snd_fireforget_orig': 0x7A8F60,
        'snd_fireforget_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'snd_setchannel_orig': 0x7AA4B0,
        'snd_setchannel_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'snd_play_orig': 0x7A9DB0,
        'snd_play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x40)                 # m_pArea sentinel (SetChannel arg)
    chitin = blk_alloc(0x1040)             # spans cDimm +0x542
    dimm = blk_alloc(0x100)
    resobj = blk_alloc(0x40)               # GetResObject hit result
    resobj2 = blk_alloc(0x40)              # preseeded stale pRes
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]

    # exe pins: sound embed +0x310, inner bLoading/pRes/cResRef at
    # +0x314/+0x318/+0x31C (see header).  ours: embed through ctx['off'],
    # the CSound-internal offsets through the build PDB (CResHelper base).
    if side == 'orig':
        inner_loading = 0x314
        inner_pres = 0x318
        inner_resref = 0x31C
    else:
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        cs = layout.our_offsets(pdb, 'CSound')
        embed = off['m_loopSound']
        inner_loading = embed + cs['bLoading'][0]
        inner_pres = embed + cs['pRes'][0]
        inner_resref = embed + cs['cResRef'][0]

    # arrival latch input + the sound embed state the helper reads:
    # a stale cResRef that differs from "ARE_P22" (or matches it for the
    # skip set), a stale pRes/bLoading pair for the cancel gate.
    m.set_this(off['field_2B2'], p('<B', inp['arrived']))
    # skip set (same=2): the temp CResRef is built by an inline_ok stub
    # that cannot populate it (stub writes target stack args, the temp
    # lives in ecx), so the exe's inline 8-byte compare sees the zeroed
    # frame slot -- an all-zero old cResRef is what makes it compare
    # equal (byte equality is all 0x5820D4-0x5820F4 test).  ours takes
    # the same branch through the complementary operator stubs below.
    m.set_this(inner_resref,
               b'ARE_P22\x00' if inp['same'] == 1 else
               (b'\0' * 8 if inp['same'] == 2 else b'ZZZZZZZ\x00'))
    m.set_this(inner_pres, p('<I', resobj2 if inp['pre_res'] else 0))
    m.set_this(inner_loading, p('<I', inp['pre_loading']))
    m.set_this(off['m_pos'], p('<II', inp['x'], inp['y']))
    m.set_this(off['m_pArea'], p('<I', area))
    # g_pChitin -> cDimm (+0x542, static_assert'd on ours too, CChitin.h:283)
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))
    m.uc.mem_write(chitin + 0x542, p('<I', dimm))

    def st(name, orig=None, ours=None, **spec):
        a = orig if side == 'orig' else ours
        if a is not None:
            m.add_stub(dict({'name': name, 'kind': 'code', 'addr': a},
                            **spec))

    # CResRef temp("ARE_P22"); the src operand is a per-image literal
    st('cresref_ctor', addrs['crref_ctor_orig'], addrs['crref_ctor_ours'],
       conv='thiscall', nargs=1, pop=4, inline_ok=True, ret='ecx',
       default={'ret': 0})
    # the first compare: exe inlines it (0x5820D4, branch driven by the
    # preseeded bytes); ours may call the operators -- both directions
    # stubbed with complementary per-set defaults (see header)
    st('resref_cmp_same_ne', ours=addrs['crref_ne_abv_ours'],
       conv='thiscall', nargs=1, pop=4, inline_ok=True,
       default={'ret': 0 if inp['same'] else 1})
    st('resref_cmp_same_eq', ours=addrs['crref_eq_abv_ours'],
       conv='thiscall', nargs=1, pop=4, inline_ok=True,
       default={'ret': 1 if inp['same'] else 0})
    # the cancel gate compare (old cResRef vs ""): preseeded bytes are
    # non-empty on every set that reaches it
    st('resref_cmp_empty', addrs['crref_ne_pbd_orig'],
       addrs['crref_ne_pbd_ours'], conv='thiscall', nargs=1, pop=4,
       inline_ok=True, default={'ret': 1})
    st('resref_cmp_empty', ours=addrs['crref_eq_pbd_ours'],
       conv='thiscall', nargs=1, pop=4, inline_ok=True, default={'ret': 0})
    # temp vs empty: temp is the "ARE_P22" literal -> non-empty branch
    # on both sides (the 0x58213B clear path is dead with a fixed literal)
    st('resref_cmpeq_temp_empty', addrs['crref_eq_abv_orig'],
       conv='thiscall', nargs=1, pop=4, inline_ok=True, default={'ret': 0})
    # the sret assigns (hidden return ptr pushed last; src per-image)
    st('resref_assign_abv', addrs['crref_assign_abv_orig'],
       addrs['crref_assign_abv_ours'], conv='thiscall', nargs=2, pop=8,
       inline_ok=True, ret='arg0', default={'ret': 0})
    st('resref_assign_pbd', addrs['crref_assign_pbd_orig'],
       addrs['crref_assign_pbd_ours'], conv='thiscall', nargs=2, pop=8,
       inline_ok=True, ret='arg0', default={'ret': 0})
    # the ARE_P22 request chain; the per-set ret drives hit/miss
    st('getresobject', addrs['getresobject_orig'], addrs['getresobject_ours'],
       conv='thiscall', nargs=3, pop=12,
       default={'ret': resobj if inp['hit'] else 0})
    st('res_request', addrs['res_request_orig'], addrs['res_request_ours'],
       conv='thiscall', nargs=0, pop=0, default={'ret': 0})
    # tripwire: fires only in rerequest-cancel (stale pRes + bLoading
    # + non-empty old resref); the other sets keep pRes NULL
    st('res_cancel', addrs['res_cancel_orig'], addrs['res_cancel_ours'],
       conv='thiscall', nargs=0, pop=0, default={'ret': 0})
    # the CSound embed calls; receivers masked (embed drift, see header),
    # args strict -- SetFireForget's 1, SetChannel's (0xF, m_pArea), and
    # Play's (x, y, 0, 0) read out of the wall preseeds
    st('CSound::SetFireForget', addrs['snd_fireforget_orig'],
       addrs['snd_fireforget_ours'], conv='thiscall', nargs=1, pop=4,
       arg_masks=[0, None], default={'ret': 0})
    st('CSound::SetChannel', addrs['snd_setchannel_orig'],
       addrs['snd_setchannel_ours'], conv='thiscall', nargs=2, pop=8,
       arg_masks=[0, None, None], default={'ret': 0})
    st('CSound::Play', addrs['snd_play_orig'], addrs['snd_play_ours'],
       conv='thiscall', nargs=4, pop=16,
       arg_masks=[0, None, None, None, None], default={'ret': 0})
    return m


SETS = {
    # fresh wall: differ branch, GetResObject hit -> pRes stored,
    # bLoading=TRUE, Request, cResRef temp assign, all three sound calls
    'first-arrival-hit': dict(arrived=0, same=0, pre_res=0, pre_loading=0,
                              hit=1, x=0x2A, y=0x13),
    # fresh wall, missing resource: pRes=0 + empty assign (no Request)
    'first-arrival-miss': dict(arrived=0, same=0, pre_res=0, pre_loading=0,
                               hit=0, x=0x7FFF, y=0xFFFF),
    # stale load in flight: CancelRequest fires before the re-request
    'rerequest-cancel': dict(arrived=0, same=0, pre_res=1, pre_loading=1,
                             hit=1, x=0x11223344, y=0x55667788),
    # embed resref compares equal (all-zero, see the preseed note): the
    # whole helper body is skipped, the sound calls + latch still run
    'resref-equal-skip': dict(arrived=0, same=2, pre_res=0, pre_loading=0,
                              hit=1, x=0xFFFF, y=0x8000),
    # already arrived (7): rewritten to exactly 1, field_1DE raised,
    # sound untouched (no calls at all)
    'second-arrival-early': dict(arrived=7, same=0, pre_res=0,
                                 pre_loading=0, hit=1, x=0, y=0),
    # the two halves of the cancel gate's bLoading test (0x582114 je
    # 0x582129), each reached without the other: a stale pRes whose load
    # flag is clear, and a set flag without a pRes -- neither cancels,
    # both go straight to the re-request (hit -> Request + pRes store)
    'stale-res-not-loading': dict(arrived=0, same=0, pre_res=1,
                                  pre_loading=0, hit=1, x=0x315, y=0x420),
    'loading-flag-no-res': dict(arrived=0, same=0, pre_res=0,
                                pre_loading=1, hit=0, x=0x2B, y=0x5D),
}
