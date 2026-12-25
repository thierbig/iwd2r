"""Differential emulation cases, one module per function, named by its
address in the original iwd2.exe, in lower-case hex (c5fbe70.py -> 0x5FBE70).

Contract (see run.py):
  CASE    declarative table: exe address, our function's map name, calling
          convention, `this` class + size for layout.py, required member
          names, and per-site address specs.  Nothing on our side may be a
          build-specific constant (fix 2): a spec is int (vanilla literal /
          shared constant), str or ('map', name) (resolved through
          truth._map_matches; ILT-thunked calls are caught by hooking the
          map-named body), ('import', 'dll!symbol') (IAT slot from our PE
          import table), or [spec, ...] for multi-site hooks.  Absence or
          ambiguity is a clean per-case ERROR 'not in this build: <name>'.
          Optional pdb_sizeof: our-side sizeof used to pick the right full
          class record when stale TUs leave duplicates in the PDB (the
          default first-wins pick can disagree with the linked codegen).
          Optional strings -- the string lane, for members that are the
          exe's VC6 TString and our x86 std::string (same chars, different
          shape, so every store that builds one DIFFs on representation):
          [{'orig': this-offset of the TString m_pData pointer,
            'ours': this-offset of the std::string}, ...], each offset in
          its own side's layout (the TString is the 16 bytes around the
          pointer: m_pData +4, m_nLen +8, m_nRes +0xC of the object; the
          std::string is 24 bytes).  run_case decodes each member from the
          side's emulated memory after the run and compares CONTENT; unequal
          content is a DIFF with a `string <orig>/<ours>: orig=b'..'
          ours=b'..'` line, and the stores into the string object and its
          backing heap block are dropped from the write lists before the
          write-seq / final-state comparison (machine.py, string lane).
          Name every string member the function assigns or default-constructs;
          name nothing else.  A named member that ONE side stored into and
          the other never touched is a DIFF whatever the content says (the
          zeroed emu `this` decodes as the empty string exactly like a
          constructed one).
  build(side, inp, pe, addrs, ctx) -> machine.Machine
          addrs: {'orig': VA, 'ours': VA, **CASE['extra'] resolved}
          ctx:   {'off': {side: {member: offset}}, 'sent': machine.SENT,
                  'field_map': {exe_off: ours_off} | None}
  SETS    {name: input dict} in run order; include edge values.

Modules must stay importable without Unicorn (import machine inside build)
so tests/test_emu.py can validate the declarative tables on any interpreter.
"""

# Sentinel object addresses (inputs; never dereferenced by stubs).  They
# mirror machine.SENT (BLK_LO = 0x12000000 + 0x18000/0x19000/0x1A000); restated
# here so case modules and their SETS stay importable without Unicorn.
# tests/test_emu.py cross-checks the two under the emulation venv.
BLK_LO = 0x12000000
SENT = {'anim': BLK_LO + 0x18000, 'shadow': BLK_LO + 0x19000, 'vidcell': BLK_LO + 0x1A000}
