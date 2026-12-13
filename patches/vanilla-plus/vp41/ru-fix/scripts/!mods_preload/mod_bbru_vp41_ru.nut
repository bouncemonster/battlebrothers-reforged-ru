// One display field; preserve both author archives and all gameplay state.
local id = "mod_bbru_vp41_ru";
local report = { Status = "registered", Fields = 0 };
::BBRUVP41RU <- report;
::mods_registerMod(id, "1.0.0", "Battle Brothers RU — описание поднятия нежити");
::mods_queue(id, ">mod_necro, >mod_rosetta", function () {
    local root = ::getroottable();
    if (!("Necro" in root) || typeof ::Necro != "table"
        || !("Version" in ::Necro) || ::Necro.Version != "0.5.2")
    { report.Status = "necro_version_mismatch"; return; }
    if (!("Rosetta" in root) || typeof ::Rosetta != "table"
        || !("Version" in ::Rosetta) || ::Rosetta.Version != "0.5.0"
        || !("maps" in ::Rosetta) || typeof ::Rosetta.maps != "table"
        || !("ru" in ::Rosetta.maps) || typeof ::Rosetta.maps.ru != "table")
    { report.Status = "rosetta_unavailable"; return; }

    local key = "scripts/skills/actives/necro_raise_undead.Description";
    local english = "Raises a corpse to fight for you as undead. Will attack your enemies but otherwise cannot really be controlled.";
    local oldText = "Поднимает труп, чтобы он сражался за вас в качестве нежити.Атакует ваших врагов, но в остальном не поддаётся контролю.";
    local newText = "Поднимает труп, чтобы он сражался за вас в качестве нежити. Атакует ваших врагов, но в остальном не поддаётся контролю.";
    local map = ::Rosetta.maps.ru;
    if (!("ids" in map) || typeof map.ids != "table"
        || !("strs" in map) || typeof map.strs != "table"
        || !(key in map.ids) || map.ids[key] != oldText
        || !(english in map.strs) || map.strs[english] != oldText)
    { report.Status = "source_text_mismatch"; return; }

    ::Rosetta.add({ mod = { id = id, version = "1.0.0" }, author = "Battle Brothers RU", lang = "ru" },
        [{ id = key, en = english, ru = newText }]);
    report.Status = "applied";
    report.Fields = 1;
});
