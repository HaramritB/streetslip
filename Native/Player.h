#import <Cocoa/Cocoa.h>
#import <SceneKit/SceneKit.h>
struct Frame {
    float x,z,heading,wheel,steer,lean,pitch,cameraX,cameraY,cameraZ,targetX,targetZ;
    float kph,rpm,time,best,gateX,gateZ;
    int gear,nextGate,state,impacts,place;
};
using UpdateGame = void (*)(double,int,float,float,float,Frame *);
extern SCNScene *world;
extern SCNNode *eye;
extern NSDictionary *district;
extern NSString *assetDir;
void poseWorld(const Frame &frame);
@interface DriveHUD : NSView
@property Frame frameData;
@end
