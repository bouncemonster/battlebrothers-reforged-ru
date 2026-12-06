// BBRU: additive Russian display strings for the pinned XBE 0.9 profile.
local mod = ::BBRUXbeRU <- {
    ID = "mod_bbru_xbe_ru"
    Name = "BBRU XBE Russian Supplement"
    Version = "1.0.0"
    Pairs = null
    Added = 0
    Preserved = 0
    Ready = false

    function install() {
        local root = getroottable();
        if (!("XBE" in root) || !("Version" in ::XBE) || ::XBE.Version.tostring() != "0.9"
            || !("Rosetta" in root) || !("Version" in ::Rosetta) || ::Rosetta.Version != "0.5.0"
            || !("langs" in ::Rosetta) || !("maps" in ::Rosetta) || !("ru" in ::Rosetta.langs)) {
            ::logWarning("BBRU XBE Russian Supplement: unsupported or missing XBE/Rosetta; skipped");
            return false;
        }
        if (this.Pairs == null) ::include("scripts/bbru/xbe_ru_data");
        local pending = [];
        this.Added = 0;
        this.Preserved = 0;
        foreach (pair in this.Pairs) {
            local exists = false;
            if ("ru" in ::Rosetta.maps) {
                local map = ::Rosetta.maps.ru;
                exists = pair.en in map.strs;
                if (!exists) {
                    foreach (key, rules in map.rules) {
                        foreach (rule in rules) {
                            if ("en" in rule && rule.en == pair.en) exists = true;
                        }
                    }
                }
            }
            if (exists) this.Preserved++;
            else pending.push(pair);
        }
        if (pending.len() > 0) {
            ::Rosetta.add({mod = {id = this.ID, version = this.Version},
                author = "BBRU contributors", lang = "ru"}, pending);
        }
        this.Added = pending.len();
        this.Ready = true;
        ::logInfo("BBRU XBE Russian Supplement: added=" + this.Added + ", preserved=" + this.Preserved);
        return true;
    }
};
::mods_registerMod(mod.ID, mod.Version, mod.Name);
::mods_queue(mod.ID, ">mod_backgrounds_and_events, >mod_rosetta", function() {
    ::BBRUXbeRU.install();
});
