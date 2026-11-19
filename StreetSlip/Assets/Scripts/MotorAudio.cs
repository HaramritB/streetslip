using System;
using UnityEngine;

namespace StreetSlip
{
    [RequireComponent(typeof(AudioSource))]
    public sealed class MotorAudio : MonoBehaviour
    {
        DriveSession drive;
        volatile float target=950;
        int sampleRate;
        double phase, rpm=950;
        AudioClip carrier;
        public void Follow(DriveSession session)
        {
            drive=session;sampleRate=AudioSettings.outputSampleRate;
            var source=GetComponent<AudioSource>();
            carrier=AudioClip.Create("Inline-six engine",256,1,sampleRate,false);
            source.clip=carrier;source.loop=true;source.Play();
        }
        void Update(){if(drive!=null)target=drive.RPM;}
        void OnAudioFilterRead(float[] data,int channels)
        {
            if(sampleRate<=0)return;
            for(int i=0;i<data.Length;i+=channels)
            {
                rpm+=(target-rpm)*.0003;
                phase=(phase+rpm/60*3*Math.PI*2/sampleRate)%(Math.PI*2);
                float v=(float)((Math.Sin(phase)+.3*Math.Sin(phase*2)+.13*Math.Sin(phase*3))*.055);
                for(int c=0;c<channels;c++)data[i+c]=v;
            }
        }
        void OnDestroy(){if(carrier)Destroy(carrier);}
    }
}
