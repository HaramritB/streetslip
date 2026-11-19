using System;
using System.IO;
using System.Text;

namespace StreetSlip
{
    [Serializable] public class Surface
    {
        public string name, color, texture, emissionMap, roughnessMap;
        public float metal, rough, glow, alpha=1;
        public bool cutout;
    }
    [Serializable] public class Palette { public Surface[] materials; }
    [Serializable] public class Wheel { public string name; public float x,y,z; }
    [Serializable] public class WheelSet { public Wheel[] wheels; }

    public static class MeshContent
    {
        // The eight little-endian floats per vertex are XYZ, unit normal and UV.
        public static void Read(Stream source, Action<string,string,float[],int[]> batch)
        {
            using (var input = new BinaryReader(source,Encoding.UTF8,true))
            {
                if (input.ReadUInt32()!=0x314d5353) throw new InvalidDataException("Expected SSM1 geometry");
                int groups=input.ReadInt32();
                for (int i=0;i<groups;i++)
                {
                    string group=Label(input), material=Label(input);
                    int count=input.ReadInt32(), indices=input.ReadInt32();
                    var vertices=new float[checked(count*8)];
                    var triangles=new int[indices];
                    Buffer.BlockCopy(Exact(input,checked(count*32)),0,vertices,0,count*32);
                    Buffer.BlockCopy(Exact(input,checked(indices*4)),0,triangles,0,indices*4);
                    batch(group,material,vertices,triangles);
                }
                if (source.Position!=source.Length) throw new InvalidDataException("Trailing geometry data");
            }
        }
        static byte[] Exact(BinaryReader r,int size)
        {
            var data=r.ReadBytes(size);
            if (data.Length!=size) throw new EndOfStreamException();
            return data;
        }
        static string Label(BinaryReader r) => Encoding.UTF8.GetString(Exact(r,r.ReadUInt16()));
    }
}
