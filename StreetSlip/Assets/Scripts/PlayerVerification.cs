using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace StreetSlip
{
    // Opt-in replay runs inside the shipped player, through the live input/physics/render loop.
    internal sealed class PlayerVerification
    {
        readonly string folder;
        readonly List<float> frames=new List<float>();
        float age,phaseAge,peak,finishTime;
        int phase,finishPlace;
        Vector2 trafficStart;
        bool hit;
        public static PlayerVerification FromArguments()
        {
            var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-streetslip-verify");
            return i>=0 && i+1<args.Length ? new PlayerVerification(args[i+1]) : null;
        }
        PlayerVerification(string path){folder=Path.GetFullPath(path);Directory.CreateDirectory(folder);}
        public Controls Read(DriveSession d)
        {
            float dt=Time.unscaledDeltaTime;
            age+=Mathf.Min(.2f,dt);phaseAge+=Mathf.Min(.2f,dt);peak=Mathf.Max(peak,d.Kph);
            if(age>95){End(d,false);return default;}
            if(phase==0)
            {
                if(phaseAge>1){ScreenCapture.CaptureScreenshot(Path.Combine(folder,"grid.png"));Next();}
                return default;
            }
            if(phase==1)
            {
                if(phaseAge>2 && phaseAge<15)frames.Add(dt*1000);
                if(phaseAge>4 && !File.Exists(Path.Combine(folder,"race.png")) && Time.frameCount%30==0)
                    ScreenCapture.CaptureScreenshot(Path.Combine(folder,"race.png"));
                if(d.State==RunState.Finished)
                {
                    finishTime=d.Time;finishPlace=d.Life.Place;ScreenCapture.CaptureScreenshot(Path.Combine(folder,"finish.png"));Next();
                    return default;
                }
                var g=d.Map.gates[d.NextGate];float s=Mathf.Sin(d.Map.spawnHeading),c=Mathf.Cos(d.Map.spawnHeading);
                float desired=Mathf.Atan2(g.x+c*2.2f-d.X,d.Z-g.z-s*2.2f);
                float angle=Mathf.DeltaAngle(d.Heading*Mathf.Rad2Deg,desired*Mathf.Rad2Deg)*Mathf.Deg2Rad;
                return new Controls{throttle=d.Kph<112?1:0,steer=Mathf.Clamp(angle*2.7f,-1,1)};
            }
            if(phase==2)
            {
                if(phaseAge<.7f)return default;
                d.Reset(false);var car=d.Life.Actors[0];trafficStart=new Vector2(car.x,car.z);Next();
            }
            if(phase==3)
            {
                if(phaseAge>5)
                {
                    var car=d.Life.Actors[0];
                    End(d,finishTime>0 && peak>50 && hit && d.State==RunState.Roaming &&
                        Vector2.Distance(trafficStart,new Vector2(car.x,car.z))>1);
                    return default;
                }
                hit|=d.Impacts>0;
                if(phaseAge>3 && !File.Exists(Path.Combine(folder,"roam.png")) && Time.frameCount%30==0)
                    ScreenCapture.CaptureScreenshot(Path.Combine(folder,"roam.png"));
                return new Controls{throttle=1,steer=phaseAge>1.6f?.92f:0};
            }
            return default;
        }
        void Next(){phase++;phaseAge=0;}
        void End(DriveSession d,bool pass)
        {
            if(phase==4)return;phase=4;frames.Sort();
            float Percent(float q)=>frames.Count>0?frames[Mathf.Min(frames.Count-1,(int)(frames.Count*q))]:0;
            var text=$"result={pass}\nrenderer={SystemInfo.graphicsDeviceName} / {SystemInfo.graphicsDeviceType}\nresolution={Screen.width}x{Screen.height}\nframes={frames.Count}\np50_ms={Percent(.5f):F2}\np95_ms={Percent(.95f):F2}\nrace_seconds={finishTime:F2}\nplace={finishPlace}\npeak_kph={peak:F1}\nroam_curb_contact={hit}\ncitizens={d.Map.people.Length}\n";
            File.WriteAllText(Path.Combine(folder,"result.txt"),text);Debug.Log(text);Application.Quit(pass?0:3);
        }
    }
}
