-- iwd2r's bootstrap for the IEex Lua, in place of M__IEex.lua and
-- IEex_Async.lua (Bubb and the IWD2EE team). ieex/runtime.cpp runs it once
-- in each of the two states, with iwd2r_state = "sync" (the main thread's)
-- or "async" (the game thread's).
--
-- IEex.dll gives Lua six functions and the *_Patch.lua files assemble the
-- rest as x86 code. Here every native is bound before this file runs, so
-- only the state files are loaded, in M__IEex.lua's order. What a patch file
-- hooks in the exe is a seam in iwd2r's source (src/Iwd2eeSeam.h).

-- The edits in ieex_override/ (mod/iwd2ee/EDITS.tsv) test this.
IEex_iwd2r = true

dofile("override/IEex_Common_State.lua")

-- The labels the state files use, which the loader and the patch files
-- defined: the allocator and the loader's imports, IEexHelper's exports,
-- and the engine functions IEex keeps reachable under a name after it
-- replaced them (they are not replaced here).
for name, address in pairs(IEex_AddressList()) do
	IEex_DefineAssemblyLabel(name, address)
end
for name, address in pairs(IEex_Helper_ExportFunctions()) do
	IEex_DefineAssemblyLabel(name, address)
end
IEex_DefineAssemblyLabel("CGameSprite::GetFeatCount", 0x762E20)          -- IEex_Core_State.lua:872
IEex_DefineAssemblyLabel("CGameSprite::SetFeatCount", 0x762890)          -- IEex_Core_State.lua:833
IEex_DefineAssemblyLabel("CGameSprite::MeetsFeatRequirements", 0x763200) -- IEex_Core_State.lua:932

if iwd2r_state == "sync" then
	IEex_InSyncState = true
else
	IEex_InAsyncState = true
	-- IEex_ThreadBridge needs no IEex_Bridge.lua to exist: its own
	-- InitBridgeFromTable keeps what is there. IEex_Async.lua does the same.
	IEex_Helper_SetBridge("IEex_ThreadBridge", "Async", IEex_GetCurrentThread())
end

-- An install older than the Lua here (3.3.3 and before) lacks names the
-- newer rules read. The release's own values stand in; the install's file,
-- which IEex_IWD2_State.lua loads, replaces every one it has.
dofile("shipped/IEex_TRA.LUA")
dofile("shipped/IEex_WEIDU.LUA")

dofile("override/IEex_IWD2_State.lua")

-- What IEex_Opcode_Patch.lua:399 registers beside its hooks: the list of
-- opcode 502 effects a creature's stats carry.
if iwd2r_state == "sync" then
	IEex_RegisterLuaStat({
		["init"] = "IEex_ScreenEffectsStats_Init",
		["reload"] = "IEex_ScreenEffectsStats_Reload",
		["copy"] = "IEex_ScreenEffectsStats_Copy",
	})
end

-- What IEex_WriteDelayedPatches (IEex_Core_State.lua:756) does beside its
-- machine code: the feats that B3FEAT gives are in the stats too.
if iwd2r_state == "sync" then
	IEex_RegisterLuaStat({
		["init"] = "IEex_FeatStat_Init",
		["reload"] = "IEex_FeatStat_Reload",
		["copy"] = "IEex_FeatStat_Copy",
	})
end
function iwd2r_NumFeats()
	return IEex_NEW_FEATS_SIZE
end

-- The options menu is iwd2r's own (ieex/ui_options.cpp). This is the one switch
-- of it that a rule here reads: IEex_Extern_CheckItemUsable.
function iwd2r_SetNoArmorInCombat(on)
	IEex_Helper_SetBridge(IEex_Helper_GetBridge("IEex_Options", "options"), "preventEquippingArmorDuringCombat", on ~= 0)
end

-- The lines of the record screen. IEex_Extern_OnUpdateRecordDescription goes
-- through the engine's list of them; here they come as one text and go back
-- as one, each with what became of it: "=" nothing, "-" gone, "+" and the new
-- line. The four functions it uses on that list work on the table meanwhile.
local record_line = IEex_Malloc(0x8)
function iwd2r_RecordLines(screen, sprite, panel, text)
	local list, first = -1, 0x7F000000
	local lines, results = {}, {}
	for line in text:gmatch("([^\n]*)\n") do
		lines[#lines + 1] = line
		results[#results + 1] = "="
	end
	local names = {"IEex_IterateCPtrListNode", "IEex_ReadString", "IEex_CString_Set", "IEex_RemoveEntryFromCPtrList"}
	local old = {}
	for _, name in ipairs(names) do old[name] = _G[name] end
	local current = 0
	IEex_IterateCPtrListNode = function(pList, func)
		if pList ~= list then return old.IEex_IterateCPtrListNode(pList, func) end
		for i = 1, #lines do
			current = i
			IEex_WriteDword(record_line + 0x4, first + i)
			if func(record_line, i) then break end
		end
	end
	IEex_ReadString = function(address)
		return address == first + current and lines[current] or old.IEex_ReadString(address)
	end
	IEex_CString_Set = function(address, value)
		if address ~= record_line + 0x4 then return old.IEex_CString_Set(address, value) end
		if results[current] ~= "-" and value ~= lines[current] then
			results[current] = "+" .. value:gsub("\n", " ")
		end
	end
	IEex_RemoveEntryFromCPtrList = function(pList, node)
		if pList ~= list then return old.IEex_RemoveEntryFromCPtrList(pList, node) end
		results[node] = "-"
	end
	local ok, message = xpcall(function() IEex_Extern_OnUpdateRecordDescription(screen, sprite, panel, list) end, debug.traceback)
	for _, name in ipairs(names) do _G[name] = old[name] end
	if not ok then error(message, 0) end
	return table.concat(results, "\n")
end

-- The end of a creature's (or a copy's) stats: ieex/engine_rules.cpp. IEex
-- leaves the entry for the next object at the same address.
function iwd2r_OnDestructDerivedStats(stats)
	IEex_Extern_OnDestructDerivedStats(stats)
	IEex_Helper_EraseBridgeKey("IEex_DerivedStatsData", stats)
end

-- Character creation: ieex/engine_rules.cpp. The parts of
-- IEex_Chargen_ExtraFeatListener that do not belong to its ability scores.
-- What the engine gives a human and a strongheart halfling itself is taken off.
function iwd2r_RacePoints(race, feats)
	if feats == 0 then
		return (ex_extra_skill_point_races[race] or 0) - (race == 0x10000 and 2 or 0)
	end
	return (ex_extra_feat_races[race] or 0) - ((race == 0x10000 or race == 0x50001) and 1 or 0)
end

-- The dice of the ability scores: IEex_Chargen_Reroll's math.random, of the
-- game thread's state (seeded with the time in IEex_Common_State.lua:2).
function iwd2r_RollDie(sides)
	return math.random(sides)
end

-- A console line that is no cheat (IEex_Core_Patch.lua:494). What goes wrong
-- is shown in the message window, as in IEex.
function iwd2r_ConsoleLine(address)
	local chunk, message = loadstring(IEex_ReadString(address))
	if chunk then
		xpcall(chunk, IEex_Extern_ConsoleErrorFunc)
	else
		IEex_Extern_ConsoleErrorFunc(message)
	end
end

function iwd2r_NewAnimation(animation)
	return ex_replacement_animations[animation] or animation
end

function iwd2r_OnCharacterMade(share)
	local flags = IEex_ReadDword(share + 0x740)
	if bit.band(flags, 0x40) ~= 0 or IEex_ReadByte(share + 0x626, 0x0) > 1 then return end
	IEex_WriteDword(share + 0x740, bit.bor(flags, 0x40))
	for feat = 0, IEex_Helper_GetBridge("IEex_Feats", "NEW_FEATS_MAXID") do
		if IEex_IsFeatTakenInBaseStats(IEex_GetSpriteBaseStats(share), feat) then
			for level = 1, IEex_GetSpriteFeatCount(share, feat) do
				IEex_ApplyResref("FE_" .. feat .. "_" .. level, IEex_GetActorIDShare(share))
			end
		end
	end
end

-- IEex_ItemUseFixListener for the creature whose UseItem goes on:
-- ieex/engine_rules.cpp. MEITMUSE notes the item when the order starts.
function iwd2r_IsUsedItemGone(share)
	local id = IEex_GetActorIDShare(share)
	local item = ex_item_use_resource[id]
	if not item then return 0 end
	local slot = IEex_ReadDword(share + 0x4AD8 + IEex_GetActionInt1(share + 0x476) * 0x4)
	if slot > 0 and IEex_ReadLString(slot + 0xC, 0x8) == item then return 0 end
	ex_item_use_resource[id] = nil
	return 1
end

-- Between these two DecodeProjectile makes a projectile only to be looked at
-- (src/render/spell_area.cpp): the rules change it as for the creature's cast
-- of this spell ("" for an item) and leave no other trace.
local probe = nil
local probed = {"ex_can_use_metamagic", "ex_metamagic_in_use", "ex_is_first_spell", "ex_quicken_spell",
	"ex_empower_spell", "ex_extend_spell", "ex_mass_spell", "ex_maximize_spell", "ex_persistent_spell",
	"ex_safe_spell", "ex_widen_spell", "ex_is_boulder_shot"}
function iwd2r_ProbeBegin(share, spell, class, domain, level)
	iwd2r_ProbeEnd()
	spell = IEex_ReadString(spell)
	local id = IEex_GetActorIDShare(share)
	local first, last = 0, -1
	local ignore = function() end
	probe = {["id"] = id, ["kept"] = {}, ["old"] = {}, ["ptr"] = me_projectile_ptr, ["actor"] = me_projectile_actor}
	for _, name in ipairs(probed) do
		local entry = _G[name] and _G[name][id]
		if type(entry) == "table" then
			local copy = {}
			for key, value in pairs(entry) do copy[key] = value end
			entry = copy
		end
		probe.kept[name] = entry
	end
	local function replace(name, by)
		local old = _G[name]
		if old then
			probe.old[name] = old
			_G[name] = by(old)
		end
	end
	replace("IEex_WriteByte", function(old)
		return function(address, value) if address >= first and address <= last then old(address, value) end end
	end)
	for _, name in ipairs({"IEex_WriteLString", "IEex_ApplyEffectToActor", "IEex_ApplyResref", "IEex_SetToken", "IEex_Helper_SetBridge"}) do
		replace(name, function() return ignore end)
	end
	replace("IEex_Helper_GetBridge", function(old)
		return function(...)
			local bridge, actor, key = ...
			if bridge == "IEex_RecordSpell" and actor == id and key == "spellRES" then return spell end
			return old(...)
		end
	end)
	replace("IEex_Extern_OnProjectileDecode", function(old)
		return function(esp)
			first, last = esp, esp + 0xDF
			old(esp)
		end
	end)
	replace("IEex_Extern_OnPostProjectileCreation", function(old)
		return function(projectile, esp)
			first, last = projectile, projectile + 0xFFF
			probe.projectile = projectile
			old(projectile, esp)
		end
	end)
	-- What the start of the cast decides: the metamagic.
	if EXMETAMA and (not iwd2r_ready or iwd2r_ready["EXMETAMA"]) then
		local bytes = {[share + 0x530] = class, [share + 0x531] = domain, [share + 0x534] = level}
		local readByte, actionID, actorSpell = IEex_ReadByte, IEex_GetActionID, IEex_GetActorSpellRES
		IEex_ReadByte = function(address, ...) return bytes[address] or readByte(address, ...) end
		IEex_GetActionID = function() return spell ~= "" and 95 or 0 end
		IEex_GetActorSpellRES = function() return spell end
		local ok, message = pcall(EXMETAMA, 0, share)
		IEex_ReadByte, IEex_GetActionID, IEex_GetActorSpellRES = readByte, actionID, actorSpell
		if not ok then
			iwd2r_ProbeEnd()
			error(message, 0)
		end
	end
end
function iwd2r_ProbeEnd()
	if not probe then return end
	local was = probe
	probe = nil
	for name, old in pairs(was.old) do _G[name] = old end
	for _, name in ipairs(probed) do
		if _G[name] then _G[name][was.id] = was.kept[name] end
	end
	if was.projectile then ex_projectile_flags[was.projectile] = nil end
	me_projectile_ptr, me_projectile_actor = was.ptr, was.actor
end

-- The rules the Lua runs by itself on every creature, new effect, action or
-- projectile: those iwd2r has not switched on yet (kReadyFunctions in
-- ieex/engine_host.cpp) are taken out.
if iwd2r_ready then
	for _, rules in ipairs({ex_on_tick_functions, IEex_ScreenEffectsGlobalFunctions,
		IEex_MutatorOpcodeFunctions, IEex_MutatorGlobalFunctions}) do
		for name in pairs(rules) do
			if not iwd2r_ready[name] then rules[name] = nil end
		end
	end
	for _, hooks in ipairs({"IEex_OpcodeActionHooks", "IEex_GlobalActionHooks"}) do
		IEex_Helper_SynchronizedBridgeOperation(hooks, function()
			local names = IEex_Helper_ReadDataFromBridgeNL(hooks)
			IEex_Helper_ClearBridgeNL(hooks)
			for _, name in ipairs(names) do
				if iwd2r_ready[name] then IEex_AppendBridgeNL(hooks, name) end
			end
		end)
	end
end

if iwd2r_state == "sync" then
	print("IEex startup completed successfully!")
else
	-- As IEex_Extern_SetupAsyncState (IEex_Async.lua).
	IEex_DoStage1Indexing()
	IEex_DoStage2Indexing()
end
