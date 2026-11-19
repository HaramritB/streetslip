#import "Player.h"
#import <AVFoundation/AVFoundation.h>
#import <GameController/GameController.h>
#import <QuartzCore/QuartzCore.h>
#include <atomic>
#include <cmath>
#include <vector>
#include <algorithm>

static std::atomic<float> motorRPM(950),motorGas(0);
static AVAudioEngine *engine;
static void engineSound(){
    engine=[AVAudioEngine new];AVAudioFormat *fmt=[[AVAudioFormat alloc] initStandardFormatWithSampleRate:44100 channels:1];
    __block double phase=0,filtered=950;
    AVAudioSourceNode *source=[[AVAudioSourceNode alloc] initWithFormat:fmt renderBlock:^OSStatus(BOOL *silent,const AudioTimeStamp *time,AVAudioFrameCount count,AudioBufferList *buffers){
        float rpm=motorRPM.load(),gain=.045f+.032f*motorGas.load();
        for(unsigned i=0;i<count;i++){
            filtered+=(rpm-filtered)*.0003;phase+=filtered/60.*3.*2.*M_PI/44100.;if(phase>2*M_PI)phase-=2*M_PI;
            float sample=gain*(sin(phase)+.3*sin(phase*2)+.13*sin(phase*3));
            for(unsigned b=0;b<buffers->mNumberBuffers;b++)((float*)buffers->mBuffers[b].mData)[i]=sample;
        }return noErr;
    }];
    [engine attachNode:source];[engine connect:source to:engine.mainMixerNode format:fmt];NSError *error=nil;
    if(![engine startAndReturnError:&error])NSLog(@"Audio output unavailable: %@",error.localizedDescription);
}
@interface StreetView : SCNView
@property NSMutableIndexSet *held;
@end
@implementation StreetView
-(BOOL)acceptsFirstResponder{return YES;}
-(void)keyDown:(NSEvent *)e {if(e.keyCode==53){[NSApp stop:nil];return;}[self.held addIndex:e.keyCode];}
-(void)keyUp:(NSEvent *)e {[self.held removeIndex:e.keyCode];}
@end
static int keys(NSIndexSet *s){
    auto key=[&](int a,int b){return [s containsIndex:a]||[s containsIndex:b];};
    return (key(13,126)?1:0)|(key(1,125)?2:0)|(key(0,123)?4:0)|(key(2,124)?8:0)|
        ([s containsIndex:49]?16:0)|([s containsIndex:15]?32:0)|([s containsIndex:17]?64:0);
}
static void event(NSWindow *window,int key,BOOL down){
    NSEvent *e=[NSEvent keyEventWithType:down?NSEventTypeKeyDown:NSEventTypeKeyUp location:NSZeroPoint modifierFlags:0 timestamp:CACurrentMediaTime() windowNumber:window.windowNumber context:nil characters:@"" charactersIgnoringModifiers:@"" isARepeat:NO keyCode:key];
    [window sendEvent:e];
}
static void screenshot(StreetView *view, DriveHUD *hud,NSString *path){
    NSImage *snap=view.snapshot;NSSize sz=view.bounds.size;
    NSBitmapImageRep *rep=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL pixelsWide:(NSInteger)sz.width pixelsHigh:(NSInteger)sz.height bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
    rep.size=sz;
    [NSGraphicsContext saveGraphicsState];NSGraphicsContext *ctx=[NSGraphicsContext graphicsContextWithBitmapImageRep:rep];NSGraphicsContext.currentContext=ctx;
    [snap drawInRect:NSMakeRect(0,0,sz.width,sz.height) fromRect:NSZeroRect operation:NSCompositingOperationCopy fraction:1];
    NSAffineTransform *flip=[NSAffineTransform transform];[flip translateXBy:0 yBy:sz.height];[flip scaleXBy:1 yBy:-1];[flip concat];NSGraphicsContext.currentContext=[NSGraphicsContext graphicsContextWithCGContext:ctx.CGContext flipped:YES];[hud drawRect:hud.bounds];
    [NSGraphicsContext restoreGraphicsState];
    [[rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:path atomically:YES];
}
extern "C" int ssRun(UpdateGame update,const char *capture,int fullHD){
    @autoreleasepool {
        NSString *path=[NSString stringWithUTF8String:capture];BOOL smoke=path.length>0;
        [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
        NSRect bounds=NSMakeRect(0,0,fullHD?1920:1280,fullHD?1080:720);
        NSWindow *window=[[NSWindow alloc] initWithContentRect:bounds styleMask:NSWindowStyleMaskTitled|NSWindowStyleMaskClosable|NSWindowStyleMaskResizable|NSWindowStyleMaskMiniaturizable backing:NSBackingStoreBuffered defer:NO];
        window.title=@"StreetSlip";window.releasedWhenClosed=NO;window.contentMinSize=NSMakeSize(720,405);
        StreetView *view=[[StreetView alloc] initWithFrame:bounds options:@{SCNViewOptionPreferredRenderingAPI:@(SCNRenderingAPIMetal)}];
        view.scene=world;view.pointOfView=eye;view.held=[NSMutableIndexSet indexSet];view.preferredFramesPerSecond=60;
        view.antialiasingMode=SCNAntialiasingModeMultisampling2X;view.rendersContinuously=YES;view.playing=YES;
        window.contentView=view;DriveHUD *hud=[[DriveHUD alloc] initWithFrame:bounds];hud.autoresizingMask=NSViewWidthSizable|NSViewHeightSizable;[view addSubview:hud];
        [window center];[window makeKeyAndOrderFront:nil];[window makeFirstResponder:view];[NSApp activateIgnoringOtherApps:YES];
        __block Frame f={};update(0,0,0,0,0,&f);poseWorld(f);hud.frameData=f;
        __block int stage=0,result=0,hitCount=0;
        __block double last=CACurrentMediaTime(),age=0;__block float peak=0,steerMax=0,brakedAt=0,startX=f.x,startZ=f.z;
        __block std::vector<double> periods;
        [NSNotificationCenter.defaultCenter addObserverForName:NSWindowWillCloseNotification object:window queue:nil usingBlock:^(NSNotification *n){[NSApp stop:nil];}];
        [NSNotificationCenter.defaultCenter addObserverForName:NSWindowDidResignKeyNotification object:window queue:nil usingBlock:^(NSNotification *n){[view.held removeAllIndexes];}];
        if(!smoke)engineSound();
        NSTimer *timer=[NSTimer timerWithTimeInterval:1./60 repeats:YES block:^(NSTimer *timer){
            double now=CACurrentMediaTime(),dt=now-last;last=now;age+=MIN(.2,dt);
            if(smoke){
                if(stage==0 && age>.8){screenshot(view,hud,[path stringByAppendingPathComponent:@"grid.png"]);event(window,13,YES);stage++;}
                if(stage==1 && age>3.1){screenshot(view,hud,[path stringByAppendingPathComponent:@"drive.png"]);event(window,2,YES);stage++;}
                if(stage==2 && age>4.5){event(window,2,NO);stage++;}
                if(stage==3 && age>5.8){event(window,13,NO);event(window,1,YES);brakedAt=f.kph;stage++;}
                if(stage==4 && age>6.8){event(window,1,NO);event(window,15,YES);stage++;}
                else if(stage==5){event(window,15,NO);stage++;}
                if(stage==6 && age>7.4){
                    bool reset=hypot(f.x-startX,f.z-startZ)<.1 && f.kph<.1;
                    std::sort(periods.begin(),periods.end());
                    double p50=periods.empty()?0:periods[periods.size()/2]*1000;
                    double p95=periods.empty()?0:periods[periods.size()*95/100]*1000;
                    printf("Metal %s | keyboard peak %.1f km/h | steer %.2f | impacts %d | brake applied at %.1f km/h | reset %s | view timer p50 %.1f ms p95 %.1f ms\n",view.device.name.UTF8String,peak,steerMax,hitCount,brakedAt,reset?"yes":"no",p50,p95);
                    result=(view.device && peak>25 && steerMax>.5 && hitCount>0 && reset)?0:3;
                    [timer invalidate];[NSApp stop:nil];return;
                }
            }
            int k=keys(view.held);GCExtendedGamepad *pad=smoke?nil:GCController.controllers.firstObject.extendedGamepad;
            if(pad.buttonA.pressed)k|=16;
            if(pad.buttonY.pressed)k|=32;
            if(pad.buttonX.pressed)k|=64;
            update(dt,k,pad.leftThumbstick.xAxis.value,pad.rightTrigger.value,pad.leftTrigger.value,&f);
            motorRPM.store(f.rpm);motorGas.store((k&1)?1:pad.rightTrigger.value);
            peak=MAX(peak,f.kph);steerMax=MAX(steerMax,fabs(f.steer));hitCount=MAX(hitCount,f.impacts);
            if(smoke && age>1.5 && stage<4 && dt<.2)periods.push_back(dt);
            [SCNTransaction begin];[SCNTransaction setAnimationDuration:0];poseWorld(f);[SCNTransaction commit];
            hud.frameData=f;[hud setNeedsDisplay:YES];
        }];
        [[NSRunLoop mainRunLoop] addTimer:timer forMode:NSRunLoopCommonModes];[NSApp run];[timer invalidate];[engine stop];return result;
    }
}
