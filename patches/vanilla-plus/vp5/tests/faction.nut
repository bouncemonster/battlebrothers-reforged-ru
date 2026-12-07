// Exact candidate-only regression; baseline reproduction is retained in the private round evidence.

::checks <- 0;
function ck(v, label) { if (!v) throw "CHECK_FAILED "+label; ++::checks; }
::captured <- null;
::mods_hookChildren <- function(path, cb) { ck(path=="factions/faction_action","hook path"); ::captured=cb; };
::mods_getMember <- function(o,n) { return o[n]; };
::mods_override <- function(o,n,f) { o[n]=f; };
::mode <- "ok";
::counts <- { tile=0, dist=0, get=0 };
::seen <- [];
::source <- [];
::manager <- {
 getSettlements = function() { ++::counts.get; return ::source; }
};
::World <- { EntityManager = { get = function(){ return ::manager; } } };
::o <- null;
::token <- {};
::ret <- {};
function makeSettlement(v, fail=false) {
 return { getFlags = function() {
  if (fail) throw ::token;
  return { get=function(k) { ck(k=="IsPlayerBase","flag key"); return v; } };
 }};
}
function init(file) {
 ::o={
  World=::World,
  getTileToSpawnLocation = function(a,b,c,d,e,f,g,h,i,j) {
   ++::counts.tile; ::seen=[a,b,c,d,e,f,g,h,i,j];
   if (::mode=="tile-throw") throw ::token;
   local s=::manager.getSettlements();
   if (::mode=="nested" || ::mode=="dist-throw") {
    local d=::o.getDistanceToSettlements("from");
    ck(d==s.len(),"nested distance");
    ck(::manager.getSettlements().len()==s.len(),"nested restore");
   }
   return ::mode=="return-null" ? null : ::ret;
  },
  getDistanceToSettlements=function(from) {
   ++::counts.dist;
   ck(from=="from","from argument");
   if (::mode=="dist-throw") throw ::token;
   return ::manager.getSettlements().len();
  }
 };
 dofile(file); ::captured(::o);
}
local initial=::manager.getSettlements;
function reset(orig, settlements, state) {
 ::manager.getSettlements=orig; ::source=settlements; ::mode=state;
 ::counts.tile=0; ::counts.dist=0; ::counts.get=0; ::seen=[];
}
local args=[9,[7],4,800,400,5,6,"tile",0.2,0.8];
local mixed=[makeSettlement(true),makeSettlement(false),makeSettlement(null),makeSettlement(0)];
local only=[makeSettlement(true)];
local empty=[];
local cases=[[mixed,3],[only,0],[empty,0]];
foreach(file in [vargv[0]]) {
 init(file);
 foreach(c in cases) {
  reset(initial,c[0],"ok");
  ck(::o.getDistanceToSettlements("from")==c[1],"distance");
  ck(::manager.getSettlements==initial,"restore distance");
  ck(::counts.dist==1 && ::counts.get==1,"distance calls");
  ck(::source==c[0],"source identity");
  reset(initial,c[0],"nested");
  local argv=[::o]; argv.extend(args); local rv=::o.getTileToSpawnLocation.acall(argv);
  ck(rv==::ret,"return identity");
  ck(::manager.getSettlements==initial,"restore tile");
  ck(::counts.tile==1 && ::counts.dist==1 && ::counts.get==3,"nested counts");
  foreach(i,v in args) ck(::seen[i]==v,"forwarded arg");
  reset(initial,c[0],"return-null");
  ck(::o.getTileToSpawnLocation()==null,"null result");
  ck(::manager.getSettlements==initial,"restore null");
  ck(::seen.len()==10 && ::seen[0]==10 && ::seen[1].len()==0 && ::seen[2]==7 && ::seen[3]==1000 && ::seen[4]==1000 && ::seen[5]==7 && ::seen[6]==7 && ::seen[7]==null && ::seen[8]==0.0 && ::seen[9]==1.0,"defaults");
 }
 print("NORMAL "+file+" PASS\n");
}
foreach(file in [vargv[0]]) {
 init(file);
 foreach(c in [["tile-throw",mixed,true],["dist-throw",mixed,false],["dist-throw",mixed,true],["ok",[makeSettlement(false,true)],true],["ok",[makeSettlement(false,true)],false]]) {
  reset(initial,c[1],c[0]); local caught=false;
  try { if(c[2]) ::o.getTileToSpawnLocation(); else ::o.getDistanceToSettlements("from"); } catch(e) { ck(e==::token,"exception identity"); caught=true; }
  ck(caught,"exception propagated");
  ck(::manager.getSettlements==initial,"restoration after propagated exception");
  ::manager.getSettlements=initial;
 }
 print("EXCEPTIONS "+file+" PASS\n");
}
print("FACTION_RESTORE_PASS "+::checks+" checks\n");
