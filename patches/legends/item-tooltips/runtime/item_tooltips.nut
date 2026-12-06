// Display-only projection for exact Legends 19.4.23 item classes.
local locale = ::BBRULegends;
// Use the VM's own table operations even if a foreign row shadows a method.
local plainTable = {};
local nativeRawIn = plainTable.rawin;
local nativeGetDelegate = plainTable.getdelegate;
local report = { Status = "new", Consumers = 0, Errors = 0, Classes = 0, Fields = 0, Calls = 0, MatchedCalls = 0, FieldsProjected = 0 };
locale.ItemTooltipReport <- report;

local function project(_item, _rows)
{
    if (typeof _rows != "array" || _item == null) return _rows;
    // The pinned MSU unwraps WeakTableRef in utils/globals.nut. A foreign
    // instance has no verified identity contract and is left untouched.
    if (typeof _item == "instance")
    {
        if (!("WeakTableRef" in ::getroottable()) || !(_item instanceof ::WeakTableRef) || _item.isNull())
            return _rows;
        _item = _item.get();
    }
    if (typeof _item != "table" || typeof _item.ClassNameHash != "integer") return _rows;
    // Legends serializes this native hash and resolves it to the full script
    // path when loading the very same item. No display getter is invoked here.
    local path = ::IO.scriptFilenameByHash(_item.ClassNameHash);
    if (typeof path != "string" || !locale.ItemTooltipData.rawin(path)) return _rows;
    local entry = locale.ItemTooltipData[path];
    if (typeof _item.m != "table" || typeof _item.m.ID != "string" || typeof _item.m.Name != "string"
        || _item.m.ID != entry.ID || _item.m.Name != entry.Title)
        return _rows;

    local title = -1;
    local description = -1;
    foreach (i, row in _rows)
    {
        if (typeof row != "table" || !nativeRawIn.call(row, "id") || !nativeRawIn.call(row, "type")) continue;
        if (typeof row.id != "integer" || typeof row.type != "string") continue;
        if (row.id == 1 && row.type == "title")
        {
            if (title != -1) return _rows;
            title = i;
        }
        else if (row.id == 2 && row.type == "description")
        {
            if (description != -1) return _rows;
            description = i;
        }
    }
    if (title == -1 || !nativeRawIn.call(_rows[title], "text") || _rows[title].text != entry.Title)
        return _rows;

    local replaceDescription = description != -1 && entry.Description != null
        && nativeRawIn.call(_rows[description], "text") && _rows[description].text == entry.Description[0];
    if (entry.Name == null && !replaceDescription) return _rows;
    // A foreign table delegate may define _cloned and mutate the source or RNG.
    // Validate every row that would be copied before cloning even the array.
    if ((entry.Name != null && nativeGetDelegate.call(_rows[title]) != null)
        || (replaceDescription && nativeGetDelegate.call(_rows[description]) != null))
        return _rows;
    local result = clone _rows;
    if (entry.Name != null)
    {
        result[title] = clone _rows[title];
        result[title].text = entry.Name;
    }
    if (replaceDescription)
    {
        result[description] = clone _rows[description];
        result[description].text = entry.Description[1];
    }
    report.MatchedCalls++;
    report.FieldsProjected += (entry.Name != null ? 1 : 0) + (replaceDescription ? 1 : 0);
    // Sampling is bounded across the process and records no game text or item IDs.
    if ((report.MatchedCalls == 1 || report.MatchedCalls == 16 || report.MatchedCalls == 128)
        && "logInfo" in ::getroottable())
    {
        try { ::logInfo("[BBRU Legends item tooltips] matched_calls=" + report.MatchedCalls + " fields=" + report.FieldsProjected); }
        catch (error) {}
    }
    return result;
}

local function enabled()
{
    return nativeRawIn.call(locale, "Enabled") && typeof locale.Enabled == "bool" && locale.Enabled;
}

local attached = [];
local function attach(o)
{
    if (!("tactical_helper_addHintsToTooltip" in o) || typeof o.tactical_helper_addHintsToTooltip != "function")
    {
        report.Status = "producer_unavailable";
        return;
    }
    for (local i = attached.len() - 1; i >= 0; --i)
    {
        // Squirrel containers transparently dereference weak references.
        local prior = attached[i];
        if (prior == o) return;
        if (prior == null) attached.remove(i);
    }
    local original = o.tactical_helper_addHintsToTooltip;
    o.tactical_helper_addHintsToTooltip = function(...)
    {
        local item = vargv.len() >= 3 ? vargv[2] : null;
        // A direct call preserves the current receiver and original exceptions
        // without passing them through Squirrel's native error-printing acall.
        local rows = null;
        switch (vargv.len())
        {
            case 4: rows = original(vargv[0], vargv[1], vargv[2], vargv[3]); break;
            case 5: rows = original(vargv[0], vargv[1], vargv[2], vargv[3], vargv[4]); break;
            default:
                // Preserve unfamiliar arities introduced by other UI hooks.
                vargv.insert(0, this);
                rows = original.acall(vargv);
        }
        if (!enabled()) return rows;
        report.Calls++;
        // Errors in the original call propagate. Only optional display work
        // is isolated so foreign objects cannot interrupt a working tooltip.
        try { return project(item, rows); }
        catch (error) { ++report.Errors; return rows; }
    };
    attached.push(o.weakref());
    ++report.Consumers;
    report.Status = "attached";
}

locale.installItemTooltips <- function()
{
    if (report.Status != "new") return report;
    if (!enabled()) { report.Status = "disabled"; return report; }
    local root = ::getroottable();
    if (!root.rawin("mods_hookNewObject") || typeof ::mods_hookNewObject != "function")
    {
        report.Status = "hook_unavailable";
        return report;
    }
    local hasResolver = false;
    try { hasResolver = typeof ::IO.scriptFilenameByHash == "function"; } catch (error) {}
    if (!hasResolver)
    {
        report.Status = "class_resolver_unavailable";
        return report;
    }
    foreach (path, entry in locale.ItemTooltipData)
    {
        report.Classes++;
        report.Fields += (entry.Name != null ? 1 : 0) + (entry.Description != null ? 1 : 0);
    }
    report.Status = "registered";
    ::mods_hookNewObject("ui/screens/tooltip/tooltip_events", attach);
    return report;
};
