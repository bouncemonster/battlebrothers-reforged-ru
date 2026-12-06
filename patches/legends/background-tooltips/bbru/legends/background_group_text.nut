// Legends 19.4.23. Only replace text on copies of finished tooltip rows.
if (!::getroottable().rawin("BBRULegends") || ::BBRULegends.rawin("installBackgroundGroupText")) return;
local locale = ::BBRULegends;
local report = { Status = "waiting", Paragraphs = 0, Modifiers = 0, Titles = 0, Types = 0, Unrecognized = 0, Errors = 0 };
locale.BackgroundGroupTextReport <- report;
local categories = [
    ["Weapon", "Has an aptitude for"], ["Defense", "Likes wearing"],
    ["Enemy", "Prefers fighting"], ["Class", "Is skilled in"], ["Traits", ""]
];
local registered = false;

local logged = 0;

// One snapshot per first visible kind or first adapter error. Logging never affects the tooltip.
local function logFirstChange()
{
    if (logged == 31 || !::getroottable().rawin("logInfo") || typeof ::logInfo != "function") return;
    local mask = (report.Paragraphs > 0 ? 1 : 0) | (report.Modifiers > 0 ? 2 : 0) |
        (report.Titles > 0 ? 4 : 0) | (report.Types > 0 ? 8 : 0) | (report.Errors > 0 ? 16 : 0);
    if ((mask & ~logged) == 0) return;
    logged = logged | mask;
    try
    {
        ::logInfo("[BBRU Legends background display] status=" + report.Status + " paragraphs=" + report.Paragraphs
            + " modifiers=" + report.Modifiers + " titles=" + report.Titles + " types=" + report.Types
            + " unrecognized=" + report.Unrecognized + " errors=" + report.Errors);
    }
    catch (ignored) {}
}


local function validData()
{
    foreach (key in ["BackgroundFragments", "BackgroundPrefixes", "BackgroundTypes", "PerkGroupLabels"])
        if (!locale.rawin(key) || typeof locale[key] != "table") return false;
    foreach (key in ["BackgroundModifiers","BackgroundHeadings"])
        if (!locale.rawin(key) || typeof locale[key] != "array") return false;
    if (!locale.rawin("perkFingerprintMatches") || locale.BackgroundHeadings.len() != 3 ||
        locale.BackgroundFragments.len() != 112 || locale.BackgroundModifiers.len() != 33 ||
        locale.BackgroundTypes.len() != 18 || locale.BackgroundPrefixes.len() != 5) return false;
    local keys = [];
    foreach (key, slots in locale.BackgroundFragments)
    {
        if (!locale.PerkGroupLabels.rawin(key) || typeof slots != "array") return false;
        foreach (index, row in slots)
        {
            if (typeof row != "array" || row.len() != 6 || typeof row[3] != "string" ||
                row[3].len() == 0 || typeof row[4] != "string" || row[4].len() == 0 || typeof row[5] != "bool") return false;
            keys.push("F:" + key + ":" + index + "\n");
        }
    }
    foreach (row in locale.BackgroundModifiers)
    {
        if (typeof row != "array" || row.len() != 7 || typeof row[6] != "string" || row[6].len() == 0) return false;
        keys.push("M:" + row[0] + ":" + (row[1] == null ? "-" : row[1].tostring()) + "\n");
    }
    foreach (key, row in locale.BackgroundTypes)
    {
        if (typeof row != "array" || row.len() != 4 || typeof row[3] != "string" || row[3].len() == 0) return false;
        keys.push("T:" + key + "\n");
    }
    foreach (key, value in locale.BackgroundPrefixes)
    {
        if (typeof value != "string" || (key != "" && value.len() == 0)) return false;
        keys.push("P:" + key + "\n");
    }
    foreach (value in locale.BackgroundHeadings) if (typeof value != "string" || value.len() == 0) return false;
    keys.sort();
    return locale.perkFingerprintMatches(keys, 4204, 12773623, 13388585);
}

local function starts(text, pos, part)
{
    return pos + part.len() <= text.len() && text.slice(pos, pos + part.len()) == part;
}

local function ownerFor(group)
{
    if (typeof group != "table" || !group.rawin("ID") || typeof group.ID != "string" || !group.rawin("Name") ||
        !group.rawin("Descriptions") || typeof group.Descriptions != "array" || !::Const.Perks.rawin(group.ID)) return null;
    local key = group.ID, canonical = ::Const.Perks[key];
    if (typeof canonical != "table" || !canonical.rawin("ID") || canonical.ID != key ||
        !canonical.rawin("Name") || canonical.Name != group.Name || typeof canonical.Name != "string" ||
        !canonical.rawin("Descriptions") || typeof canonical.Descriptions != "array") return null;
    if (!locale.BackgroundFragments.rawin(key) || key == "SpecialTrees")
    {
        if (key.len() <= 7 || key.slice(0,7) != "Special" || !::Const.Perks.rawin("SpecialTrees") ||
            !::Const.Perks.SpecialTrees.rawin("Tree") || ::Const.Perks.SpecialTrees.Tree.find(canonical) == null) return null;
        for (local i = 7; i < key.len(); ++i)
            if ("0123456789".find(key.slice(i,i+1)) == null) return null;
        key = "SpecialTrees";
    }
    local name = locale.PerkGroupLabels[key];
    return locale.perkFingerprintMatches([canonical.Name], name[0],name[1],name[2]) ? key : null;
}

local function selected(text, pos, delimiter, group)
{
    local owner = ownerFor(group);
    if (owner == null) return null;
    local rows = locale.BackgroundFragments[owner], canonical = ::Const.Perks[group.ID].Descriptions;
    local selectedRow = null;
    foreach (index, value in group.Descriptions)
    {
        if (typeof value != "string" || !starts(text,pos,value) || !starts(text,pos+value.len(),delimiter)) continue;
        // Ambiguity, an edited slot or a competing duplicate invalidates the whole paragraph.
        if (selectedRow != null || index >= rows.len() || index >= canonical.len() || canonical[index] != value) return null;
        local row = rows[index];
        if (!locale.perkFingerprintMatches([value],row[0],row[1],row[2])) return null;
        selectedRow = row;
    }
    return selectedRow;
}

local function sentence(rows, first, last, prefix)
{
    local clause = rows[first][5], out = clause ? "" : (prefix == "" ? locale.BackgroundPrefixes["Is skilled in"] : prefix) + ": ";
    for (local i = first; i < last; ++i)
    {
        if (i > first) out += i + 1 == last ? " и " : ", ";
        out += rows[i][clause && i == first ? 4 : 3];
    }
    return out + ".\n";
}

local function paragraph(text, tree)
{
    if (typeof tree != "table" || text == "") return null;
    local pos = 0, out = "";
    foreach (pair in categories)
    {
        if (!tree.rawin(pair[0]) || typeof tree[pair[0]] != "array") return null;
        local groups = tree[pair[0]];
        if (groups.len() == 0) continue;
        local prefix = pair[1] + " ";
        if (!starts(text,pos,prefix)) return null;
        pos += prefix.len();
        local matched = [];
        foreach (i, group in groups)
        {
            local delimiter = i+1 == groups.len() ? ".\n" : (i+2 == groups.len() ? " and " : ", ");
            local row = selected(text,pos,delimiter,group);
            if (row == null) return null;
            matched.push(row);
            pos += row[0] + delimiter.len();
        }
        local start = 0;
        for (local end = 1; end <= matched.len(); ++end)
        {
            if (end < matched.len() && matched[end][5] == matched[start][5]) continue;
            out += sentence(matched,start,end,locale.BackgroundPrefixes[pair[1]]);
            start = end;
        }
    }
    return pos == text.len() ? out : null;
}

local function modifier(row, modifiers)
{
    local icon = row.rawin("icon") ? row.icon : null;
    foreach (spec in locale.BackgroundModifiers)
    {
        if (spec[0] != row.id || spec[2] != icon || row.text.len() < spec[3] ||
            !locale.perkFingerprintMatches([row.text.slice(0,spec[3])],spec[3],spec[4],spec[5])) continue;
        if (spec[1] == null) return !row.rawin("icon") && row.text.len() == spec[3] ? spec[6] : null;
        local source = row.id == 6 ? modifiers.Terrain : modifiers, key = spec[1];
        if (typeof source == "array")
        {
            if (typeof key != "integer" || key < 0 || key >= source.len()) return null;
        }
        else if (typeof source != "table" || !source.rawin(key)) return null;
        local value = source[key];
        if ((typeof value != "integer" && typeof value != "float") || value == 0) return null;
        local sign = value > 0 ? "+" : "-";
        local digits = row.id == 4 ? sign + (value < 0 ? -value : value) : sign + (value * 100) + "%";
        local color = value >= 0 ? ::Const.UI.Color.PositiveValue : ::Const.UI.Color.NegativeValue;
        local suffix = " [color=" + color + "]" + digits + "[/color]";
        return row.text.slice(spec[3]) == suffix ? spec[6] + suffix : null;
    }
    return null;
}

local function shape(row, id, type)
{
    return typeof row == "table" && row.rawin("id") && row.id == id && row.rawin("type") &&
        row.type == type && row.rawin("text") && typeof row.text == "string";
}

local function replaceText(result, original, index, value)
{
    if (value == null || value == original[index].text) return result;
    if (result == original) result = clone original;
    local row = clone original[index];
    row.text = value;
    result[index] = row;
    return result;
}

local function descriptionRows(owner, rows, withProse)
{
    if (typeof rows != "array") return rows;
    local out = rows;
    foreach (i, row in rows)
    {
        local text = null;
        if (withProse && i == 1 && shape(rows[0],2,"description") && shape(row,3,"text") && row.text != "")
        {
            text = paragraph(row.text,owner.m.PerkTreeDynamic);
            if (text == null) ++report.Unrecognized; else ++report.Paragraphs;
        }
        else if (shape(row,4,"hint") || shape(row,5,"hint") || shape(row,6,"hint"))
        {
            text = modifier(row,owner.m.Modifiers);
            if (text == null) ++report.Unrecognized; else ++report.Modifiers;
        }
        if (text != null) out = replaceText(out,rows,i,text);
    }
    return out;
}

local function typeLine(text)
{
    local prefix = "[color=%negative%]Background Type: ", ending = "[/color]\n\n";
    if (!starts(text,0,prefix) || text.len() <= prefix.len()+ending.len() || !starts(text,text.len()-ending.len(),ending)) return null;
    local finish = text.len()-ending.len(), pos = prefix.len(), labels = [], seen = {};
    while (pos < finish)
    {
        local next = text.find(", ",pos);
        if (next == null || next >= finish) next = finish;
        local token = text.slice(pos,next), match = null;
        foreach (key, en in ::Const.BackgroundTypeName)
        {
            if (typeof en != "string" || en != token) continue;
            if (match != null || !locale.BackgroundTypes.rawin(key) || seen.rawin(key)) return null;
            local spec = locale.BackgroundTypes[key];
            if (!locale.perkFingerprintMatches([en],spec[0],spec[1],spec[2])) return null;
            match = spec[3];
            seen[key] <- true;
        }
        if (match == null) return null;
        labels.push(match);
        if (next == finish) break;
        pos = next + 2;
        if (pos == finish) return null;
    }
    local out = "[color=%negative%]" + locale.BackgroundHeadings[0] + ": ";
    foreach (i, value in labels) out += (i ? ", " : "") + value;
    return out + ending;
}

local function headerRows(owner, rows, generic)
{
    if (typeof rows != "array" || rows.len() == 0) return rows;
    local out = rows, heading = locale.BackgroundHeadings, row = rows[0], name = owner.m.Name;
    if (typeof name == "string" && shape(row,1,"title"))
    {
        local text = row.text == "Background: " + name ? heading[1] + ": " + name :
            (row.text == "Background: Cultist " + name ? heading[1] + ": " + heading[2] + " " + name : null);
        if (text != null) { out = replaceText(out,rows,0,text); ++report.Titles; }
    }
    if (generic && rows.len() >= 4 && shape(rows[1],2,"description") && shape(rows[2],2,"description") && shape(rows[3],3,"text"))
    {
        local text = typeLine(rows[1].text);
        if (text != null) { out = replaceText(out,rows,1,text); ++report.Types; }
        else if (rows[1].text != "\n\n") ++report.Unrecognized;
    }
    return out;
}

locale.installBackgroundGroupText <- function()
{
    if (registered) return report;
    if (!locale.Enabled) { report.Status = "disabled"; return report; }
    if (!validData()) { report.Status = "data_incomplete"; return report; }
    if (!::getroottable().rawin("mods_hookExactClass")) { report.Status = "hook_unavailable"; return report; }
    report.Status = "registered";
    ::mods_hookExactClass("skills/backgrounds/character_background", function(o)
    {
        foreach (key in ["getBackgroundDescriptionTooltip","getGenericTooltip","getTooltip"])
            if (!(key in o) || typeof o[key] != "function") { report.Status = "producer_unavailable"; return; }
        local description = o.getBackgroundDescriptionTooltip;
        o.getBackgroundDescriptionTooltip = function(_desc)
        {
            local rows = description.call(this,_desc);
            if (!locale.Enabled) return rows;
            try { rows = descriptionRows(this,rows,_desc); } catch (error) { ++report.Errors; }
            logFirstChange();
            return rows;
        };
        local generic = o.getGenericTooltip;
        o.getGenericTooltip = function()
        {
            local rows = generic.call(this);
            if (!locale.Enabled) return rows;
            try { rows = headerRows(this,rows,true); } catch (error) { ++report.Errors; }
            logFirstChange();
            return rows;
        };
        local normal = o.getTooltip;
        o.getTooltip = function()
        {
            local rows = normal.call(this);
            if (!locale.Enabled) return rows;
            try { rows = headerRows(this,rows,false); } catch (error) { ++report.Errors; }
            logFirstChange();
            return rows;
        };
        report.Status = "attached";
    });
    registered = true;
    return report;
};
