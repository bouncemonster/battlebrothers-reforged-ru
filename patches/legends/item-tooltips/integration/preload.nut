// Independent display translation for the pinned Legends 19.4.23 profile.
// The native review uses the actual Modern Hooks 0.7.0 dependency parser.
local root = ::getroottable();
if (!("Hooks" in root) || typeof ::Hooks != "table") return;
foreach (api in ["register", "hasMod", "getMod", "registerJS", "registerLateJS", "registerCSS"])
{
    if (!(api in ::Hooks) || typeof ::Hooks[api] != "function") return;
}

// A second preload must preserve the existing namespace, user setting and queue.
if ("BBRULegends" in root || ::Hooks.hasMod("mod_bbru_legends_ru")) return;
::BBRULegends <- {
    ID = "mod_bbru_legends_ru",
    Version = "0.1.30",
    Name = "Legends — русский перевод",
    Enabled = true,
    Installed = false,
    InstallationStarted = false,
    LastError = null
};

local mod = ::Hooks.register(::BBRULegends.ID, ::BBRULegends.Version, ::BBRULegends.Name);
::BBRULegends.Mod <- mod;
mod.require(
    "mod_legends = 19.4.23",
    "mod_legends_assets = 19.4.23",
    "mod_msu = 1.9.0",
    "mod_modern_hooks = 0.7.0"
);
mod.conflictWith("mod_reforged");

mod.queue(">mod_legends", function()
{
    if (::BBRULegends.Installed || ::BBRULegends.InstallationStarted) return;

    local reject = function(_reason)
    {
        ::BBRULegends.LastError = _reason;
        if ("logWarning" in ::getroottable())
            ::logWarning("[BBRU Legends] " + _reason);
    };
    // Validate before including any translation module or creating any hooks.
    // getVersionString() is the public accessor for Modern Hooks ModVersion.
    local required = [
        ["mod_legends", "19.4.23", "Legends"],
        ["mod_legends_assets", "19.4.23", "LegendsAssets"],
        ["mod_msu", "1.9.0", "MSU"],
        ["mod_modern_hooks", "0.7.0", "Hooks"]
    ];
    local root = ::getroottable();
    foreach (dependency in required)
    {
        if (!::Hooks.hasMod(dependency[0])
            || ::Hooks.getMod(dependency[0]).getVersionString() != dependency[1])
        {
            reject("Перевод не загружен: требуется " + dependency[0] + " версии " + dependency[1] + ".");
            return;
        }
        if (!(dependency[2] in root) || typeof root[dependency[2]] != "table"
            || !("ID" in root[dependency[2]]) || !("Version" in root[dependency[2]])
            || root[dependency[2]].ID != dependency[0] || root[dependency[2]].Version != dependency[1])
        {
            reject("Перевод не загружен: объект " + dependency[2] + " не соответствует проверенной версии.");
            return;
        }
    }
    if (::Hooks.hasMod("mod_reforged"))
    {
        reject("Перевод Legends не загружен: активен Reforged.");
        return;
    }
    if (!("Mod" in ::Legends) || !("ModSettings" in ::Legends.Mod))
    {
        reject("Перевод не загружен: настройки Legends ещё не готовы.");
        return;
    }
    local panel = ::Legends.Mod.ModSettings.getPanel();
    if (panel.getID() != "mod_legends" || panel.getMod().getID() != "mod_legends")
    {
        reject("Перевод не загружен: панель настроек не принадлежит Legends.");
        return;
    }

    ::include("bbru/legends/settings_data.nut");
    ::include("bbru/legends/settings.nut");
    ::include("bbru/legends/gloves.nut");
    ::include("bbru/legends/camp_presets.nut");
    ::include("bbru/legends/obituary_data.nut");
    ::include("bbru/legends/obituary.nut");
    ::include("bbru/legends/camp_work_tooltips.nut");
    ::include("bbru/legends/camp_report.nut");
    ::include("bbru/legends/enchanter.nut");
    ::include("bbru/legends/equipment_work.nut");
    ::include("bbru/legends/supply_work.nut");
    ::include("bbru/legends/craft_healing.nut");
    ::include("bbru/legends/camp_staffing.nut");
    ::include("bbru/legends/camp_introduction.nut");
    ::include("bbru/legends/perk_text_bindings.nut");
    ::include("bbru/legends/perk_text_data.nut");
    ::include("bbru/legends/perk_tree_data.nut");
    ::include("bbru/legends/perk_groups.nut");
    ::include("bbru/legends/perk_tree.nut");
    ::include("bbru/legends/perk_text.nut");
    ::include("bbru/legends/background_group_data.nut");
    ::include("bbru/legends/background_group_text.nut");
    ::include("bbru/legends/item_tooltip_data.nut");
    ::include("bbru/legends/item_tooltips.nut");
    foreach (installer in ["installGloves", "installSettings", "installCampPresets", "installObituary", "installCampWorkTooltips", "installCampReport", "installEnchanter", "installEquipmentWork", "installSupplyWork", "installCraftHealing", "installCampStaffing", "installCampIntroduction", "installPerkText", "installBackgroundGroupText", "installItemTooltips"])
    {
        if (!(installer in ::BBRULegends) || typeof ::BBRULegends[installer] != "function")
        {
            reject("Перевод не загружен: отсутствует функция " + installer + ".");
            return;
        }
    }

    // Latch before installation: a failed installer must not create its hooks
    // a second time if another caller invokes this queued function again.
    ::BBRULegends.InstallationStarted = true;
    try
    {
        ::BBRULegends.installGloves(mod);
        ::BBRULegends.installSettings();
        ::BBRULegends.installCampPresets();
        ::BBRULegends.installObituary(mod);
        ::BBRULegends.installCampWorkTooltips();
        ::BBRULegends.installCampReport(mod);
        ::BBRULegends.installEnchanter(mod);
        ::BBRULegends.installEquipmentWork(mod);
        ::BBRULegends.installSupplyWork(mod);
        ::BBRULegends.installCraftHealing(mod);
        ::BBRULegends.installCampStaffing(mod);
        ::BBRULegends.installCampIntroduction(mod);
        local perkReport = ::BBRULegends.installPerkText();
        if ("logInfo" in ::getroottable())
            ::logInfo("[BBRU Legends perks] status=" + perkReport.Status
                + " source=" + (perkReport.SourceTranslated + perkReport.SourceAlready)
                + " definitions=" + (perkReport.DefinitionTranslated + perkReport.DefinitionAlready)
                + " template=" + (perkReport.TemplateTranslated + perkReport.TemplateAlready));
        if (perkReport.Status != "completed" && perkReport.Status != "disabled"
            && "logWarning" in ::getroottable())
            ::logWarning("[BBRU Legends perks] Translation is incomplete; changed or unavailable fields were preserved.");
        local backgroundReport = ::BBRULegends.installBackgroundGroupText();
        if ("logInfo" in ::getroottable())
            ::logInfo("[BBRU Legends background install] status=" + backgroundReport.Status);
        if (backgroundReport.Status != "registered" && backgroundReport.Status != "attached"
            && backgroundReport.Status != "disabled" && "logWarning" in ::getroottable())
            ::logWarning("[BBRU Legends background install] " + backgroundReport.Status);
        local itemReport = ::BBRULegends.installItemTooltips();
        if ("logInfo" in ::getroottable())
        {
            try
            {
                ::logInfo("[BBRU Legends item install] status=" + itemReport.Status
                    + " classes=" + itemReport.Classes + " fields=" + itemReport.Fields);
            }
            catch (error) {}
        }
        ::Hooks.registerLateJS("ui/mods/bbru/legends_ru_settings.js");
        ::Hooks.registerLateJS("ui/mods/bbru/legends_ru_obituary.js");
        ::Hooks.registerLateJS("ui/mods/bbru/legends_ru_camp_presets.js");
        ::Hooks.registerLateJS("ui/mods/bbru/legends_ru_camp_labels.js");
        if (::BBRULegends.Enabled)
        {
            ::Hooks.registerCSS("ui/mods/bbru/legends_ru_cyrillic.css");
            ::Hooks.registerJS("ui/mods/bbru/legends_ru_startup.js");
        }
        ::BBRULegends.Installed = true;
        ::BBRULegends.LastError = null;
    }
    catch (error)
    {
        ::BBRULegends.LastError = error.tostring();
        throw error;
    }
});
