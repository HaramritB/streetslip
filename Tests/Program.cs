using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using StreetSlip;

string assets=Path.GetFullPath(args.Length>0?args[0]:"StreetSlip/Assets/Resources/Midtown");
T Read<T>(string name)=>JsonSerializer.Deserialize<T>(File.ReadAllText(Path.Combine(assets,name+".json")),new JsonSerializerOptions{IncludeFields=true});
var map=Read<District>("District");
void Check(bool ok,string message){if(!ok)throw new Exception(message);Console.WriteLine("PASS  "+message);}
var palette=Read<Palette>("Materials").materials.ToDictionary(m=>m.name);
var groups=new HashSet<string>();
var poses=new HashSet<string>();
foreach(string name in new[]{"TimesSquare","BMW1M","Residents","Traffic","Concept"})
{
    int triangles=0;
    using var f=File.OpenRead(Path.Combine(assets,name+".bytes"));
    MeshContent.Read(f,(g,m,v,i)=>{
        if(!palette.ContainsKey(m) || i.Any(n=>n<0 || n>=v.Length/8) || v.Any(n=>!float.IsFinite(n)) || i.Length%3!=0)throw new Exception("Invalid mesh "+g);
        if(name=="BMW1M")groups.Add(g);
        if(name=="Residents")poses.Add(g);
        triangles+=i.Length/3;
    });
    Check(triangles>10000,name+" has "+triangles+" validated triangles");
}
Check(map.people.Select(p=>p.model).Distinct().All(model=>Enumerable.Range(0,18).All(pose=>poses.Contains($"p{model}_{pose}"))),
    "every placed resident has idle, walk, talk and listen poses");
Check(Read<WheelSet>("Wheels").wheels.Length==4 && groups.Count==5,"independent body and four wheel assemblies");
foreach(var m in palette.Values)
foreach(var f in new[]{m.texture,m.emissionMap,m.roughnessMap})if(!string.IsNullOrEmpty(f)&&!File.Exists(Path.Combine(assets,f)))throw new Exception(f);
Check(map.roads.Length>50 && map.gates.Length==5,"district includes road network and five ordered gates");
var gas=new Controls{throttle=1};
DriveSession Run(int hz,double seconds,Controls controls){
    var d=new DriveSession(ContactWorld());d.Reset(false);
    for(int i=0;i<hz*seconds;i++)d.Advance(1d/hz,controls);
    return d;
}
var a=Run(30,3,gas);var b=Run(144,3,gas);
Check(Math.Abs(a.X-b.X)<.01 && Math.Abs(a.Speed-b.Speed)<.01,"30 and 144 Hz give the same 3 s drive");
float top=a.Kph;
for(int i=0;i<60;i++)a.Advance(1d/60,new Controls{brake=1});
Check(top>50 && a.Kph<top*.4,"braking reduces speed from "+top.ToString("F1")+" to "+a.Kph.ToString("F1")+" km/h");
for(int i=0;i<120;i++)a.Advance(1d/60,new Controls{brake=1});
Check(a.Speed < -1 && a.Gear==-1,"reverse engages after braking");
a=new DriveSession(map);
for(int i=0;i<600;i++)a.Advance(1d/60,new Controls{throttle=1,steer=i>90?.8f:0});
Check(a.Impacts>0,"steering into a mapped curb produces a collision");
a.Reset(true);
float minimumDistance=float.MaxValue;
for(int i=0;i<60*70 && a.State!=RunState.Finished;i++){
    var target=map.gates[a.NextGate];
    float desired=(float)Math.Atan2(target.x-a.X,a.Z-target.z);
    float angle=(float)Math.Atan2(Math.Sin(desired-a.Heading),Math.Cos(desired-a.Heading));
    a.Advance(1d/60,new Controls{throttle=a.Kph<90?1:0,steer=Math.Clamp(angle*2.7f,-1,1)});
    foreach(var e in map.edges){
        DriveSession.Nearest(e,a.X,a.Z,out var x,out var z);
        minimumDistance=Math.Min(minimumDistance,(float)Math.Sqrt((x-a.X)*(x-a.X)+(z-a.Z)*(z-a.Z)));
    }
}
Check(a.State==RunState.Finished && a.NextGate==5 && a.Best==a.Time && a.Impacts==0,"complete the mapped sprint in "+a.Time.ToString("F2")+" s without hitting a curb");
Check(minimumDistance>1,"route stays inside the mapped carriageway");
float record=a.Best;a.Reset(false);a.Advance(.1,gas);
Check(a.State==RunState.Roaming && a.Time==0 && a.Best==record,"free roam, reset and best-time retention");

// Isolate straight-on contacts so a nearby curb or another driver cannot mask a failure.
District ContactWorld() => new District {
    edges=Array.Empty<Edge>(),solids=Array.Empty<Edge>(),roads=Array.Empty<Road>(),
    parked=Array.Empty<ParkedCar>(), people=Array.Empty<PersonPath>(),
    gates=new[]{new Gate{x=0,z=-90}},trafficLoop=new[]{
        new Gate{x=100,z=100},new Gate{x=190,z=100},new Gate{x=190,z=180},new Gate{x=100,z=180}}
};
DriveSession ApproachObstacle(District world)
{
    var car=new DriveSession(world);car.Reset(false);
    for(int i=0;i<240;i++)car.Advance(1d/60,gas);
    return car;
}
var scenario=ContactWorld();
scenario.parked=new[]{new ParkedCar{x=0,z=-12}};
var parkedContact=ApproachObstacle(scenario);
Check(parkedContact.Life.CarContacts>0 && parkedContact.Z>=-8.0 && parkedContact.Z < -7 && parkedContact.Kph<1,$"parked car stops the player at bumper clearance (z={parkedContact.Z:F3}, speed={parkedContact.Kph:F3}, contacts={parkedContact.Life.CarContacts})");
scenario=ContactWorld();scenario.people=new[]{new PersonPath{az=-12,bz=-12,scale=1}};
var crossing=ApproachObstacle(scenario);
Check(crossing.Life.PersonContacts>0 && crossing.Z>=-9.6 && crossing.Z< -9 && crossing.Kph<1,"pedestrian capsule blocks a sustained throttle input");
scenario=ContactWorld();scenario.solids=new[]{new Edge{ax=-2,bx=2,az=-12,bz=-12}};
var post=ApproachObstacle(scenario);
Check(post.Impacts>0 && post.Z>=-9.90 && post.Z< -9,"solid building or fixture edge blocks the car");
scenario=ContactWorld();var duel=new DriveSession(scenario);
var rival=duel.Life.Actors[0];duel.X=rival.x;duel.Z=rival.z+7;duel.VZ=-13;
for(int i=0;i<30;i++)duel.Advance(1d/60,default);
Check(duel.Life.CarContacts>0 && duel.Life.Actors[0].z<rival.z-.4f,"two moving chassis exchange momentum on contact");

var roam=new DriveSession(map);roam.Reset(false);
var visits=Enumerable.Range(0,6).Select(_=>new HashSet<int>()).ToArray();
for(int second=0;second<190;second++)
{
    for(int h=0;h<30;h++)roam.Advance(1d/30,default);
    for(int i=0;i<6;i++)
    for(int j=0;j<map.trafficLoop.Length;j++)
    {
        var car=roam.Life.Actors[i];var node=map.trafficLoop[j];
        if(Math.Sqrt(Math.Pow(car.x-node.x,2)+Math.Pow(car.z-node.z,2))<15)visits[i].Add(j);
    }
}
for(int i=0;i<6;i++)if(visits[i].Count<map.trafficLoop.Length)Console.WriteLine($"Traffic {i} at {roam.Life.Actors[i].x:F1},{roam.Life.Actors[i].z:F1} visits {string.Join(",",visits[i])}");
Check(visits.All(v=>v.Count==map.trafficLoop.Length),
    "six free-roam traffic cars traverse every junction on the loop ("+string.Join(", ",visits.Select(v=>v.Count))+")");
