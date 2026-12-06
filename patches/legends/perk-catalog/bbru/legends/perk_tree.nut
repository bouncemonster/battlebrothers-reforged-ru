// Legends tree metadata. Canonical group names are string keys in saved skill books.
if (!::getroottable().rawin("BBRULegends") || ::BBRULegends.rawin("validatePerkTreeData")) return;
local locale = ::BBRULegends;

locale.validatePerkTreeData <- function()
{
    foreach (spec in [["PerkEarlyTemplate", 50, 847, 3646650, 11977585],
                      ["PerkGroupLabels", 118, 1885, 694314, 11494631]])
    {
        if (!locale.rawin(spec[0]) || typeof locale[spec[0]] != "table" || locale[spec[0]].len() != spec[1]) return false;
        local keys = [];
        foreach (key, value in locale[spec[0]])
        {
            if (typeof key != "string" || typeof value != "array") return false;
            if (spec[0] == "PerkGroupLabels")
            {
                if (value.len() != 4 || typeof value[3] != "string" || value[3].len() == 0) return false;
                for (local i = 0; i < 3; ++i)
                    if (typeof value[i] != "integer" || value[i] < 0 || (i > 0 && value[i] > 0xffffff)) return false;
            }
            else
            {
                if (value.len() != 2) return false;
                foreach (parts in value)
                {
                    if (parts == null) continue;
                    if (typeof parts != "array" || parts.len() == 0) return false;
                    foreach (part in parts)
                    {
                        if (typeof part == "string")
                        {
                            if (["DamageValue", "NegativeValue", "PositiveValue"].find(part) == null) return false;
                        }
                        else if (typeof part != "array" || part.len() != 3 || typeof part[0] != "integer" ||
                            typeof part[1] != "integer" || typeof part[2] != "integer" || part[0] < 0 ||
                            part[1] < 0 || part[1] > 0xffffff || part[2] < 0 || part[2] > 0xffffff) return false;
                    }
                }
            }
            keys.push(key + "\n");
        }
        keys.sort();
        if (!locale.perkFingerprintMatches(keys, spec[2], spec[3], spec[4])) return false;
    }
    return true;
};

local function earlyMatches(text, parts)
{
    if (typeof text != "string" || parts == null) return false;
    local pos = 0;
    foreach (part in parts)
    {
        if (typeof part == "string")
        {
            if (!::Const.rawin("UI") || typeof ::Const.UI != "table" || !::Const.UI.rawin("Color")
                || typeof ::Const.UI.Color != "table" || !::Const.UI.Color.rawin(part)) return false;
            local color = ::Const.UI.Color[part];
            if (typeof color != "string" || pos + color.len() > text.len() ||
                text.slice(pos, pos + color.len()) != color) return false;
            pos += color.len();
        }
        else
        {
            if (pos + part[0] > text.len()) return false;
            if (!locale.perkFingerprintMatches([text.slice(pos, pos + part[0])], part[0], part[1], part[2])) return false;
            pos += part[0];
        }
    }
    return pos == text.len();
}

locale.applyPerkTemplate <- function(rows, accepted, matches, report)
{
    local perks = ::Const.Perks;
    if (!perks.rawin("PerksTreeTemplate") || typeof perks.PerksTreeTemplate != "table")
    {
        report.TemplateIssues.push("PerksTreeTemplate");
        return;
    }
    local template = perks.PerksTreeTemplate;
    if (!template.rawin("Tree") || typeof template.Tree != "array" || !template.rawin("Map") || typeof template.Map != "table")
    {
        report.TemplateIssues.push("PerksTreeTemplate.Tree/Map");
        return;
    }
    local inTree = {};
    foreach (level, list in template.Tree)
    {
        if (typeof list != "array") continue;
        foreach (perk in list)
            if (typeof perk == "table" && perk.rawin("ID") && typeof perk.ID == "string" &&
                perk.rawin("Row") && perk.Row == level && perk.rawin("Unlocks") && perk.Unlocks == level &&
                perk.rawin("IsRefundable") && perk.IsRefundable == true)
                inTree[perk.ID] <- inTree.rawin(perk.ID) ? null : perk;
    }
    foreach (id, early in locale.PerkEarlyTemplate)
    {
        local bind = locale.PerkTextBindings[id];
        if (!inTree.rawin(id) || inTree[id] == null || !template.Map.rawin(id) || template.Map[id] != inTree[id] ||
            !inTree[id].rawin("Const") || inTree[id].Const != bind[0] || !inTree[id].rawin("Script") || inTree[id].Script != bind[1])
        {
            report.TemplateIssues.push(id);
            continue;
        }
        local perk = inTree[id];
        foreach (index, prop in ["Name", "Tooltip"])
        {
            local key = bind[2 + index];
            if (!accepted.rawin(key) || !perk.rawin(prop)) report.TemplateIssues.push(id + "." + prop);
            else if (perk[prop] == accepted[key]) report.TemplateAlready++;
            else if (matches(perk[prop], rows[key]) || earlyMatches(perk[prop], early[index]))
            {
                perk[prop] = accepted[key];
                report.TemplateTranslated++;
            }
            else report.TemplateIssues.push(id + "." + prop);
        }
    }
};
