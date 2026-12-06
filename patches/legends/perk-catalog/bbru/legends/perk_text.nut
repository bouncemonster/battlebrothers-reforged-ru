// Display-only localization for Legends 19.4.23, installed after mod_legends.
// The game reads Const.Strings for skills and keeps independent Name/Tooltip
// copies in registered perk definitions. LookupMap shares those definition objects.
if (!::getroottable().rawin("BBRULegends") || ::BBRULegends.rawin("installPerkText")) return;

::BBRULegends.perkFingerprintMatches <- function(parts, size, h1, h2)
{
    local left = 0x5ee551, right = 0x8bcf73, length = 0;
    foreach (part in parts)
    {
        length += part.len();
        if (length > size) return false;
        for (local i = 0; i < part.len(); ++i)
        {
            local octet = part[i] & 255;
            left = ((left * 127) ^ octet) & 0xffffff;
            right = (((right ^ octet) * 113) + 0x931) & 0xffffff;
        }
    }
    return length == size && left == h1 && right == h2;
};

::BBRULegends.installPerkText <- function()
{
    local locale = ::BBRULegends;
    local report = {
        Status = "disabled", SourceTranslated = 0, SourceAlready = 0,
        SourceMissing = [], SourceMismatch = [], DefinitionTranslated = 0,
        DefinitionAlready = 0, DefinitionMissing = [], DefinitionMismatch = [],
        DefinitionSourceSkipped = 0, MissingObjects = {}, IdentityMismatch = [], TemplateIssues = [], TemplateTranslated = 0, TemplateAlready = 0
    };
    locale.PerkTextReport <- report;
    if (!locale.Enabled) return report;

    local function ownsTable(parent, key)
    {
        return typeof parent == "table" && parent.rawin(key) && typeof parent[key] == "table";
    }

    local root = ::getroottable();
    if (!ownsTable(root, "Const") || !ownsTable(::Const, "Strings") || !ownsTable(::Const, "Perks")
        || !::Const.Perks.rawin("PerkDefObjects") || typeof ::Const.Perks.PerkDefObjects != "array")
    {
        report.Status = "registries_unavailable";
        return report;
    }
    if (!locale.rawin("PerkTextRows") || typeof locale.PerkTextRows != "array"
        || !ownsTable(locale, "PerkTextBindings"))
    {
        report.Status = "catalog_unavailable";
        return report;
    }

    // Stock Captain inserts a live PositiveValue color in exactly one color tag.
    // Normalize only this field and this tag; the full remaining message is fingerprinted.
    local captain = "PerkDescription.Captain";
    local colorMarker = "[color=%bbru_positive_value%]";
    local liveTag = null;
    if (ownsTable(::Const, "UI") && ownsTable(::Const.UI, "Color") && ::Const.UI.Color.rawin("PositiveValue"))
    {
        local color = ::Const.UI.Color.PositiveValue;
        if (typeof color == "string" && color.len() == 7 && color.slice(0, 1) == "#")
        {
            local valid = true;
            for (local i = 1; i < color.len(); ++i)
                if ("0123456789abcdefABCDEF".find(color.slice(i, i + 1)) == null) valid = false;
            if (valid) liveTag = "[color=" + color + "]";
        }
    }

    local function replaceSingleTag(text, from, to)
    {
        if (typeof text != "string" || from == null || to == null) return null;
        local start = text.find(from);
        if (start == null) return null;
        local end = start + from.len();
        if (end < text.len() && text.find(from, end) != null) return null;
        return text.slice(0, start) + to + text.slice(end);
    }

    // RF052 fingerprint of the original UTF-8 bytes. Both accumulators stay in int32 range.
    local function matches(value, row)
    {
        if (row[0] == captain) value = replaceSingleTag(value, liveTag, colorMarker);
        if (typeof value != "string" || value.len() != row[1]) return false;
        return locale.perkFingerprintMatches([value], row[1], row[2], row[3]);
    }

    local rows = {};
    foreach (row in locale.PerkTextRows)
    {
        if (typeof row != "array" || row.len() != 5 || typeof row[0] != "string"
            || !(row[0].find("PerkName.") == 0 || row[0].find("PerkDescription.") == 0)
            || typeof row[1] != "integer" || row[1] < 0
            || typeof row[2] != "integer" || row[2] < 0 || row[2] > 0xffffff
            || typeof row[3] != "integer" || row[3] < 0 || row[3] > 0xffffff
            || typeof row[4] != "string" || row[4].len() == 0 || rows.rawin(row[0]))
        {
            report.Status = "invalid_catalog";
            return report;
        }
        rows[row[0]] <- row;
    }

    // Sorted signatures cover all 749 field keys and the complete 375-registration
    // identity manifest, including destinations, script, multiplicity and field order.
    local keys = [], bindingLines = [];
    foreach (field, row in rows) keys.push(field + "\n");
    foreach (id, binding in locale.PerkTextBindings)
    {
        if (typeof id != "string" || typeof binding != "array" || binding.len() != 5
            || typeof binding[0] != "string" || typeof binding[1] != "string"
            || typeof binding[2] != "string" || typeof binding[3] != "string"
            || typeof binding[4] != "integer" || binding[4] < 1)
        {
            report.Status = "invalid_catalog";
            return report;
        }
        bindingLines.push(id + "|" + binding[0] + "|" + binding[1] + "|" + binding[2] + "|"
            + binding[3] + "|" + binding[4] + "\n");
    }
    keys.sort();
    bindingLines.sort();
    if (keys.len() != 749 || !locale.perkFingerprintMatches(keys, 22735, 16556487, 10202822)
        || bindingLines.len() != 368 || !locale.perkFingerprintMatches(bindingLines, 55456, 9089557, 3319603))
    {
        report.Status = "invalid_catalog";
        return report;
    }
    if (!locale.rawin("validatePerkTreeData") || !locale.validatePerkTreeData() || !locale.rawin("installPerkGroups"))
    {
        report.Status = "invalid_tree_catalog";
        return report;
    }

    local accepted = {};
    foreach (field, row in rows)
    {
        local dot = field.find(".");
        local group = field.slice(0, dot), key = field.slice(dot + 1);
        if (!ownsTable(::Const.Strings, group) || !::Const.Strings[group].rawin(key))
        {
            report.SourceMissing.push(field);
            continue;
        }
        local target = ::Const.Strings[group];
        local ru = row[0] == captain ? replaceSingleTag(row[4], colorMarker, liveTag) : row[4];
        if (ru == null)
        {
            report.SourceMismatch.push(field);
            continue;
        }
        if (target[key] == ru || (group == "PerkDescription" && locale.isManagedPerkSource(key, target[key]))) report.SourceAlready++;
        else if (matches(target[key], row))
        {
            target[key] = ru;
            report.SourceTranslated++;
        }
        else
        {
            report.SourceMismatch.push(field);
            continue;
        }
        accepted[field] <- ru;
    }

    local seen = {};
    foreach (def in ::Const.Perks.PerkDefObjects)
    {
        if (typeof def != "table" || !def.rawin("ID") || typeof def.ID != "string"
            || !locale.PerkTextBindings.rawin(def.ID)) continue;
        local binding = locale.PerkTextBindings[def.ID];
        if (!def.rawin("Const") || def.Const != binding[0] || !def.rawin("Script") || def.Script != binding[1])
        {
            report.IdentityMismatch.push(def.ID);
            continue;
        }
        if (!seen.rawin(def.ID)) seen[def.ID] <- 0;
        seen[def.ID]++;
        foreach (index, prop in ["Name", "Tooltip"])
        {
            local field = binding[2 + index];
            if (!rows.rawin(field)) continue;
            if (!accepted.rawin(field))
            {
                report.DefinitionSourceSkipped++;
                continue;
            }
            if (!def.rawin(prop))
            {
                report.DefinitionMissing.push(def.ID + "." + prop);
                continue;
            }
            local ru = accepted[field];
            if (def[prop] == ru || (prop == "Tooltip" && locale.isManagedPerkDefinition(def, def[prop]))) report.DefinitionAlready++;
            else if (matches(def[prop], rows[field]))
            {
                def[prop] = ru;
                report.DefinitionTranslated++;
            }
            else report.DefinitionMismatch.push(def.ID + "." + prop);
        }
    }

    foreach (id, binding in locale.PerkTextBindings)
    {
        if (!rows.rawin(binding[2]) && !rows.rawin(binding[3])) continue;
        local count = seen.rawin(id) ? seen[id] : 0;
        if (count < binding[4]) report.MissingObjects[id] <- binding[4] - count;
    }
    ::BBRULegends.applyPerkTemplate(rows, accepted, matches, report);
    report.GroupHooksInstalled <- locale.installPerkGroups(accepted);
    local incomplete = !report.GroupHooksInstalled || report.TemplateIssues.len() || report.SourceMissing.len() || report.SourceMismatch.len()
        || report.DefinitionMissing.len() || report.DefinitionMismatch.len()
        || report.IdentityMismatch.len() || report.MissingObjects.len();
    report.Status = incomplete ? "partial" : "completed";
    return report;
};
