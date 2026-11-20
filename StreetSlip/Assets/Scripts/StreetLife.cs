using System;
using System.Collections.Generic;

namespace StreetSlip
{
    [Serializable] public class PersonPath : Edge { public int model,activity; public float phase,speed,heading,scale; }
    [Serializable] public class ParkedCar { public float x,z,heading; public int paint; }
    public struct ActorPose
    {
        public float x,z,heading,scale;
        public int type,model,pose,active;
    }

    public sealed class StreetLife
    {
        readonly DriveSession player;
        readonly District map;
        readonly DriveSession[] drivers = new DriveSession[6];
        readonly int[] waypoint=new int[6];
        readonly Dictionary<(int,int),List<int>> peopleByCell=new Dictionary<(int,int),List<int>>();
        readonly float[] progress;
        readonly float[] gait;
        readonly bool[] walkingBack;
        readonly float[] finish=new float[3];
        readonly int cars,peopleStart;
        float clock;
        int ticks;
        public int CarContacts,PersonContacts;
        public int Place { get; private set; }=1;
        public readonly ActorPose[] Actors;
        public int DriversActive => player.State==RunState.Roaming ? 6 : 3;

        internal StreetLife(DriveSession owner)
        {
            player=owner;map=owner.Map;
            for(int i=0;i<map.people.Length;i++){
                var p=map.people[i];
                for(int x=Cell(Math.Min(p.ax,p.bx)-10);x<=Cell(Math.Max(p.ax,p.bx)+10);x++)
                for(int z=Cell(Math.Min(p.az,p.bz)-10);z<=Cell(Math.Max(p.az,p.bz)+10);z++){
                    if(!peopleByCell.TryGetValue((x,z),out var occupants))peopleByCell[(x,z)]=occupants=new List<int>();
                    occupants.Add(i);
                }
            }
            for(int i=0;i<drivers.Length;i++)drivers[i]=new DriveSession(owner);
            cars=drivers.Length;peopleStart=cars+map.parked.Length;
            Actors=new ActorPose[peopleStart+map.people.Length];
            progress=new float[map.people.Length];gait=new float[progress.Length];walkingBack=new bool[progress.Length];
        }
        static int Cell(float position)=>(int)Math.Floor(position/16);
        internal void Reset(bool racing)
        {
            clock=0;ticks=0;CarContacts=PersonContacts=0;Place=1;Array.Clear(finish,0,finish.Length);
            float s=(float)Math.Sin(player.Heading),c=(float)Math.Cos(player.Heading);
            for(int i=0;i<cars;i++)
            {
                var car=drivers[i];car.Reset(false);
                if(racing && i<3)
                {
                    float side=new[]{-4.2f,.1f,-3.0f}[i],forward=new[]{4.6f,10.5f,-13.0f}[i];
                    car.X=map.spawnX+c*side+s*forward;car.Z=map.spawnZ+s*side-c*forward;car.Heading=player.Heading;
                    waypoint[i]=0;
                }
                else
                {
                    int segment=i*map.trafficLoop.Length/cars;
                    var a=map.trafficLoop[segment];var b=map.trafficLoop[(segment+1)%map.trafficLoop.Length];
                    car.X=a.x+(b.x-a.x)*.4f;car.Z=a.z+(b.z-a.z)*.4f;
                    car.Heading=(float)Math.Atan2(b.x-a.x,a.z-b.z);waypoint[i]=(segment+1)%map.trafficLoop.Length;
                }
                Actors[i]=CarPose(car.X,car.Z,car.Heading,i%6,racing && i>=3?0:1);
            }
            for(int i=0;i<map.parked.Length;i++)
            {
                var p=map.parked[i];Actors[cars+i]=CarPose(p.x,p.z,p.heading,p.paint,1);
            }
            for(int i=0;i<map.people.Length;i++)
            {
                progress[i]=map.people[i].phase;gait[i]=progress[i];walkingBack[i]=i%2==1;
                PositionPerson(i);
            }
        }
        static ActorPose CarPose(float x,float z,float h,int paint,int active)
            =>new ActorPose{x=x,z=z,heading=h,scale=1,type=1,model=paint,active=active};

        void PositionPerson(int i)
        {
            var p=map.people[i];float t=progress[i],dx=p.bx-p.ax,dz=p.bz-p.az;
            float angle=p.speed==0?p.heading:(float)Math.Atan2(dx,-dz)+(walkingBack[i]?(float)Math.PI:0);
            int pose=p.speed==0?0:1+(int)(gait[i]*8)%8;
            if(p.activity!=0)
            {
                float turn=(ticks*DriveSession.Tick+p.phase*8f+(p.activity==2?4f:0f))%8f;
                pose=turn<4 ? 9+(int)(turn*1.25f) : 14+(int)(turn-4);
            }
            Actors[peopleStart+i]=new ActorPose{x=p.ax+dx*t,z=p.az+dz*t,heading=angle,scale=p.scale,type=2,model=p.model,
                pose=pose,active=1};
        }
        internal void Tick()
        {
            if(player.State!=RunState.Ready)clock+=DriveSession.Tick;
            bool race=player.State!=RunState.Roaming;
            for(int i=0;i<DriversActive;i++)
            {
                var d=drivers[i];
                if(race && (player.State==RunState.Ready || finish[i]>0))
                    d.Step(new Controls{handbrake=true,brake=d.Speed>.8f?1:0});
                else
                    DriveAI(i,d,race);
            }
            if(++ticks%4==0) MovePedestrians();
            for(int i=-1;i<DriversActive;i++)
            {
                var d=i<0?player:drivers[i];
                for(int j=i+1;j<DriversActive;j++)ContactCars(d,drivers[j],drivers[j].X,drivers[j].Z,drivers[j].Heading);
                for(int j=0;j<map.parked.Length;j++)
                {
                    var p=map.parked[j];ContactCars(d,null,p.x,p.z,p.heading);
                }
                if(peopleByCell.TryGetValue((Cell(d.X),Cell(d.Z)),out var nearby))
                foreach(int j in nearby)
                {
                    var p=Actors[peopleStart+j];
                    if(Math.Abs(d.X-p.x)>3 || Math.Abs(d.Z-p.z)>3)continue;
                    if(ContactPoint(d,p.x,p.z,.31f*p.scale))PersonContacts++;
                }
                d.ConstrainToStreet();
                if(i>=0)Actors[i]=CarPose(d.X,d.Z,d.Heading,i%6,1);
            }
            if(race)Place=RacePosition();
        }

        void DriveAI(int i,DriveSession d,bool race)
        {
            var route=race?map.gates:map.trafficLoop;var g=route[waypoint[i]];
            float dx=g.x-d.X,dz=g.z-d.Z;
            float heading=(float)Math.Atan2(dx,-dz);
            if(race)
            {
                float side=(i-1)*2.6f;
                heading=(float)Math.Atan2(dx+Math.Cos(map.spawnHeading)*side,-dz-Math.Sin(map.spawnHeading)*side);
            }
            float error=(float)Math.Atan2(Math.Sin(heading-d.Heading),Math.Cos(heading-d.Heading));
            float target=(race?85+i*9:27+i*1.1f)/(1+Math.Abs(error)*(race?.9f:1.5f));
            // Traffic slows for the vehicle in its lane and for occupied crossings.
            if(!race)
            {
                float sx=(float)Math.Sin(d.Heading),cz=(float)Math.Cos(d.Heading);
                bool Ahead(float x,float z,float distance,float width)
                {
                    float lx=x-d.X,lz=z-d.Z,front=lx*sx-lz*cz;
                    return front>0 && front<distance && Math.Abs(lx*cz+lz*sx)<width;
                }
                if(Ahead(player.X,player.Z,7.5f,1.35f))target=0;
                for(int j=0;j<cars;j++)if(j!=i && Ahead(drivers[j].X,drivers[j].Z,7.5f,1.35f))target=0;
                if(peopleByCell.TryGetValue((Cell(d.X),Cell(d.Z)),out var nearby))
                    foreach(int j in nearby){var p=Actors[peopleStart+j];if(Ahead(p.x,p.z,9,1.8f)){target=0;break;}}
            }
            if(target==0 && d.Kph<2.3f)d.VX=d.VZ=0;
            d.Step(new Controls{throttle=d.Kph<target?1:0,brake=d.Kph>target+2 && d.Speed>.4f?.7f:0,
                steer=Math.Max(-1,Math.Min(1,error*2.35f))});
            if(dx*dx+dz*dz<(race?59:30))
            {
                waypoint[i]++;
                if(waypoint[i]==route.Length){if(race)finish[i]=clock;waypoint[i]=0;}
            }
        }
        int RacePosition()
        {
            int ahead=0;
            if(player.State==RunState.Finished)
            {
                foreach(float time in finish)if(time>0 && time<player.Time)ahead++;
                return 1+ahead;
            }
            for(int i=0;i<3;i++)
            {
                if(finish[i]>0 || waypoint[i]>player.NextGate){ahead++;continue;}
                if(waypoint[i]!=player.NextGate || player.NextGate>=map.gates.Length)continue;
                var g=map.gates[player.NextGate];var d=drivers[i];
                if(DistanceSq(d.X,d.Z,g.x,g.z)<DistanceSq(player.X,player.Z,g.x,g.z))ahead++;
            }
            return 1+ahead;
        }
        static float DistanceSq(float x,float z,float a,float b)=>(x-a)*(x-a)+(z-b)*(z-b);
        void MovePedestrians()
        {
            float dt=DriveSession.Tick*4;
            for(int i=0;i<progress.Length;i++)
            {
                var p=map.people[i];if(p.speed<=0){if(p.activity!=0)PositionPerson(i);continue;}
                float length=(float)Math.Sqrt(DistanceSq(p.ax,p.az,p.bx,p.bz));
                float next=progress[i]+(walkingBack[i]?-1:1)*dt*p.speed/Math.Max(.01f,length);
                if(next>=1 || next<=0){walkingBack[i]=!walkingBack[i];next=Math.Max(0,Math.Min(1,next));}
                float x=p.ax+(p.bx-p.ax)*next,z=p.az+(p.bz-p.az)*next;
                var current=Actors[peopleStart+i];
                bool stepBack=false;
                bool ClosingOnCar(DriveSession car)
                {
                    float distance=FootprintDistance(car,x,z);
                    float clearance=Math.Abs(car.Speed)>1 ? 1.7f : .93f+.31f*p.scale;
                    if(distance>=clearance || distance>=FootprintDistance(car,current.x,current.z))return false;
                    if(Math.Abs(car.Speed)<.5f)stepBack=true;
                    return true;
                }
                bool occupied=ClosingOnCar(player);
                for(int j=0;j<DriversActive && !occupied;j++)occupied=ClosingOnCar(drivers[j]);
                if(!occupied){progress[i]=next;gait[i]=(gait[i]+dt*p.speed/.98f)%1;PositionPerson(i);}
                else if(stepBack){walkingBack[i]=!walkingBack[i];PositionPerson(i);}
            }
        }
        static float FootprintDistance(DriveSession d,float x,float z)
        {
            float dx=x-d.X,dz=z-d.Z;
            if(Math.Abs(dx)>4 || Math.Abs(dz)>4)return 99;
            float s=(float)Math.Sin(d.Heading),c=(float)Math.Cos(d.Heading);
            float t=Math.Min(1.23f,Math.Max(-1.23f,dx*s-dz*c));
            return (float)Math.Sqrt(DistanceSq(x,z,d.X+t*s,d.Z-t*c));
        }
        static bool ContactPoint(DriveSession d,float px,float pz,float radius)
        {
            float s=(float)Math.Sin(d.Heading),c=(float)Math.Cos(d.Heading);
            float t=Math.Min(1.23f,Math.Max(-1.23f,(px-d.X)*s-(pz-d.Z)*c));
            float dx=d.X+t*s-px,dz=d.Z-t*c-pz;
            float length=(float)Math.Sqrt(dx*dx+dz*dz),gap=.91f+radius-length;
            if(gap<=0)return false;
            float nx=length>.001f?dx/length:c,nz=length>.001f?dz/length:s;
            d.X+=nx*gap;d.Z+=nz*gap;
            float v=d.VX*nx+d.VZ*nz;
            if(v<0){d.VX-=v*nx;d.VZ-=v*nz;}
            return true;
        }
        void ContactCars(DriveSession a,DriveSession b,float bx,float bz,float heading)
        {
            if(Math.Abs(a.X-bx)>4.5f || Math.Abs(a.Z-bz)>4.5f)return;
            float dx=(float)Math.Sin(heading)*1.23f,dz=-(float)Math.Cos(heading)*1.23f;
            for(int site=-1;site<=1;site++)
            {
                float oldX=a.X,oldZ=a.Z,vx=a.VX,vz=a.VZ;
                if(!ContactPoint(a,bx+dx*site,bz+dz*site,.91f))continue;
                CarContacts++;
                if(b==null)continue;
                float px=(a.X-oldX)*.5f,pz=(a.Z-oldZ)*.5f;
                a.X-=px;a.Z-=pz;b.X-=px;b.Z-=pz;
                float n=(float)Math.Sqrt(px*px+pz*pz);
                if(n<1e-6f)continue;
                float nx=px/n,nz=pz/n,rel=(vx-b.VX)*nx+(vz-b.VZ)*nz;
                a.VX=vx;a.VZ=vz;
                if(rel<0){float impulse=-rel*.54f;a.VX+=nx*impulse;a.VZ+=nz*impulse;b.VX-=nx*impulse;b.VZ-=nz*impulse;}
            }
        }
    }
}
