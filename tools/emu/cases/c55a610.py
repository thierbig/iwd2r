"""0x55A610 IcewindCProjectileTargetMap::Service (vtable slot 0).

The service tick, read against 0x55A610-0x55A792:

- m_bDone (this+0x30 exe / +0x28 ours) equal to 1 returns at once;
- otherwise a positive m_serviceCountdown (> 0 signed) only runs the shared
  tail `m_serviceCountdown--`;
- when m_serviceCountdown < 1, the body calls GatherTargets virtually through
  vtable slot 1 ([eax+4]), passes the local scan map to CollectDueStrikes,
  passes the returned due list to Strike, tears both locals down, stores
  m_servicePeriod into m_serviceCountdown and runs the shared decrement.

The three callees have their own measured rows (GatherTargets world case, the
CollectDueStrikes/Strike cases) and are stubbed here, so this case measures
Service's own control flow, the vtable dispatch and the two member writes.
The local std::map and std::list layouts drift between VC6 and our MSVC, so:

- the GatherTargets stub hands the original's local map an empty VC6 tree
  (sentinel at map+4, size 0 at map+0xC, sentinel self-linked);
- the CollectDueStrikes stub hands the original an empty VC6 due list
  (sentinel pointer at list+4, sentinel self-linked; returned in eax as the
  caller passes it on to Strike);
- our side's local containers are never touched because its std::list /
  std::_Tree destructor helpers are stubbed inline_ok no-ops;
- the original's inlined empty-container teardown only calls operator_delete
  (sentinel), UnknownLock::Enter/Leave (0x7F9A11/0x7F9AAD, an inline_ok
  stub pair) and the 0x8E28C4 sentinel refcount, pre-planted at 2 so the dec
  leaves 1 and skips the 0x8E28C8 first-init read.

Members are field_mapped (our class packs the ExeMap to 8 bytes where VC6's
std::map is 0x10, a -8 drift after m_pOwner).
"""
import struct

CASE = {
    'name': 'IcewindCProjectileTargetMap::Service',
    'short': 'ProjTargetMap::Service',
    'exe': 0x55A610,
    'ours': ('map', '?Service@IcewindCProjectileTargetMap@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileTargetMap',
    'this_size': 0x38,
    'members': ('m_servicePeriod', 'm_serviceCountdown', 'm_bDone'),
    'field_mapped': True,
    'extra': {
        'collect_orig': 0x55A890,
        'collect_ours': ('map',
                         '?CollectDueStrikes@IcewindCProjectileTargetMap@@QAE?AV?$list@HV?$'
                         'allocator@H@std@@@std@@AAV?$map@HVCPoint@@U?$less@H@std@@V?$'
                         'allocator@U?$pair@$$CBHVCPoint@@@std@@@3@@3@@Z'),
        'strike_orig': 0x55AB20,
        'strike_ours': ('map', '?Strike@IcewindCProjectileTargetMap@@AAEXAAV?$list@H'
                        'V?$allocator@H@std@@@std@@@Z'),
        'del_orig': 0x7FC984,
        'ulk_orig': 0x7F9A11,
        'ulk2_orig': 0x7F9AAD,
        'ldt_ours': ('map', '??1?$list@HV?$allocator@H@std@@@std@@QAE@XZ'),
        'tdt_ours': ('map', '??1?$_Tree@V?$_Tmap_traits@HVCPoint@@U?$less@H@std@@V?$'
                     'allocator@U?$pair@$$CBHVCPoint@@@std@@@3@$0A@@std@@@std@@QAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vt = blk_alloc(0x10)
    nil = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.set_this(0, pack('<I', vt))                       # vtable
    m.set_this(off['m_servicePeriod'], pack('<I', inp['period']))
    m.set_this(off['m_serviceCountdown'], pack('<i', inp['countdown']))
    m.set_this(off['m_bDone'], bytes([inp['done']]))

    # slot 1 (offset +4) is GatherTargets on both sides; slot 0 is never
    # called, point it at the same stub.
    hook = STUB_PAGE + 0x810
    m.uc.mem_write(vt + 0, pack('<I', hook))
    m.uc.mem_write(vt + 4, pack('<I', hook))

    if side != 'ours':
        # VC6 map/list sentinel refcount (0x55A74D dec): 2 -> 1 skips the
        # first-init read of 0x8E28C8.
        m.uc.mem_write(0x8E28C4, pack('<I', 2))
        m.uc.mem_write(0x8E28C8, pack('<I', 0))

    def gather(mch, raw):
        # raw = [this, &scan_map]; the original's Service reads eax as the
        # map pointer; both map/list locals are supplied empty.
        if side != 'ours':
            smap = raw[1]
            mch.uc.mem_write(smap + 4, pack('<I', nil))    # _Myhead
            mch.uc.mem_write(smap + 0xC, pack('<I', 0))    # size
            mch.uc.mem_write(nil + 0, pack('<I', nil))
            mch.uc.mem_write(nil + 4, pack('<I', nil))
        return raw[1], None

    def collect(mch, raw):
        # raw = [this, &due_list, &scan_map]; original reads the due list
        # back through eax; empty list sentinel stored at list+4.
        if side != 'ours':
            dlist = raw[1]
            mch.uc.mem_write(dlist + 4, pack('<I', nil))
            mch.uc.mem_write(nil + 0, pack('<I', nil))
            mch.uc.mem_write(nil + 4, pack('<I', nil))
        return raw[1], None

    def strike(mch, raw):
        return 0, None

    def noop(mch, raw):
        return 0, None

    m.add_stub({'name': 'IcewindCProjectileTargetMap::GatherTargets',
                'kind': 'code', 'addr': hook, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': gather})
    m.add_stub({'name': 'IcewindCProjectileTargetMap::CollectDueStrikes',
                'kind': 'code', 'addr': addrs['collect_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'action': collect})
    m.add_stub({'name': 'IcewindCProjectileTargetMap::Strike',
                'kind': 'code', 'addr': addrs['strike_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': strike})
    if side != 'ours':
        # exe-only container teardown helpers (one-sided inline_ok)
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True, 'action': noop})
        m.add_stub({'name': 'UnknownLock_Enter', 'kind': 'code',
                    'addr': addrs['ulk_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'action': noop})
        m.add_stub({'name': 'UnknownLock_Leave', 'kind': 'code',
                    'addr': addrs['ulk2_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'action': noop})
    else:
        # ours' compiler-emitted local container destructors
        m.add_stub({'name': 'std::list<LONG>::~list', 'kind': 'code',
                    'addr': addrs['ldt_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'action': noop})
        m.add_stub({'name': 'std::_Tree<LONG,CPoint>::~_Tree', 'kind': 'code',
                    'addr': addrs['tdt_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'action': noop})
    return m


SETS = {
    'done-1': dict(done=1, countdown=3, period=10),
    'done-1-neg-countdown': dict(done=1, countdown=-1, period=10),
    'done-0-positive': dict(done=0, countdown=5, period=10),
    'done-0-one': dict(done=0, countdown=1, period=10),
    'done-0-zero': dict(done=0, countdown=0, period=10),
    'done-0-negative': dict(done=0, countdown=-1, period=7),
    'done-2-zero': dict(done=2, countdown=0, period=3),
}
