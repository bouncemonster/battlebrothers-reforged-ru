// Preserve the original VP3 33+8+65 contract in the seven-mod profile.
// Its four samples are compared to an exact 14-input baseline. Three remain
// unchanged; A Divine Split explicitly exercises AC's existing recursive rule.
// The earlier strict failure is retained in runs/final-fifteen-diagnostic/.
::runXBEChecks <- function(requireThat) {
    if (!::Hooks.hasMod("mod_bbru_xbe_ru")) return;
    local cases=dofile("xbe_cases.nut"), comparison=dofile("xbe_baseline.nut");
    local before=::Rosetta.translate("Fearsome Foursome");
    requireThat(before!="Fearsome Foursome","XBE origin has a Russian name");
    requireThat(::Rosetta.translate("Divine Split")!="Divine Split","XBE active skill has a Russian name");
    requireThat(::Rosetta.translate("dirt")=="dirt" && ::Rosetta.translate("body")=="body",
        "sprite identifiers remain unchanged");
    ::Rosetta.activate(null);
    requireThat(::Rosetta.translate("Fearsome Foursome")=="Fearsome Foursome","disabled localization preserves English");
    ::Rosetta.activate("ru");
    requireThat(::Rosetta.translate("Fearsome Foursome")==before,"Russian locale restores the translation");
    requireThat(::BBRUXbeRU.Ready && ::BBRUXbeRU.Added==57,"all 57 reviewed missing keys registered");
    print("XBE INSTALL\tinitial\t"+::BBRUXbeRU.Added+"\t"+::BBRUXbeRU.Preserved+"\n");
    local matched=comparison.len()==4, negatives=0, composition=false;
    foreach(sample in comparison) {
        local after=::Rosetta.translate(sample.input);
        if(sample.input=="A Divine Split") {
            composition=sample.before=="A Divine Split" && after=="Божественное рассечение";
        } else {
            negatives++;
            matched=matched && after==sample.before;
        }
        print("XBE BASELINE\t"+sample.input+"\t"+sample.before+"\t"+after+"\n");
        if(sample.before!=sample.input)
            print("FINDING Original VP3 identity sample already changes in seven-mod baseline: "+sample.input+" -> "+sample.before+"\n");
    }
    local unknown="A Completely Uncatalogued Granite Teapot";
    requireThat(matched && negatives==3 && ::Rosetta.translate(unknown)==unknown,
        "XBE overlay preserves three negative baseline outputs and leaves a new wholly unknown A-name unchanged");
    local provedRule=false;
    foreach(key,rules in ::Rosetta.maps.ru.rules) foreach(rule in rules) {
        if(rule.en!="A <name:str>")continue;
        local captures=::Rosetta.matchParts("A Divine Split",rule.parts);
        if(captures!=null && rule.ru.len()==1 && typeof rule.ru[0]=="table" && rule.ru[0].flags=="t") {
            local rendered=::Rosetta.useRule(rule,"A Divine Split",captures);
            provedRule=captures.name=="Divine Split" && rendered=="Божественное рассечение";
            print("FOREIGN RULE\t"+rule.en+"\t"+captures.name+"\t"+rendered+"\n");
        }
    }
    requireThat(composition && provedRule,
        "accepted AC recursive composition translates A Divine Split after the XBE exact key becomes available");
    print("FINDING Accepted scope: Rosetta is global and compositional; AC A-name recursion intentionally expands the newly known Divine Split key\n");
    local stock=::Rosetta.maps.ru.strs["Fearsome Foursome"];
    ::Rosetta.maps.ru.strs["Fearsome Foursome"]="Проверенный сторонний перевод";
    requireThat(::BBRUXbeRU.install() && ::BBRUXbeRU.Added==0 && ::BBRUXbeRU.Preserved==57
        && ::Rosetta.translate("Fearsome Foursome")=="Проверенный сторонний перевод",
        "repeated XBE registration preserves existing translations and rule count");
    ::Rosetta.maps.ru.strs["Fearsome Foursome"]=stock;
    print("XBE INSTALL\trepeated\t"+::BBRUXbeRU.Added+"\t"+::BBRUXbeRU.Preserved+"\n");
    foreach(entry in cases) {
        local actual=::Rosetta.translate(entry.input);
        ::Rosetta.activate(null);
        local disabled=::Rosetta.translate(entry.input);
        ::Rosetta.activate("ru");
        if(actual!=entry.expected_ru) print("XBE MISMATCH "+entry.id+" GOT "+actual+"\n");
        requireThat(actual==entry.expected_ru && disabled==entry.input,"XBE corpus "+entry.id+" exact Russian and disabled-locale output");
        print("XBE CORPUS CASE\t"+entry.id+"\n");
    }
    local composed=::Rosetta.translate("Cursed Fearsome Foursome");
    print("TAIL PATTERN\tCursed Fearsome Foursome\t"+composed+"\t"+::Rosetta.translate("Fearsome Foursome")+"\n");
    requireThat(composed=="Проклятый Fearsome Foursome" && ::Rosetta.translate("Fearsome Foursome")!="Fearsome Foursome",
        "Standout Cursed str capture demonstrably retains its English suffix without recursive translation");
    print("FINDING Synthetic composed name demonstrates Standout <s:str> without :t; this is pattern behavior, not a verified in-game actor name\n");
};
