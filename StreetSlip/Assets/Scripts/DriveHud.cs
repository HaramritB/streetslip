using UnityEngine;

namespace StreetSlip
{
    internal sealed class DriveHud
    {
        readonly DriveSession game;
        readonly Texture2D streets=Resources.Load<Texture2D>("Midtown/StreetMap");
        readonly GUIStyle label=new GUIStyle();
        static readonly Color Lime=new Color(.84f,1,.36f);
        static readonly Color Panel=new Color(.035f,.05f,.075f,.86f);
        public DriveHud(DriveSession session){game=session;}
        static void Box(Rect r,Color color)
        {
            GUI.color=color;GUI.DrawTexture(r,Texture2D.whiteTexture);GUI.color=Color.white;
        }
        void Text(float x,float y,float size,string value,Color color)
        {
            label.fontSize=(int)size;label.fontStyle=FontStyle.Bold;label.normal.textColor=color;
            GUI.Label(new Rect(x,y,440,size*1.6f),value,label);
        }
        static void Line(Vector2 a,Vector2 b,float width,Color color)
        {
            var old=GUI.matrix;
            GUIUtility.RotateAroundPivot(Mathf.Atan2(b.y-a.y,b.x-a.x)*Mathf.Rad2Deg,a);
            Box(new Rect(a.x,a.y-width/2,Vector2.Distance(a,b),width),color);GUI.matrix=old;
        }
        public void Draw()
        {
            float scale=Mathf.Min(Screen.width/1280f,Screen.height/720f);
            Rect raceTab=new Rect(30,98,92,28),roamTab=new Rect(124,98,112,28);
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
            Box(new Rect(30,30,260,64),Panel);Box(new Rect(30,30,4,64),Lime);
            Text(46,35,24,"STREETSLIP",Color.white);Text(47,69,10,"TIMES SQUARE    /    MANHATTAN",Color.white);
            Box(raceTab,racing?Lime:Panel);Box(roamTab,racing?Panel:Lime);
            Text(43,104,11,"STREET RACE",racing?Color.black:Color.white);
            Text(139,104,11,"FREE ROAM",racing?Color.white:Color.black);
            if(game.State!=RunState.Roaming)
            {
                float x=w-245;Box(new Rect(x,30,215,75),Panel);Text(x+13,38,12,"SEVENTH AVENUE RACE",Lime);
                string target=game.State==RunState.Finished?"FINISH":game.Map.gates[game.NextGate].name.ToUpperInvariant();
                Text(x+13,58,12,"POS  "+game.Life.Place+" / 4     "+target,Color.white);Text(x+13,76,15,game.Time.ToString("00.00")+" s",Color.white);
            }
            const float mw=180,mh=118;Rect map=new Rect(30,h-30-mh,mw,mh);
            const float zoom=.55f;
            float viewW=mw/zoom,viewH=mh/zoom;
            float minX=game.X-viewW*.5f,minZ=game.Z-viewH*.55f;
            GUI.DrawTextureWithTexCoords(map,streets,new Rect((minX+400)/800,1-(minZ+viewH+400)/800,viewW/800,viewH/800));
            Vector2 Project(float x,float z)=>new Vector2(map.x+(x-minX)*zoom,map.y+(z-minZ)*zoom);
            if(game.NextGate<game.Map.gates.Length && game.State!=RunState.Roaming)
            {
                var gate=game.Map.gates[game.NextGate];var pin=Project(gate.x,gate.z);
                if(map.Contains(pin))Box(new Rect(pin.x-3,pin.y-3,6,6),Lime);
            }
            var mid=Project(game.X,game.Z);
            Vector2 dir=new Vector2(Mathf.Sin(game.Heading),-Mathf.Cos(game.Heading)),r=new Vector2(-dir.y,dir.x);
            Line(mid-dir*5-r*5,mid+dir*7,2.4f,Color.white);Line(mid+dir*7,mid-dir*5+r*5,2.4f,Color.white);
            Text(map.x+7,map.y+5,10,"N",Color.white);
            float sx=w-211,sy=h-124;Box(new Rect(sx,sy,181,94),Panel);
            Text(sx+10,sy+1,50,Mathf.RoundToInt(game.Kph).ToString("D3"),Color.white);
            Text(sx+118,sy+17,12,"KM/H",Color.white);Text(sx+118,sy+37,18,game.Gear<0?"R":"G "+game.Gear,Lime);
            for(int i=0;i<18;i++)Box(new Rect(sx+12+i*8.8f,sy+76,6.8f,4),i<game.RPM/7500*18?Lime:Color.gray);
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
