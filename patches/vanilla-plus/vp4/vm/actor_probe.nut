// Narrow standalone probe. Synthetic actor/container/log/RNG boundary;
// actual unchanged Standout cursed_effect and stdlib 2.6 Rand implementation.
::Math <- {rand = @(a,b) a};
::std <- {Util={}};
dofile("stdlib_rand.nut");
::StandoutEnemies <- {Mod={}};
::inherit <- @(path, prototype) prototype;
::Const <- {UI={getColorizedEntityName=@(entity) "visible-fixture"}};
::probeLog <- [];
::Tactical <- {EventLog={log=function(text){::probeLog.push(text);}}};
dofile("cursed_effect.nut");
if ("actor" in getroottable()) throw "probe must not supply a global actor";

foreach (spec in [
    {name="resistant_visible_winning_roll",resistant=true,hidden=false,win=true,expectError=true},
    {name="resistant_hidden_winning_roll",resistant=true,hidden=true,win=true,expectError=true},
    {name="nonresistant_control",resistant=false,hidden=false,win=true,expectError=false},
    {name="resistant_failing_roll_control",resistant=true,hidden=false,win=false,expectError=false}
]) {
    local state={rng=0,properties=0,hiddenCalls=0};
    local target={
        getCurrentProperties=function(){state.properties++; return {IsResistantToAnyStatuses=spec.resistant};},
        isHiddenToPlayer=function(){state.hiddenCalls++;return spec.hidden;}
    };
    ::Math.rand=function(a,b){state.rng++;return spec.win?a:b;};
    local instance=clone ::cursed_effect;
    instance.getContainer <- @() {getActor=@() target};
    ::probeLog.clear();
    local value=null, error=null;
    try {value=instance.checkResist();} catch(e){error=e.tostring();}
    local expected=spec.expectError
        ? error!=null && error.find("actor")!=null && state.hiddenCalls==0 && ::probeLog.len()==0
        : error==null && value==false && state.hiddenCalls==0 && ::probeLog.len()==0;
    expected=expected && state.properties==1 && state.rng==(spec.resistant?1:0);
    print("CASE\t"+spec.name+"\t"+(expected?"EXPECTED":"UNEXPECTED")+"\t"+
        (error==null?"none":error)+"\t"+state.rng+"\t"+state.properties+"\t"+
        state.hiddenCalls+"\t"+::probeLog.len()+"\n");
    if (!expected) throw "unexpected actor probe result: "+spec.name;
}
print("PROBE EXPECTED DEFECT REPRODUCED\n");
