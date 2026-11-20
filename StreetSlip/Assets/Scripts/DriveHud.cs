using UnityEngine;

namespace StreetSlip
{
    internal sealed class DriveHud
    {
        readonly DriveSession game;
        readonly Texture2D streets=Resources.Load<Texture2D>("Midtown/StreetMap");
        readonly GUIStyle label=new GUIStyle();
        readonly Font display=Resources.Load<Font>("Type/BarlowCondensed-BoldItalic");
        static readonly Color Lime=new Color(1,.78f,.20f);
        static readonly Color Panel=new Color(.035f,.05f,.075f,.86f);
        public DriveHud(DriveSession session){game=session;}
        static void Box(Rect r,Color color)
        {
            GUI.color=color;GUI.DrawTexture(r,Texture2D.whiteTexture);GUI.color=Color.white;
        }
        void Text(float x,float y,float size,string value,Color color)
        {
            label.font=size>=18?display:null;label.fontSize=(int)size;label.fontStyle=size>=18?FontStyle.Normal:FontStyle.Bold;label.normal.textColor=color;
            GUI.Label(new Rect(x,y,440,size*1.6f),value,label);
        }
        static void Line(Vector2 a,Vector2 b,float width,Color color)
        {
            var old=GUI.matrix;
            var turn=Quaternion.Euler(0,0,Mathf.Atan2(b.y-a.y,b.x-a.x)*Mathf.Rad2Deg);
            GUI.matrix=old*Matrix4x4.TRS(a,turn,Vector3.one);
            Box(new Rect(0,-width/2,Vector2.Distance(a,b),width),color);GUI.matrix=old;
        }
        static string TimeSpanClock(float time) => ((int)time/60).ToString("00")+":"+(time%60).ToString("00.00");
        public void Draw()
        {
            float scale=Mathf.Min(Screen.width/1280f,Screen.height/720f);
            Rect raceTab=new Rect(32,93,98,26),roamTab=new Rect(131,93,103,26);
            bool racing=game.State!=RunState.Roaming;
            if(Event.current.type==EventType.MouseDown && Event.current.button==0)
            {
                var mouse=Event.current.mousePosition/scale;
                if(raceTab.Contains(mouse) || roamTab.Contains(mouse)){
                    bool race=raceTab.Contains(mouse);
                    if(race!=racing)game.Reset(race);
                    Event.current.Use();
                }
                return;
            }
            if(Event.current.type!=EventType.Repaint)return;
            var old=GUI.matrix;
            GUI.matrix=Matrix4x4.Scale(new Vector3(scale,scale,1));float w=Screen.width/scale,h=Screen.height/scale;
            Box(new Rect(32,27,5,53),Lime);
            Box(new Rect(37,27,193,53),Panel);Text(48,31,10,"MANHATTAN   /   MIDTOWN",Lime);
            Text(47,40,31,"TIMES SQUARE",Color.white);
            Box(raceTab,Panel);Box(roamTab,Panel);
            Box(new Rect(racing?raceTab.x:roamTab.x,117,racing?raceTab.width:roamTab.width,2),Lime);
            Text(43,100,10,"STREET RACE",racing?Lime:Color.white);Text(146,100,10,"FREE ROAM",racing?Color.white:Lime);
            if(racing)
            {
                float x=w-233;Box(new Rect(x,28,201,73),Panel);Box(new Rect(x,28,201,2),Lime);
                Text(x+10,34,9,"POSITION",Lime);Text(x+10,43,38,game.Life.Place.ToString("00"),Color.white);
                Text(x+45,60,17,"/ 04",Color.white);Text(x+88,34,9,"SEVENTH AVENUE",Lime);
                Text(x+88,46,24,TimeSpanClock(game.Time),Color.white);
                string target=game.State==RunState.Finished?"FINISH":game.Map.gates[game.NextGate].name.ToUpperInvariant();
                Text(x+88,79,9,target,Color.white);
                for(int i=0;i<game.Map.gates.Length;i++)Box(new Rect(x+i*40.4f,102,38.5f,3),i<game.NextGate?Lime:Panel);
            }
            const float mw=180,mh=118;Rect map=new Rect(30,h-30-mh,mw,mh);
            const float zoom=.55f;
            float viewW=mw/zoom,viewH=mh/zoom;
            float minX=game.X-viewW*.5f,minZ=game.Z-viewH*.55f;
            GUI.color=new Color(.73f,.83f,.89f,.88f);GUI.DrawTextureWithTexCoords(map,streets,new Rect((minX+400)/800,1-(minZ+viewH+400)/800,viewW/800,viewH/800));GUI.color=Color.white;
            Vector2 Project(float x,float z)=>new Vector2(map.x+(x-minX)*zoom,map.y+(z-minZ)*zoom);
            if(game.NextGate<game.Map.gates.Length && game.State!=RunState.Roaming)
            {
                var gate=game.Map.gates[game.NextGate];var pin=Project(gate.x,gate.z);
                if(map.Contains(pin))Box(new Rect(pin.x-3,pin.y-3,6,6),Lime);
            }
            if(racing)for(int i=0;i<3;i++)
            {
                var rival=game.Life.Actors[i];var pt=Project(rival.x,rival.z);
                if(map.Contains(pt))Box(new Rect(pt.x-2,pt.y-2,4,4),new Color(1,.34f,.18f));
            }
            var mid=Project(game.X,game.Z);
            Vector2 dir=new Vector2(Mathf.Sin(game.Heading),-Mathf.Cos(game.Heading)),r=new Vector2(-dir.y,dir.x);
            Line(mid-dir*5-r*5,mid+dir*7,2.4f,Color.white);Line(mid+dir*7,mid-dir*5+r*5,2.4f,Color.white);
            Text(map.x+7,map.y+5,10,"N",Color.white);
            var hub=new Vector2(w-112,h-76);
            for(int i=0;i<37;i++)
            {
                float angle=(155+i*6)*Mathf.Deg2Rad;
                var unit=new Vector2(Mathf.Cos(angle),Mathf.Sin(angle));
                Color color=i<game.RPM/7500*37?(i>29?new Color(1,.28f,.16f):Lime):new Color(.33f,.38f,.44f,.85f);
                Line(hub+unit*(i%3==0?73:78),hub+unit*86,3.4f,color);
            }
            string speed=Mathf.RoundToInt(game.Kph).ToString("000");
            Text(hub.x-55,hub.y-51,67,speed,new Color(.045f,.055f,.07f));Text(hub.x-57,hub.y-54,67,speed,Color.white);
            Box(new Rect(hub.x-37,hub.y+24,36,23),Lime);Text(hub.x-28,hub.y+25,17,game.Gear<0?"R":"G"+game.Gear,Color.black);
            Text(hub.x+8,hub.y+28,11,"KM/H",Color.white);
            if(game.State==RunState.Ready || game.State==RunState.Finished)
            {
                float cx=w/2-178;Box(new Rect(cx,h-77,356,47),Panel);
                Text(cx+12,h-72,12,game.State==RunState.Finished?"FINISH   "+game.Time.ToString("F2")+" s      BEST   "+game.Best.ToString("F2")+" s":"WASD / ARROWS   DRIVE       SPACE   HANDBRAKE",Lime);
                Text(cx+12,h-51,11,"R   RESET             T   FREE ROAM             ESC   QUIT",Color.white);
            }
            GUI.matrix=old;
        }
    }
}
