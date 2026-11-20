using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Text.Json;
using StreetSlip;

internal static class Program
{
    [StructLayout(LayoutKind.Sequential)]
    internal struct Frame
    {
        public float x,z,heading,wheel,steer,lean,pitch,cameraX,cameraY,cameraZ,targetX,targetZ;
        public float kph,rpm,time,best,gateX,gateZ;
        public int gear,nextGate,state,impacts,place;
    }
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    internal delegate void Update(double delta, int keys, float padSteer,float padGas,float padBrake,ref Frame pose);
    [DllImport("StreetSlipMetal")] static extern void ssSetup(string resources);
    [DllImport("StreetSlipMetal")] static extern void ssMesh(int isCar,string group,string material,float[] vertices,int vertexCount,int[] indices,int indexCount);
    [DllImport("StreetSlipMetal")] static extern void ssActors(ActorPose[] actors,int count,float x,float z,float h);
    [DllImport("StreetSlipMetal")] static extern int ssRun(Update update,string capture,int fullHD);
    static DriveSession drive;
    static int previousKeys;
    static bool smoke;
    static string recordFile;

    static int Main(string[] args)
    {
        string assets=Path.GetFullPath(Path.Combine(AppContext.BaseDirectory,"../Midtown"));
        var map=JsonSerializer.Deserialize<District>(File.ReadAllText(Path.Combine(assets,"District.json")),new JsonSerializerOptions{IncludeFields=true});
        drive=new DriveSession(map);
        int capture=Array.IndexOf(args,"--smoke");
        smoke=capture>=0;
        recordFile=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"StreetSlip","seventh-sprint.txt");
        if (!smoke && File.Exists(recordFile) && float.TryParse(File.ReadAllText(recordFile),System.Globalization.NumberStyles.Float,System.Globalization.CultureInfo.InvariantCulture,out var t)) drive.Best=t;
        ssSetup(assets);
        foreach (var name in new[]{"TimesSquare","BMW1M","Residents","Traffic","Concept"})
        {
            using var f=File.OpenRead(Path.Combine(assets,name+".bytes"));
            MeshContent.Read(f,(group,material,v,i)=>ssMesh(Array.IndexOf(new[]{"TimesSquare","BMW1M","Residents","Traffic","Concept"},name),group,material,v,v.Length/8,i,i.Length));
        }
        return ssRun(UpdateGame,smoke ? args[capture+1] : "", Array.IndexOf(args,"--1080p")>=0 ? 1 : 0);
    }

    static void UpdateGame(double delta,int keys,float padSteer,float padGas,float padBrake,ref Frame p)
    {
        int pressed=keys & ~previousKeys;
        previousKeys=keys;
        if ((pressed&32)!=0) drive.Reset(drive.State!=RunState.Roaming);
        if ((pressed&64)!=0) drive.Reset(drive.State==RunState.Roaming);
        var input=new Controls {throttle=Math.Max(padGas,(keys&1)!=0?1:0),brake=Math.Max(padBrake,(keys&2)!=0?1:0),
            steer=Math.Clamp(((keys&8)!=0?1:0)-((keys&4)!=0?1:0)+padSteer,-1,1),handbrake=(keys&16)!=0};
        float best=drive.Best;
        drive.Advance(delta,input);
        if (!smoke && drive.Best!=best)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(recordFile));
            File.WriteAllText(recordFile,drive.Best.ToString("R",System.Globalization.CultureInfo.InvariantCulture));
        }
        var gate=drive.Map.gates[Math.Min(drive.NextGate,drive.Map.gates.Length-1)];
        p=new Frame{x=drive.X,z=drive.Z,heading=drive.Heading,wheel=drive.WheelAngle,steer=drive.Steer,lean=drive.Lean,pitch=drive.Pitch,
            cameraX=drive.CameraX,cameraY=drive.CameraY,cameraZ=drive.CameraZ,targetX=drive.TargetX,targetZ=drive.TargetZ,kph=drive.Kph,rpm=drive.RPM,
            time=drive.Time,best=drive.Best,gateX=gate.x,gateZ=gate.z,gear=drive.Gear,nextGate=drive.NextGate,state=(int)drive.State,impacts=drive.Impacts,place=drive.Life.Place};
        ssActors(drive.Life.Actors,drive.Life.Actors.Length,drive.X,drive.Z,drive.Heading);
    }
}
