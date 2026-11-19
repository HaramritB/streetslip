#import "Player.h"
#include <cmath>

static NSColor *paper(){return [NSColor colorWithCalibratedWhite:.98 alpha:1];}
static NSColor *muted(){return [NSColor colorWithCalibratedWhite:.90 alpha:.82];}
static NSColor *lime(){return [NSColor colorWithSRGBRed:.84 green:1 blue:.36 alpha:1];}
static NSColor *ink(){return [NSColor colorWithSRGBRed:.035 green:.05 blue:.075 alpha:.82];}
static void rect(CGFloat x,CGFloat y,CGFloat w,CGFloat h,NSColor *c){[c setFill];NSRectFill(NSMakeRect(x,y,w,h));}
static void label(NSString *s,CGFloat x,CGFloat y,CGFloat size,NSColor *c,BOOL bold=NO,BOOL mono=NO){
    NSFont *font=mono ? [NSFont monospacedDigitSystemFontOfSize:size weight:bold?NSFontWeightBold:NSFontWeightMedium] :
        [NSFont systemFontOfSize:size weight:bold?NSFontWeightBold:NSFontWeightMedium];
    [s drawAtPoint:NSMakePoint(x,y) withAttributes:@{NSFontAttributeName:font,NSForegroundColorAttributeName:c}];
}
static void line(CGPoint a,CGPoint b,double width,NSColor *c){
    NSBezierPath *p=[NSBezierPath bezierPath];[p moveToPoint:a];[p lineToPoint:b];p.lineWidth=width;[c setStroke];[p stroke];
}
@implementation DriveHUD
-(BOOL)isFlipped{return YES;}
-(BOOL)isOpaque{return NO;}
-(NSView*)hitTest:(NSPoint)p{return nil;}
-(void)drawRect:(NSRect)dirty {
    Frame f=self.frameData;
    CGFloat w=self.bounds.size.width,h=self.bounds.size.height;
    CGFloat scale=MAX(.7,MIN(w/1280.,h/720.));
    [NSGraphicsContext saveGraphicsState];NSAffineTransform *tx=[NSAffineTransform transform];[tx scaleBy:scale];[tx concat];w/=scale;h/=scale;
    CGFloat pad=30;
    rect(pad,pad,259,62,ink());rect(pad,pad,4,62,lime());
    label(@"STREETSLIP",pad+16,pad+6,23,paper(),YES);
    label(@"TIMES SQUARE   /   MANHATTAN",pad+17,pad+37,10,muted(),YES);
    if (f.state!=3) {
        CGFloat x=w-pad-207;
        rect(x,pad,207,72,ink());label(@"SEVENTH AVENUE RACE",x+12,pad+8,12,lime(),YES);
        NSString *name=f.state==2?@"FINISH":f.state==0?@"W 47 ST  →  W 42 ST":[NSString stringWithFormat:@"POS %d/4     ·     W %d ST",f.place,46-f.nextGate];
        label(name,x+12,pad+28,12,paper(),YES);
        label([NSString stringWithFormat:@"%06.2f s",f.time],x+12,pad+45,14,paper(),YES,YES);
    }
    // North-up local map. Road width and the location of every junction come from CSCL.
    CGFloat mx=pad,my=h-pad-119,mw=180,mh=119,zoom=.55;
    [NSGraphicsContext saveGraphicsState];
    NSBezierPath *clip=[NSBezierPath bezierPathWithRoundedRect:NSMakeRect(mx,my,mw,mh) xRadius:3 yRadius:3];[clip addClip];[ink() setFill];[clip fill];
    auto project=[&](double x,double z){return CGPointMake(mx+mw*.5+(x-f.x)*zoom,my+mh*.54+(z-f.z)*zoom);};
    for (NSDictionary *r in district[@"roads"]) {
        CGPoint a=project([r[@"ax"] doubleValue],[r[@"az"] doubleValue]),b=project([r[@"bx"] doubleValue],[r[@"bz"] doubleValue]);
        line(a,b,MAX(1.3,[r[@"width"] doubleValue]*zoom*.65),[NSColor colorWithCalibratedWhite:.59 alpha:.72]);
    }
    if(f.state<2){
        CGPoint g=project(f.gateX,f.gateZ);NSBezierPath *dot=[NSBezierPath bezierPathWithOvalInRect:NSMakeRect(g.x-4,g.y-4,8,8)];[lime() setFill];[dot fill];
    }
    CGPoint p=project(f.x,f.z);double a=f.heading;
    auto arrow=[&](double right,double forward){return CGPointMake(p.x+cos(a)*right+sin(a)*forward,p.y+sin(a)*right-cos(a)*forward);};
    NSBezierPath *pin=[NSBezierPath bezierPath];[pin moveToPoint:arrow(0,9)];[pin lineToPoint:arrow(6,-6)];[pin lineToPoint:arrow(0,-3)];[pin lineToPoint:arrow(-6,-6)];[pin closePath];[paper() setFill];[pin fill];
    label(@"N",mx+7,my+4,10,paper(),YES);
    [NSGraphicsContext restoreGraphicsState];
    CGFloat sx=w-pad-181,sy=h-pad-93;
    rect(sx,sy,181,93,ink());label([NSString stringWithFormat:@"%03d",(int)round(f.kph)],sx+10,sy,52,paper(),YES,YES);
    label(@"KM/H",sx+123,sy+12,12,muted(),YES);
    label(f.gear<0?@"R":[NSString stringWithFormat:@"G %d",f.gear],sx+123,sy+32,18,lime(),YES,YES);
    for(int i=0;i<18;i++)rect(sx+12+i*8.8,sy+76,6.8,4,i<f.rpm/7500*18?lime():[NSColor darkGrayColor]);
    if (f.state==0 || f.state==2) {
        CGFloat ww=f.state==2?334:318;CGFloat cx=(w-ww)/2;
        rect(cx,h-pad-44,ww,44,ink());
        if(f.state==2){
            label([NSString stringWithFormat:@"FINISH   %.2f s     BEST   %.2f s",f.time,f.best],cx+12,h-pad-39,15,lime(),YES,YES);
            label(@"R  RESTART       T  FREE ROAM",cx+12,h-pad-17,10,muted(),YES);
        } else {
            label(@"WASD / ARROWS   DRIVE       SPACE   HANDBRAKE",cx+11,h-pad-37,11,paper(),YES);
            label(@"R   RESET               T   FREE ROAM               ESC   QUIT",cx+11,h-pad-19,10,muted(),YES);
        }
    }
    [NSGraphicsContext restoreGraphicsState];
}
@end
