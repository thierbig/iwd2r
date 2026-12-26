"""emu case 0x4C7600 CGameJournal::sub_4C7600.

Static cdecl journal text-wrap helper (FILE* stream, const CString&
sString), void return, single caller CGameJournal::Save (exe 0x4C79F0,
pefile E8 scan).  Copies the input, then loops: take the next <=70-char
slice (Mid(index, 70)); if it holds '\\n' truncate there and
fprintf("%s\\n"); else if the slice is shorter than 70 fputs it and
break; else split at the last ' ' (ReverseFind), truncate there,
fprintf("%s\\n"), and advance index by pos+1.

Waivers:

1. Copy-ctor + Mid stubbed (allocation-touching MFC bodies are not
   runnable here: exe CString::CString(const CString&) 0x7FC98F on a
   locked fixture blob goes InitCopy/AllocBuffer, exe Mid 0x7FA960
   AllocBuffer -- machine.py heap design note; ours would realloc +
   free() the bump blob in compat/mfc_string.cpp).  cc = machine.py
   'assign_ecx' deref (share the source's chars pointer, 5840E0
   precedent); Mid = sret stub ('ret': 'arg0') whose rets_writes plant
   the sim-predicted slice chars pointer into the caller's sret slot at
   identical BLK addresses, in call order.  Both inline_ok: the sret
   slot is a per-side stack address (exe recycles its incoming stream
   arg slot, `lea edx,[esp+0x34]` listing 0x4c764c; ours recycles the
   incoming sString arg slot, `lea eax,[ebp+0xc]` listing 0x59536b) so
   the recorded arg0 can never compare EQUAL.  The wrap algorithm is
   still pinned end-to-end through data flow: the midp the stub hands
   back is what GetLength ([ptr-8], exe 0x4c7687 / ours 0x59538d), the
   SetAt store target, and the recorded fprintf/fputs char pointer all
   read -- a side calling Mid a different number of times or slicing
   differently produces different fprintf/fputs tokens and state_diff
   bytes.
2. Find/ReverseFind stubbed with sim-scripted rets (c5840E0 precedent:
   the exe's CRT-backed search helpers fault in the emu on unmapped CRT
   tables).  One recorded call per loop iteration, rets consumed in
   order, terminal -1 included (the arm gate needs it); the return
   value drives the arm selection, which is visible through the
   compared fprintf-vs-fputs stream.  Receivers are the per-side sLine
   temp -> arg_masks [0, None] (receiver masked, the pushed '\\n'/' '
   literal compared).
3. SetAt asymmetry: exe CALLS CString::SetAt 0x7FD114 per truncation
   (listings 0x4c7677/0x4c76a0; real body = `mov eax,[esi];
   mov byte [eax+edx],cl; ret 8` verified at 0x7fd114) while ours
   INLINES the identical store (`mov byte [esi+ecx],0`, listings
   0x595376/0x5953a2).  The stub stands in on both sides with the new
   machine.py action 'set_at' (byte [([ecx])+arg0] = arg1, recorded) --
   ours' stub is never invoked because ours' call site is inlined, and
   ours' inline store records exactly the bytes the exe stub records, so
   state_diff carries the truncation.  inline_ok keeps the one-sided
   call out of the compared stream.
4. fprintf/fputs CRT substitution (c5EFCC0 waiver 1): exe FUN_007e89c1 /
   FUN_007e8973 vs ours' capture-layer _fprintf (map symbol, reached
   through the incremental-link thunk 0x413ac5) and the ucrt fputs IAT
   (call [0x1033e58]).  The fmt literal lives in each image's own rdata
   (exe 0x8ab1f8, ours 0xc4ab4c, both "%s\\n") -> arg_cstr deref
   compares content; the chars pointer arg (arg2/arg0) is the planted
   midp, identical BLK address both sides, raw-compared.  fputs fires
   only on the short no-newline arm and is the break fingerprint.
5. CString dtor inline_ok both sides (exe CString_Destruct 0x7fcc1a at
   0x4c76c4/0x4c76e7/0x4c76f8, ours through thunk 0x420261): the COW
   release path is not runnable and the per-arm counts can differ;
   truncation is pinned by the recorded set_at bytes instead.
6. SEH frames on both sides (exe scope table 0x813ae0; ours
   __ehhandler$) with per-side frame layouts -- frame normalization as
   4AB370 waiver 7; ours' /GS cookie check left unstubbed (4AB370
   waiver 6 precedent).
7. ReverseFind == -1 UB arm (a >=70-char window with no ' ' and no
   '\\n') is documented, NO set: SetAt(-1) writes one byte before the
   blob identically on both sides, but index += pos+1 re-enters the
   loop with the same index -- an infinite loop -- so the emu cap would
   end both sides at an arbitrary instruction, not at a comparable
   state.  Kept out by construction.
8. Set coverage: newline inside the first window ('\\n'-fprintf arm +
   loop continues), newline at exactly offset 69 of a full 70-char
   window (fprintf without reaching the <70 gate), short no-newline
   fputs+break, a 129-char no-newline string wrapping through TWO
   ReverseFind splits (len==70 gate taken twice) then a short fputs
   tail, a 210-char = 3x70 exact-multiple string wrapping through THREE
   splits (both boundary flavors of the <70 gate), and the empty string
   (loop never entered: no Mid, no emit, dtor-only).
"""

import struct

# exe listing constants (0x4C7600 listing, /tmp/t116/dis-4C7600.txt).
EXE_CC = 0x7FC98F      # CString::CString(const CString&)
EXE_MID = 0x7FA960     # CString::Mid(int, int)
EXE_FIND = 0x7FD095    # CString::Find(TCHAR)
EXE_RFIND = 0x7FAB40   # CString::ReverseFind(TCHAR)
EXE_SETAT = 0x7FD114   # CString::SetAt(int, TCHAR)
EXE_FPRINTF = 0x7E89C1  # CRT format-and-emit
EXE_FPUTS = 0x7E8973   # CRT string emit
EXE_CTD = 0x7FCC1A     # CString_Destruct

CASE = {
    'name': 'CGameJournal::sub_4C7600',
    'short': 'journal text wrap: <=70-char Mid slices; \\n -> truncate + '
             'fprintf "%s\\n"; short tail -> fputs + break; else split at '
             'last space (ReverseFind) + fprintf; static cdecl '
             '(FILE*, const CString&)',
    'exe': 0x4C7600,
    'ours': ('map',
             '?sub_4C7600@CGameJournal@@SAXPAU_iobuf@@ABVCString@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'cc': EXE_CC,
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'mid': EXE_MID,
        'mid_ours': ('map', '?Mid@CString@@QBE?AV1@HH@Z'),
        'find': EXE_FIND,
        'find_ours': ('map', '?Find@CString@@QBEHD@Z'),
        'rfind': EXE_RFIND,
        'rfind_ours': ('map', '?ReverseFind@CString@@QBEHD@Z'),
        'setat': EXE_SETAT,
        'setat_ours': ('map', '?SetAt@CString@@QAEXHD@Z'),
        'fprintf': EXE_FPRINTF,
        'fprintf_ours': ('map', '_fprintf'),
        'fputs': EXE_FPUTS,
        'fputs_ours': ('import', 'fputs'),
        'ctd': EXE_CTD,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}


def _sim(text):
    """One Python model of the wrap loop, scripted into both stubs."""
    s = text.decode('latin1')
    n = len(s)
    out = dict(slices=[], find_rets=[], rfind_rets=[], fprints=[], fputs=[])
    index = 0
    while index < n:
        sl = s[index:index + 70]
        out['slices'].append(sl.encode('latin1'))
        pos = sl.find('\n')
        out['find_rets'].append(pos)
        if pos != -1:
            out['fprints'].append(sl[:pos].encode('latin1'))
            index += pos + 1
        elif len(sl) < 70:
            out['fputs'].append(sl.encode('latin1'))
            break
        else:
            pos = sl.rfind(' ')
            out['rfind_rets'].append(pos)
            out['fprints'].append(sl[:pos].encode('latin1'))
            index += pos + 1
    return out


def build(side, inp, pe, addrs, ctx):
    import machine as mmod
    from machine import Machine, blk_alloc

    sim = _sim(inp['text'])
    n = len(inp['text'])

    # same blk_alloc sequence on both sides -> identical block addresses
    mmod.BLK_PTR[0] = mmod.BLK_LO
    dummy = blk_alloc(0x10)
    streamblk = blk_alloc(4)
    obj = blk_alloc(4)
    blob = blk_alloc(25 + n)
    midp = [blk_alloc(25 + len(d)) for d in sim['slices']]

    m = Machine(side, pe, addrs[side], 'cdecl', dummy, 0x10,
                [('stream', streamblk, 4, 'ref'),
                 ('sString', obj, 4, 'ref')])

    def plant(ptr, data):
        # CStringData header {nRefs=1, nDataLength, nAllocLength=0x40}
        # 12 bytes before the chars (5840E0 pattern); GetLength reads
        # nDataLength at [chars-8] for real on both sides.
        m.uc.mem_write(ptr - 12, struct.pack('<iii', 1, len(data), 0x40)
                       + data + b'\0')

    m.uc.mem_write(obj, struct.pack('<I', blob + 12))
    plant(blob + 12, inp['text'])
    # 0x100 NUL padding past the terminator so a scanning read sees the
    # same zeros both sides (5840E0 pattern).
    if n:
        m.uc.mem_write(blob + 12 + n + 1, bytes(0x100))
    for d, p in zip(sim['slices'], midp):
        plant(p, d)

    # --- CString mechanism stubs (both sides, same names) ---
    m.add_stub({'name': 'cc', 'kind': 'code',
                'addr': addrs['cc' if side == 'orig' else 'cc_ours'],
                'conv': 'thiscall', 'action': 'assign_ecx', 'deref': True,
                'inline_ok': True, 'nargs': 1, 'pop': 4})
    m.add_stub({'name': 'dtor', 'kind': 'code',
                'addr': addrs['ctd' if side == 'orig' else 'ctd_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True, 'default': {'ret': 0}})

    def sret(name, key, ptrs, nargs):
        spec = {'name': name, 'kind': 'code',
                'addr': addrs[key if side == 'orig' else key + '_ours'],
                'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs,
                'ret': 'arg0',
                # receiver + sret slot are per-side stack -> mask; the
                # index/count args are the same constants -> compare.
                'arg_masks': [0, 0] + [None] * (nargs - 1),
                'inline_ok': True}
        if ptrs:
            spec['rets_writes'] = [[(0, [p])] for p in ptrs]
        else:
            spec['default'] = {'ret': 0}
        m.add_stub(spec)

    sret('mid', 'mid', midp, 3)

    fspec = {'name': 'find', 'kind': 'code',
             'addr': addrs['find' if side == 'orig' else 'find_ours'],
             'conv': 'thiscall', 'nargs': 1, 'pop': 4,
             'arg_masks': [0, None]}
    if sim['find_rets']:
        fspec['rets'] = list(sim['find_rets'])
    else:
        fspec['default'] = {'ret': -1}
    m.add_stub(fspec)

    rspec = {'name': 'rfind', 'kind': 'code',
             'addr': addrs['rfind' if side == 'orig' else 'rfind_ours'],
             'conv': 'thiscall', 'nargs': 1, 'pop': 4,
             'arg_masks': [0, None]}
    if sim['rfind_rets']:
        rspec['rets'] = list(sim['rfind_rets'])
    else:
        rspec['default'] = {'ret': -1}
    m.add_stub(rspec)

    # exe-only call (ours inlines the byte store); the stub performs and
    # records the identical store via the 'set_at' action (waiver 3).
    m.add_stub({'name': 'setat', 'kind': 'code',
                'addr': addrs['setat' if side == 'orig' else 'setat_ours'],
                'conv': 'thiscall', 'action': 'set_at',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'inline_ok': True})

    m.add_stub({'name': 'fprintf', 'kind': 'code',
                'addr': addrs['fprintf' if side == 'orig'
                              else 'fprintf_ours'],
                'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                'arg_masks': [None, None, None],
                'arg_cstr': [None, True, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'fputs',
                'kind': 'code' if side == 'orig' else 'iat',
                'addr': addrs['fputs' if side == 'orig' else 'fputs_ours'],
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [None, None],
                'arg_cstr': [True, None],
                'default': {'ret': 0}})
    return m


# waiver 8: the three arms, the 70-char boundary on both flavors, a
# multi-iteration wrap, and the empty input.
SETS = {
    'nl-early': dict(text=b'AB\nCD'),
    'nl-at-69': dict(text=b'X' * 69 + b'\n'),
    'short-nospace': dict(text=b'Hello World'),
    'long-split': dict(text=b'A' * 40 + b' ' + b'B' * 59 + b' ' + b'C' * 28),
    'long-exact': dict(text=b'a' * 29 + b' ' + b'b' * 69 + b' ' + b'c' * 69
                            + b' ' + b'd' * 40),
    'empty': dict(text=b''),
}
