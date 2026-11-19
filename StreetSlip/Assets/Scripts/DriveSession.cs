using System;
using System.Collections.Generic;

namespace StreetSlip
{
    [Serializable] public class Edge { public float ax, az, bx, bz; }
    [Serializable] public class Road : Edge { public float width; public string name; }
    [Serializable] public class Gate { public float x, z; public string name; }
    [Serializable] public class District
    {
        public float spawnX, spawnZ, spawnHeading;
        public Edge[] edges;
        public Road[] roads;
        public Edge[] solids;
        public PersonPath[] people;
        public ParkedCar[] parked;
        public Gate[] trafficLoop;
        public Gate[] gates;
    }

    public struct Controls
    {
        public float throttle, brake, steer;
        public bool handbrake;
    }

    public enum RunState { Ready, Timing, Finished, Roaming }

    public sealed class DriveSession
    {
        public const float Tick = 1f / 120;
        public readonly District Map;
        public readonly StreetLife Life;
        public float X, Z, Heading, VX, VZ, Speed, Steer, WheelAngle, Lean, Pitch;
        public float CameraX, CameraY, CameraZ, TargetX, TargetZ;
        public float Time, Best;
        public int NextGate, Impacts;
        public RunState State;
        public float Kph => (float)Math.Sqrt(VX * VX + VZ * VZ) * 3.6f;
        public int Gear => Speed < -.4f ? -1 : Math.Min(6, 1 + (int)(Math.Abs(Speed) / 11));
        public float RPM => 950 + Math.Min(5900, (Math.Abs(Speed) % 11) * 462 + Math.Abs(Speed) * 24);

        readonly Dictionary<(int,int), List<Edge>> cells = new Dictionary<(int,int), List<Edge>>();
        double debt;
        float yawVelocity, impactDelay;

        public DriveSession(District map)
        {
            Map = map;
            foreach (var collection in new[]{map.edges,map.solids})
            foreach (var edge in collection)
            {
                for (int x = Cell(Math.Min(edge.ax, edge.bx)-3); x <= Cell(Math.Max(edge.ax, edge.bx)+3); x++)
                for (int z = Cell(Math.Min(edge.az, edge.bz)-3); z <= Cell(Math.Max(edge.az, edge.bz)+3); z++)
                {
                    if (!cells.TryGetValue((x,z), out var list)) cells[(x,z)] = list = new List<Edge>();
                    list.Add(edge);
                }
            }
            Life=new StreetLife(this);Reset(true);
        }

        internal DriveSession(DriveSession owner){Map=owner.Map;cells=owner.cells;Reset(false);}

        static int Cell(float x) => (int)Math.Floor(x / 24);
        static float Clamp(float v, float lo, float hi) => Math.Min(Math.Max(v,lo),hi);
        static float Approach(float current, float target, float rate, float dt)
            => current + (target-current)*(1-(float)Math.Exp(-rate*dt));

        public void Reset(bool sprint)
        {
            X=Map.spawnX; Z=Map.spawnZ; Heading=Map.spawnHeading;
            VX=VZ=Speed=Steer=WheelAngle=Lean=Pitch=Time=yawVelocity=impactDelay=0;
            debt=0; NextGate=Impacts=0; State=sprint ? RunState.Ready : RunState.Roaming;
            Camera(1);Life?.Reset(sprint);
        }

        public void Advance(double elapsed, Controls input)
        {
            debt += Math.Min(Math.Max(elapsed,0),.2);
            while (debt + 1e-10 >= Tick)
            {
                Step(input);
                debt -= Tick;
            }
        }

        internal void Step(Controls c)
        {
            float dt=Tick, sx=(float)Math.Sin(Heading), cz=(float)Math.Cos(Heading);
            float forward=VX*sx-VZ*cz, lateral=VX*cz+VZ*sx;
            float throttle=Clamp(c.throttle,0,1), brake=Clamp(c.brake,0,1);
            float power=throttle*(forward<-.45f ? 14 : 7.8f/(1+Math.Abs(forward)*.017f));
            float braking=brake*(forward>.5f ? 15.5f : 3.2f);
            float drag=.00094f*forward*Math.Abs(forward)+.014f*forward;
            float next=Clamp(forward+(power-braking-drag)*dt,-8,68);
            float rolling=(c.handbrake ? 4.1f : .33f)*dt;
            next=(float)Math.Sign(next)*Math.Max(0,Math.Abs(next)-rolling);
            Steer=Approach(Steer,Clamp(c.steer,-1,1),6.5f,dt);
            float angle=Steer*.52f/(1+Math.Abs(next)*.034f);
            float yaw=Clamp(next*(float)Math.Tan(angle)/2.67f,-1.45f,1.45f);
            yawVelocity=Approach(yawVelocity,yaw*(c.handbrake ? 1.22f : 1),5.4f,dt);
            Heading+=yawVelocity*dt;
            float newSin=(float)Math.Sin(Heading), newCos=(float)Math.Cos(Heading);
            // Rotate the velocity gradually into line with the chassis as the tires grip.
            lateral=Approach(lateral-next*yawVelocity*dt,0,c.handbrake ? 2.1f : 9.3f,dt);
            VX=next*newSin+lateral*newCos; VZ=-next*newCos+lateral*newSin;
            X+=VX*dt; Z+=VZ*dt;
            impactDelay=Math.Max(0,impactDelay-dt);
            ResolveBody(newSin,newCos);
            Speed=VX*newSin-VZ*newCos;
            WheelAngle=(WheelAngle+Speed*dt/.345f)%6.2831853f;
            Lean=Approach(Lean,Clamp(-yawVelocity*Speed*.005f,-.085f,.085f),7,dt);
            Pitch=Approach(Pitch,Clamp((next-forward)*.0025f/dt,-.055f,.035f),5,dt);
            if (State==RunState.Ready && throttle>.05f) State=RunState.Timing;
            if (State==RunState.Timing)
            {
                Time+=dt;
                var g=Map.gates[NextGate];
                if ((g.x-X)*(g.x-X)+(g.z-Z)*(g.z-Z)<64)
                {
                    NextGate++;
                    if (NextGate==Map.gates.Length)
                    {
                        State=RunState.Finished;
                        if (Best<=0 || Time<Best) Best=Time;
                    }
                }
            }
            Life?.Tick();
            if(Life!=null)Camera(1-(float)Math.Exp(-6.4f*dt));
        }

        internal void ConstrainToStreet()
        {
            float s=(float)Math.Sin(Heading),c=(float)Math.Cos(Heading);
            ResolveBody(s,c);Speed=VX*s-VZ*c;
        }
        void ResolveBody(float sx,float cz)
        {
            // Two overlapping end caps and a centre disc approximate the 1M's footprint.
            for (int pass=0;pass<2;pass++)
            for (int end=-1;end<=1;end++)
            {
                float offset=end*1.23f, px=X+sx*offset, pz=Z-cz*offset;
                if (!cells.TryGetValue((Cell(px),Cell(pz)),out var candidates)) continue;
                foreach (var edge in candidates)
                {
                    Nearest(edge,px,pz,out float qx,out float qz);
                    float dx=px-qx,dz=pz-qz,d2=dx*dx+dz*dz;
                    const float radius=.91f;
                    if (d2>=radius*radius || d2<1e-12f) continue;
                    float d=(float)Math.Sqrt(d2),nx=dx/d,nz=dz/d;
                    X+=nx*(radius-d); Z+=nz*(radius-d);
                    px=X+sx*offset;pz=Z-cz*offset;
                    float vn=VX*nx+VZ*nz;
                    if (vn>=0) continue;
                    VX-=1.09f*vn*nx; VZ-=1.09f*vn*nz;
                    if (vn < -1 && impactDelay<=0)
                    {
                        Impacts++; impactDelay=.23f;
                        yawVelocity*=.45f; VX*=.87f; VZ*=.87f;
                    }
                }
            }
        }

        public static void Nearest(Edge e,float x,float z,out float qx,out float qz)
        {
            float dx=e.bx-e.ax,dz=e.bz-e.az;
            float t=Clamp(((x-e.ax)*dx+(z-e.az)*dz)/Math.Max(1e-9f,dx*dx+dz*dz),0,1);
            qx=e.ax+dx*t; qz=e.az+dz*t;
        }

        void Camera(float blend)
        {
            float s=(float)Math.Sin(Heading),c=(float)Math.Cos(Heading);
            float distance=5.4f+Math.Min(.75f,Math.Abs(Speed)*.019f);
            CameraX+=(X-s*distance+VX*.12f-CameraX)*blend; CameraZ+=(Z+c*distance+VZ*.12f-CameraZ)*blend;
            CameraY=1.94f+Math.Min(.35f,Math.Abs(Speed)*.010f);
            TargetX=X+s*4.8f; TargetZ=Z-c*4.8f;
        }
    }
}
