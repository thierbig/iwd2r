"""0x547980 CSearchBitmap::~CSearchBitmap(), differential emu.

118 bytes: SEH frame; NULL-guarded delete of [esi+0xBA] m_pDynamicCost
(test 0x5479A4 / je 0x5479B9 @0x5479AE / push eax; call 0x7FC984
operator delete; add esp,4 @0x5479B0-0x5479B6) -- NO store back to
[esi+0xBA]; then the unconditional base/member teardown at +0xC6
(critSect): vtable store 0x5479C3, DeleteCriticalSection via IAT
[0x8472D0] on esi+0xCE @0x5479C9, ~CSyncObject 0x7E6C89 on esi+0xC6
@0x5479D1, ~CVidBitmap 0x7B2DB0 on esi @0x5479E0; SEH pop; ret
@0x5479F5.  Ours (src/CSearchBitmap.cpp ~CSearchBitmap) had one extra
store the exe never makes -- m_pDynamicCost = NULL after the delete --
removed by c6d4f0690; the compiled body (ours 0x7CFFD0) now sizes the
same delete through ILT 0x404B33 -> ??3@YAXPAXI@Z and tail-jmps the
teardown (ILT 0x41D58E -> ??1CVidBitmap 0x817D30); ours' CCritical-
Section compat shim frees its own +0xCA heap block instead of calling
DeleteCriticalSection, so those teardown leaves are inline_ok stubs --
the write lane and final state carry the comparison.  vptr_norm zaps
the dtor's vtable store on both sides (exe 0x5479C3 / ours 0x7CFFFA).

Sets: NULL m_pDynamicCost (no delete), live m_pDynamicCost (the
guarded delete), and a this filled with 0xAA under a live pointer --
post-fix neither side writes the object, which pins the row's finding
(no stray member stores).  UNDRIVEN: none -- every arm reachable.
"""

from pathlib import Path

CASE = {
    'name': 'CSearchBitmap::~CSearchBitmap',
    'short': '~CSearchBitmap()',
    'exe': 0x547980,
    'ours': ('map', '??1CSearchBitmap@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CSearchBitmap',
    'this_size': 0xF4,
    'members': ('m_pDynamicCost',),
    'field_mapped': False,
    'extra': {
        'del': 0x7FC984,
        'del_ours': ('map', '??_V@YAXPAX@Z'),
        'sdel_ours': ('map', '??3@YAXPAXI@Z'),
        'dtorbmp_orig': 0x7B2DB0,
        'dtorbmp_ours': ('map', '??1CVidBitmap@@QAE@XZ'),
        'dtorcs': 0x7E6C89,          # exe ~CSyncObject, orig-side only
        'dcs': 0x8472D0,             # exe DeleteCriticalSection IAT slot
    },
    'returns': 'void',
    'vptr_norm': True,
}

EXE_OFFS = {'m_pDynamicCost': 0xBA}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        og = layout.our_offsets(pdb, 'CSearchBitmap')
        offs = {k: og[k][0] for k in EXE_OFFS}
    else:
        offs = EXE_OFFS               # exe-frozen, cited in the docstring

    this = blk_alloc(CASE['this_size'])

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    if inp.get('fill'):
        m.set_this(0, b'\xaa' * CASE['this_size'])

    if inp.get('m_pDynamicCost'):
        m.uc.mem_write(this + offs['m_pDynamicCost'],
                       struct.pack('<I', blk_alloc(1)))

    # paired: exe plain operator delete (cdecl, 1 arg, caller pops) vs
    # ours sized delete (cdecl, 2 args, caller pops) -- c43d590 pattern.
    # inline_ok: ours may delete its critSect shim block too (exe never
    # does), so the call count can differ per side; the free itself and
    # the write lane carry the comparison.
    m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr':
                addrs['del' if side == 'orig' else 'del_ours'],
                'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'action': 'free', 'inline_ok': True})
    if side == 'ours':
        # the lock's own block, a scalar delete
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['sdel_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'free',
                    'inline_ok': True})

    # paired compared: exe calls the base dtor (0x5479E0), ours tail-jmps
    # it through ILT 0x41D58E -- same single event either way.
    m.add_stub({'name': 'CVidBitmap::~CVidBitmap', 'kind': 'code', 'addr':
                addrs['dtorbmp_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})

    if side == 'orig':
        # exe-only teardown leaves (ours' shim teardown differs by
        # design -- see docstring); single-side stubs need inline_ok.
        m.add_stub({'name': '~CSyncObject', 'kind': 'code', 'addr':
                    addrs['dtorcs'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat', 'addr':
                    addrs['dcs'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True})
    return m


SETS = {
    'sb-null': {},
    'sb-live': dict(m_pDynamicCost=1),
    'sb-filled': dict(m_pDynamicCost=1, fill=True),
}
