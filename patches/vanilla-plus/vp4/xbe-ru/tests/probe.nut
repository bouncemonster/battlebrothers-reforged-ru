local before = ::Rosetta.translate("Fearsome Foursome");
if (before == "Fearsome Foursome") throw "Missing Russian origin name: Fearsome Foursome";
print("PASS XBE origin has a Russian name\n");
local skillName = ::Rosetta.translate("Divine Split");
if (skillName == "Divine Split") throw "Missing Russian skill name: Divine Split";
print("PASS XBE active skill has a Russian name\n");
if (::Rosetta.translate("dirt") != "dirt" || ::Rosetta.translate("body") != "body")
    throw "Technical sprite keys were translated";
print("PASS sprite identifiers remain unchanged\n");
::Rosetta.activate(null);
if (::Rosetta.translate("Fearsome Foursome") != "Fearsome Foursome")
    throw "Disabled locale changed the source name";
print("PASS disabled localization preserves English\n");
::Rosetta.activate("ru");
if (::Rosetta.translate("Fearsome Foursome") != before)
    throw "Russian locale cannot be restored";
print("PASS Russian locale restores the translation\n");
if (!("BBRUXbeRU" in getroottable()) || !::BBRUXbeRU.Ready || ::BBRUXbeRU.Added != 57)
    throw "The reviewed 57 missing keys were not installed";
print("PASS all 57 reviewed missing keys registered\n");
foreach (value in ["Fearsome Foursome!", "A Divine Split", "Cursed Thrust (modified)",
    "Once a member of an unrelated treasure hunting crew, Dietrich began a different story."])
    if (::Rosetta.translate(value) != value) throw "Unrelated source text was changed";
print("PASS unrelated and changed source strings remain unchanged\n");
local stock = ::Rosetta.maps.ru.strs["Fearsome Foursome"];
::Rosetta.maps.ru.strs["Fearsome Foursome"] = "Проверенный сторонний перевод";
if (!::BBRUXbeRU.install() || ::BBRUXbeRU.Added != 0 || ::BBRUXbeRU.Preserved != 57
    || ::Rosetta.translate("Fearsome Foursome") != "Проверенный сторонний перевод")
    throw "Repeated installation replaced existing translations";
::Rosetta.maps.ru.strs["Fearsome Foursome"] = stock;
print("PASS repeated registration preserves existing translations and rule count\n");
