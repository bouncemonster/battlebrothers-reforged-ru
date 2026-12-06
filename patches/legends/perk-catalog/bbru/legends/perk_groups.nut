// Preserve canonical EN group names used by saved skill books. Translate only display fields.
if (!::getroottable().rawin("BBRULegends") || ::BBRULegends.rawin("installPerkGroups")) return;
local locale = ::BBRULegends;
local storedSources = {}, storedDefs = {}, accepted = {};
local attached = false, wrapped = null;
local groupStats = { MenuCalls = 0, RefreshCalls = 0, Suffixes = 0, Unknown = 0, BackgroundRows = 0, UnrecognizedProducer = 0 };
locale.PerkGroupReport <- groupStats;

local function labelFor(key, group)
{
    if (typeof key != "string" || typeof group != "table" || !group.rawin("ID") || group.ID != key ||
        !group.rawin("Name") || typeof group.Name != "string" || !::Const.Perks.rawin(key) || ::Const.Perks[key] != group) return null;
    local row = null;
    if (key != "SpecialTrees" && locale.PerkGroupLabels.rawin(key)) row = locale.PerkGroupLabels[key];
    else if (key.len() > 7 && key.slice(0, 7) == "Special" && ::Const.Perks.rawin("SpecialTrees") &&
        typeof ::Const.Perks.SpecialTrees == "table" && ::Const.Perks.SpecialTrees.rawin("Tree") &&
        typeof ::Const.Perks.SpecialTrees.Tree == "array" && ::Const.Perks.SpecialTrees.Tree.find(group) != null)
    {
        for (local i = 7; i < key.len(); ++i)
            if ("0123456789".find(key.slice(i, i + 1)) == null) return null;
        row = locale.PerkGroupLabels.SpecialTrees;
    }
    return row != null && locale.perkFingerprintMatches([group.Name], row[0], row[1], row[2]) ? row[3] : null;
}

local function collectGroups()
{
    local byPerk = {}, byName = {};
    foreach (key, group in ::Const.Perks)
    {
        if (typeof group != "table" || !group.rawin("Name") || typeof group.Name != "string" ||
            !group.rawin("Tree") || typeof group.Tree != "array") continue;
        local ru = labelFor(key, group);
        local name = group.Name;
        if (!byName.rawin(name)) byName[name] <- ru;
        else if (byName[name] != ru) byName[name] = null;
        foreach (row in group.Tree)
        {
            if (typeof row != "array") continue;
            foreach (index in row)
            {
                if (typeof index != "integer") continue;
                if (!byPerk.rawin(index)) byPerk[index] <- [];
                byPerk[index].push([name, ru]);
            }
        }
    }
    return { ByPerk = byPerk, ByName = byName };
}

local function listText(labels, col, conjunction)
{
    local result = "";
    foreach (i, label in labels)
    {
        if (i > 0) result += i + 1 == labels.len() ? conjunction : ", ";
        result += label[col];
    }
    return result;
}

local function undoPresentation(target)
{
    local undone = { Sources = {}, Defs = {} }, selected = null;
    if (target != null)
    {
        local defs = ::Const.Perks.PerkDefObjects;
        if (typeof target != "integer" || target < 0 || target >= defs.len() ||
            typeof defs[target] != "table" || !defs[target].rawin("Const")) return undone;
        selected = defs[target];
    }
    foreach (def, entry in storedDefs)
        if ((selected == null || def == selected) && def.rawin("Tooltip") && def.Tooltip == entry.Full)
            undone.Defs[def] <- entry.Full;
    foreach (key, entry in storedSources)
    {
        if (selected != null && selected.Const != key) continue;
        local strings = ::Const.Strings.PerkDescription;
        if (strings.rawin(key) && strings[key] == entry.Full)
        {
            strings[key] = entry.Base;
            undone.Sources[key] <- entry;
        }
    }
    return undone;
}

local function restoreUnwritten(undone)
{
    foreach (key, entry in undone.Sources)
        if (::Const.Strings.PerkDescription.rawin(key) && ::Const.Strings.PerkDescription[key] == entry.Base)
            ::Const.Strings.PerkDescription[key] = entry.Full;
}

local function rollbackPresentation(undone)
{
    foreach (key, entry in undone.Sources) ::Const.Strings.PerkDescription[key] = entry.Full;
    foreach (def, value in undone.Defs) def.Tooltip = value;
}

local function localizeSuffixes(target, supplied)
{
    if (!locale.Enabled || typeof supplied != "array" || !::Legends.rawin("tooltip") || typeof ::Legends.tooltip != "function") return;
    local result = { Translated = 0, Already = 0, Unmatched = [], UnknownGroups = 0 };
    groupStats.LastRefresh <- result;
    local groups = collectGroups(), custom = null;
    if (supplied.len())
    {
        custom = [];
        foreach (name in supplied)
        {
            if (typeof name != "string") { ++groupStats.Unknown; ++result.UnknownGroups; return; }
            local ru = groups.ByName.rawin(name) ? groups.ByName[name] : null;
            // A caller can supply a private group label. Preserve it exactly in the stock sentence.
            if (ru == null) { ++groupStats.Unknown; ++result.UnknownGroups; ru = name; }
            custom.push([name, ru]);
        }
    }
    local defs = ::Const.Perks.PerkDefObjects;
    foreach (index, membership in groups.ByPerk)
    {
        if ((target != null && index != target) || index < 0 || index >= defs.len()) continue;
        local def = defs[index];
        if (typeof def != "table" || !def.rawin("ID") || !locale.PerkTextBindings.rawin(def.ID)) continue;
        local binding = locale.PerkTextBindings[def.ID];
        if (!def.rawin("Const") || def.Const != binding[0] || !def.rawin("Script") || def.Script != binding[1]) continue;
        local key = def.Const, field = "PerkDescription." + key;
        if (!accepted.rawin(field) || !::Const.Strings.PerkDescription.rawin(key)) continue;
        local labels = custom == null ? membership : custom;
        local known = labels.len() > 0;
        foreach (label in labels) if (label[1] == null) known = false;
        if (!known) { ++groupStats.Unknown; ++result.UnknownGroups; continue; }
        local singular = labels.len() == 1;
        local enSuffix = "[color=#0b0084]From the " + listText(labels, 0, " or ") + (singular ? " perk group[/color]" : " perk groups[/color]");
        local ruSuffix = "[color=#0b0084]" + (singular ? "Группа способностей: " : "Группы способностей: ") +
            listText(labels, 1, " или ") + "[/color]";
        local rendered = ::Legends.tooltip(accepted[field], []);
        if (typeof rendered != "string") continue;
        foreach (pair in [[::Const.Strings.PerkDescription, key, storedSources, key], [def, "Tooltip", storedDefs, def]])
        {
            local owner = pair[0], slot = pair[1], records = pair[2], recordKey = pair[3];
            if (!owner.rawin(slot) || typeof owner[slot] != "string") { result.Unmatched.push(def.ID + "." + slot); continue; }
            local actual = owner[slot];
            if (records.rawin(recordKey) && records[recordKey].Full == actual)
            {
                ++result.Already;
                continue;
            }
            local prefix = rendered + "\n";
            if (actual != prefix + enSuffix)
            {
                prefix += "\n";
                if (actual != prefix + enSuffix) { result.Unmatched.push(def.ID + "." + slot); continue; }
            }
            local full = prefix + ruSuffix;
            owner[slot] = full;
            records[recordKey] <- { Full = full, Base = accepted[field] };
            ++groupStats.Suffixes;
            ++result.Translated;
        }
    }
}

locale.isManagedPerkSource <- function(key, value)
{
    return storedSources.rawin(key) && storedSources[key].Full == value;
};
locale.isManagedPerkDefinition <- function(def, value)
{
    return storedDefs.rawin(def) && storedDefs[def].Full == value;
};

local function knownRefresh()
{
    if (!::Legends.rawin("updatePerkGroupTooltips") || typeof ::Legends.updatePerkGroupTooltips != "function") return false;
    local fn = ::Legends.updatePerkGroupTooltips;
    if (fn == wrapped) return true;
    local info = fn.getinfos();
    if (!info.rawin("src") || typeof info.src != "string") return false;
    local path = "";
    for (local i = 0; i < info.src.len(); ++i)
    {
        local ch = info.src.slice(i, i + 1);
        path += ch == "\\" ? "/" : ch;
    }
    foreach (tail in ["mod_legends/afterHooks/perk_tooltips", "mod_legends/afterHooks/perk_tooltips.nut"])
        if (path == tail || (path.len() > tail.len() && path.slice(-tail.len() - 1) == "/" + tail)) return true;
    return false;
}

local function decorateRefresh()
{
    if (!::Legends.rawin("updatePerkGroupTooltips") || typeof ::Legends.updatePerkGroupTooltips != "function" ||
        ::Legends.updatePerkGroupTooltips == wrapped) return;
    local original = ::Legends.updatePerkGroupTooltips;
    wrapped = function(_perkDef = null, _groups = [])
    {
        if (!locale.Enabled) return original.call(this, _perkDef, _groups);
        local undone = undoPresentation(_perkDef), result;
        try { result = original.call(this, _perkDef, _groups); }
        catch (error) { rollbackPresentation(undone); throw error; }
        localizeSuffixes(_perkDef, _groups);
        restoreUnwritten(undone);
        ++groupStats.RefreshCalls;
        return result;
    };
    ::Legends.updatePerkGroupTooltips = wrapped;
}

local function hookBackground()
{
    local categories = { Weapon = "Оружие", Defense = "Защита", Traits = "Черты", Enemy = "Противники",
        Class = "Классы", Profession = "Профессии", Magic = "Магия", Other = "Прочее" };
    ::mods_hookExactClass("skills/backgrounds/character_background", function(o)
    {
        if (!("extendKnownPerksTooltip" in o) || !("getPerkGroups" in o)) return;
        local extend = o.extendKnownPerksTooltip, get = o.getPerkGroups, active = null;
        o.getPerkGroups = function()
        {
            local data = get.call(this);
            if (active != null && active.Owner == this) active.Data = data;
            return data;
        };
        o.extendKnownPerksTooltip = function(arr)
        {
            if (!locale.Enabled || typeof arr != "array") return extend.call(this, arr);
            local start = arr.len(), parent = active, frame = { Owner = this, Data = null }, result;
            active = frame;
            try { result = extend.call(this, arr); }
            catch (error) { active = parent; throw error; }
            active = parent;
            if (typeof frame.Data != "table" || !frame.Data.rawin("CompleteGroupsIDs") ||
                typeof frame.Data.CompleteGroupsIDs != "table") return result;
            local pos = start;
            foreach (category in ::Legends.Perks.PerkGroupCategoriesOrder)
            {
                if (!frame.Data.CompleteGroupsIDs.rawin(category)) continue;
                local ids = frame.Data.CompleteGroupsIDs[category];
                if (typeof ids != "array" || ids.len() == 0) continue;
                if (pos >= arr.len()) break;
                local heading = arr[pos++];
                if (categories.rawin(category) && typeof heading == "table" && heading.rawin("type") &&
                    heading.type == "text" && heading.rawin("text") && heading.text == "\n[u]" + category + "[/u]")
                {
                    local translated = clone heading; translated.text = "\n[u]" + categories[category] + "[/u]";
                    arr[pos - 1] = translated;
                }
                foreach (i, id in ids)
                {
                    if (pos >= arr.len()) return result;
                    local row = arr[pos++];
                    if (typeof id != "string" || !::Const.Perks.rawin(id) || typeof row != "table" ||
                        !row.rawin("type") || row.type != "textDualColumn" || !row.rawin("listCount") ||
                        row.listCount != i + 1 || !row.rawin("listLength") || row.listLength != ids.len() || !row.rawin("text")) continue;
                    local group = ::Const.Perks[id], ru = labelFor(id, group);
                    if (ru == null || row.text != group.Name) continue;
                    local translated = clone row; translated.text = ru; arr[pos - 1] = translated;
                    ++groupStats.BackgroundRows;
                }
            }
            return result;
        };
    });
}

locale.installPerkGroups <- function(validated)
{
    accepted = validated;
    if (attached) return true;
    local root = ::getroottable();
    if (!root.rawin("mods_hookNewObjectOnce") || typeof ::mods_hookNewObjectOnce != "function" ||
        !root.rawin("mods_hookExactClass") || typeof ::mods_hookExactClass != "function") return false;
    attached = true;
    hookBackground();
    ::mods_hookNewObjectOnce("ui/screens/menu/main_menu_screen", function(o)
    {
        local connect = o.connect;
        o.connect = function()
        {
            if (!locale.Enabled) return connect.call(this);
            local undone = knownRefresh() ? undoPresentation(null) : { Sources = {}, Defs = {} }, result;
            try { result = connect.call(this); }
            catch (error) { rollbackPresentation(undone); throw error; }
            if (knownRefresh())
            {
                localizeSuffixes(null, []);
                decorateRefresh();
            }
            else ++groupStats.UnrecognizedProducer;
            restoreUnwritten(undone);
            ++groupStats.MenuCalls;
            if ("logInfo" in ::getroottable())
                ::logInfo("[BBRU Legends perks menu] calls=" + groupStats.MenuCalls
                    + " unrecognized=" + groupStats.UnrecognizedProducer
                    + " unmatched=" + (groupStats.rawin("LastRefresh") ? groupStats.LastRefresh.Unmatched.len() : -1)
                    + " unknown=" + (groupStats.rawin("LastRefresh") ? groupStats.LastRefresh.UnknownGroups : -1)
                    + " suffixes=" + groupStats.Suffixes);
            return result;
        };
    });
    return true;
};
