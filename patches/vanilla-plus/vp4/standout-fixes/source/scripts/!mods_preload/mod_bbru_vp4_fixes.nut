// Private Vanilla+ RU add-on for the verified Standout Enemies 1.4.1 source.
// checkResist is derived from Suor's BSD-2-Clause source; see NOTICE.txt.
// The only behavior repair is binding the actor used by the resistance log.

local def = {
    ID = "mod_bbru_vp4_fixes"
    Version = "1.0.0"
    Name = "Vanilla+ RU: исправления дополнений"
};
local mod = ::Hooks.register(def.ID, def.Version, def.Name);
mod.require("mod_modern_hooks >= 0.7.0");
mod.require("mod_hooks >= 20");
mod.require("stdlib");
mod.require("mod_standout_enemies");

mod.queue(">mod_standout_enemies", ">mod_rosetta", function () {
    local version = ::Hooks.getMod("mod_standout_enemies").getVersionString();
    if (version != "1.4.1") {
        ::logWarning("Vanilla+ RU: исправление проклятия рассчитано на Standout Enemies 1.4.1; обнаружена версия " + version + ", исправление пропущено.");
        return;
    }

    local Rand = ::std.Rand;
    ::mods_hookExactClass("skills/cursed_effect", function (o) {
        o.checkResist = function () {
            local actor = this.getContainer().getActor();
            local props = actor.getCurrentProperties();
            local success = props.IsResistantToAnyStatuses && Rand.chance(0.5);
            if (success) {
                if (!actor.isHiddenToPlayer()) {
                    this.Tactical.EventLog.log(this.Const.UI.getColorizedEntityName(actor)
                        + " is unaffected by the curse thanks to his unnatural physiology");
                }
            }
            return success;
        };
    });

    // Keep an existing completed translation and leave other active languages alone.
    if ("Rosetta" in getroottable() && ::Rosetta.active == "ru"
        && ::Rosetta.translate("Cursed") == "Cursed") {
        ::Rosetta.add({
            mod = {id = def.ID, version = def.Version}
            author = "Battle Brothers Vanilla+ RU"
            lang = "ru"
        }, [{en = "Cursed", ru = "Проклят"}]);
    }
});
