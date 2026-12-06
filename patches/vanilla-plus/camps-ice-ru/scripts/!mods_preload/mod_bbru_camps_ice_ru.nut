local id = "mod_bbru_camps_ice_ru";
::mods_registerMod(id, "1.0.0", "Battle Brothers RU — ледяные боеприпасы");
::mods_queue(id, ">mod_camps_and_artifacts", function () {
    if (!("CampsAndArtifacts" in getroottable()) || ::CampsAndArtifacts.Version != "3.6.1") return;
    if (!("Rosetta" in getroottable()) || !("active" in ::Rosetta)) return;

    local shortText = "При попадании охлаждает цель";
    local longText = "При попадании цель получает эффект охлаждения.";
    local oldShort = "Замораживает цель при попадании";

    ::mods_hookExactClass("items/ammo/artifact_ammo", function (ammo) {
        local getTooltip = ammo.getTooltip;
        ammo.getTooltip = function () {
            local rows = getTooltip.call(this);
            if (::Rosetta.active == "ru" && this.m.campart_Effect == "ice") {
                foreach (row in rows) {
                    if (("id" in row) && row.id == 7 && ("text" in row) && (row.text == "Freezes target on hit" || row.text == oldShort)) {
                        row.text = shortText;
                    }
                }
            }
            return rows;
        };
    });

    ::mods_hookExactClass("skills/special/campart_ice_ammo", function (skill) {
        local onQueryTooltip = skill.onQueryTooltip;
        skill.onQueryTooltip = function (attack, rows) {
            local start = rows.len();
            local result = onQueryTooltip.call(this, attack, rows);
            if (::Rosetta.active == "ru") {
                for (local i = start; i < rows.len(); i++) {
                    local row = rows[i];
                    if (("id" in row) && row.id == 10 && ("text" in row) && (row.text == "Will freeze a target on hit" || row.text == oldShort)) {
                        row.text = shortText;
                    }
                }
            }
            return result;
        };

        // This class inherits the getter from skill. Add a local slot to keep the parent intact.
        local getDescription = "getDescription" in skill ? skill.getDescription : skill.skill.getDescription;
        skill.getDescription <- function () {
            local text = getDescription.call(this);
            if (::Rosetta.active == "ru" && (text == "A successful hit will freeze the target."
                                        || text == "Успешное попадание заморозит цель.")) return longText;
            return text;
        };
    });
});
