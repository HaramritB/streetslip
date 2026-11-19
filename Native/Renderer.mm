#import "Player.h"
#import <simd/simd.h>
#include <cmath>
#include <vector>

SCNScene *world;
SCNNode *eye;
NSDictionary *district;
NSString *assetDir;
static SCNNode *car,*shell;
static NSMutableDictionary<NSString*,SCNNode*> *templates;
static NSMutableArray *residents;
static std::vector<int> visualState;
static NSMutableDictionary<NSString*,SCNNode*> *groups,*wheels;
static NSMutableDictionary<NSString*,SCNMaterial*> *materials;

static NSDictionary *jsonFile(NSString *name) {
    NSData *data=[NSData dataWithContentsOfFile:[assetDir stringByAppendingPathComponent:name]];
    return [NSJSONSerialization JSONObjectWithData:data options:0 error:nil];
}
static NSColor *rgb(NSString *hex) {
    unsigned n=0; [[NSScanner scannerWithString:hex] scanHexInt:&n];
    return [NSColor colorWithSRGBRed:((n>>16)&255)/255. green:((n>>8)&255)/255. blue:(n&255)/255. alpha:1];
}
static NSImage *texture(NSString *name) {
    return [[NSImage alloc] initWithContentsOfFile:[assetDir stringByAppendingPathComponent:name]];
}
static SCNNode *child(SCNNode *parent,NSString *name) {
    SCNNode *node=[SCNNode node];node.name=name;[parent addChildNode:node];return node;
}
static SCNNode *light(NSString *type,NSColor *color,CGFloat lux,SCNNode *parent) {
    SCNNode *node=child(parent,@"Light");node.light=[SCNLight light];node.light.type=type;
    node.light.color=color;node.light.intensity=lux;return node;
}
extern "C" void ssSetup(const char *path) {
    [NSApplication sharedApplication];
    assetDir=[NSString stringWithUTF8String:path];district=jsonFile(@"District.json");
    world=[SCNScene scene];world.background.contents=rgb(@"394765");
    world.fogColor=rgb(@"465069");world.fogStartDistance=90;world.fogEndDistance=410;world.fogDensityExponent=1.3;
    world.lightingEnvironment.contents=[NSURL fileURLWithPath:[assetDir stringByAppendingPathComponent:@"NightLight.hdr"]];
    world.lightingEnvironment.intensity=1.05;
    templates=[NSMutableDictionary dictionary];residents=[NSMutableArray array];
    materials=[NSMutableDictionary dictionary];groups=[NSMutableDictionary dictionary];wheels=[NSMutableDictionary dictionary];
    for (NSDictionary *s in jsonFile(@"Materials.json")[@"materials"]) {
        SCNMaterial *m=[SCNMaterial material];m.name=s[@"name"];m.lightingModelName=SCNLightingModelPhysicallyBased;
        NSColor *base=rgb(s[@"color"]);m.diffuse.contents=base;
        NSString *tex=s[@"texture"],*em=s[@"emissionMap"];
        if (tex.length) {m.diffuse.contents=texture(tex);m.multiply.contents=base;}
        m.metalness.contents=s[@"metal"];m.roughness.contents=s[@"rough"];
        if ([s[@"roughnessMap"] length]) {m.roughness.contents=texture(s[@"roughnessMap"]);m.roughness.intensity=.6;}
        if ([s[@"glow"] floatValue]>0) {m.emission.contents=em.length ? (id)texture(em) : base;m.emission.intensity=[s[@"glow"] floatValue];}
        for (SCNMaterialProperty *prop in @[m.diffuse,m.emission,m.roughness]) {
            prop.contentsTransform=SCNMatrix4MakeScale(1,-1,1);
            prop.wrapS=SCNWrapModeRepeat;prop.wrapT=SCNWrapModeRepeat;
            prop.mipFilter=SCNFilterModeLinear;prop.maxAnisotropy=8;
        }
        m.transparency=[s[@"alpha"] floatValue];
        if ([s[@"cutout"] boolValue]) {
            m.doubleSided=YES;
            m.shaderModifiers=@{SCNShaderModifierEntryPointFragment:@"#pragma body\nif (_output.color.a < 0.43) discard_fragment();"};
        }
        if ([m.name isEqualToString:@"Paint"]) {m.clearCoat.contents=@1;m.clearCoatRoughness.contents=@.15;}
        if ([m.name isEqualToString:@"StreetSign"] || [m.name isEqualToString:@"Signal"] || [m.name isEqualToString:@"Closure"])m.doubleSided=YES;
        materials[m.name]=m;
    }
    // SCNFloor supplies a low-resolution planar reflection for the wet pavement.
    SCNFloor *floor=[SCNFloor floor];floor.firstMaterial=[materials[@"Asphalt"] copy];
    floor.firstMaterial.diffuse.contentsTransform=SCNMatrix4MakeScale(.25,.25,1);
    floor.firstMaterial.roughness.contentsTransform=SCNMatrix4MakeScale(.25,.25,1);
    floor.reflectionCategoryBitMask=1;floor.reflectivity=.13;floor.reflectionResolutionScaleFactor=.20;floor.reflectionFalloffEnd=45;
    [world.rootNode addChildNode:[SCNNode nodeWithGeometry:floor]];
    car=child(world.rootNode,@"BMW 1 Series M");shell=child(car,@"body");
    SCNPlane *shadow=[SCNPlane planeWithWidth:2.27 height:4.95];
    shadow.firstMaterial.lightingModelName=SCNLightingModelConstant;
    shadow.firstMaterial.diffuse.contents=texture(@"Contact.png");
    shadow.firstMaterial.writesToDepthBuffer=NO;
    SCNNode *contact=[SCNNode nodeWithGeometry:shadow];contact.eulerAngles=SCNVector3Make(-M_PI_2,0,0);
    contact.position=SCNVector3Make(0,.026,0);contact.renderingOrder=2;[car addChildNode:contact];
    for (NSDictionary *w in jsonFile(@"Wheels.json")[@"wheels"]) {
        SCNNode *node=child(car,w[@"name"]);node.position=SCNVector3Make([w[@"x"] floatValue],[w[@"y"] floatValue],[w[@"z"] floatValue]);wheels[w[@"name"]]=node;
    }
    for (float x : {-.64f,.64f}) {
        SCNNode *lamp=light(SCNLightTypeSpot,rgb(@"ffecd8"),850,car);
        lamp.position=SCNVector3Make(x,.64,-1.9);lamp.eulerAngles=SCNVector3Make(-.12,0,0);
        lamp.light.spotInnerAngle=31;lamp.light.spotOuterAngle=57;
        lamp.light.attenuationStartDistance=4;lamp.light.attenuationEndDistance=39;
    }
    SCNNode *moon=light(SCNLightTypeDirectional,rgb(@"b7c6e4"),780,world.rootNode);
    moon.eulerAngles=SCNVector3Make(-.98,-.44,-.2);
    light(SCNLightTypeAmbient,rgb(@"c2c8df"),190,world.rootNode);
    eye=child(world.rootNode,@"Chase");eye.camera=[SCNCamera camera];eye.camera.fieldOfView=64;
    eye.camera.zNear=.18;eye.camera.zFar=750;eye.camera.wantsHDR=YES;eye.camera.wantsExposureAdaptation=NO;
    eye.camera.bloomIntensity=.30;eye.camera.bloomThreshold=1.15;eye.camera.bloomBlurRadius=6;
    eye.camera.vignettingIntensity=.22;eye.camera.vignettingPower=.65;
}
extern "C" void ssMesh(int isCar,const char *groupName,const char *surface,const float *verts,int count,const int *indices,int countI) {
    @autoreleasepool {
        NSString *name=[NSString stringWithUTF8String:groupName],*material=[NSString stringWithUTF8String:surface];

        NSData *data=[NSData dataWithBytes:verts length:count*32];
        auto source=^(SCNGeometrySourceSemantic semantic,NSInteger components,NSInteger offset){
            return [SCNGeometrySource geometrySourceWithData:data semantic:semantic vectorCount:count floatComponents:YES componentsPerVector:components bytesPerComponent:4 dataOffset:offset dataStride:32];};
        NSData *index=[NSData dataWithBytes:indices length:countI*4];
        SCNGeometryElement *tri=[SCNGeometryElement geometryElementWithData:index primitiveType:SCNGeometryPrimitiveTypeTriangles primitiveCount:countI/3 bytesPerIndex:4];
        SCNGeometry *geometry=[SCNGeometry geometryWithSources:@[source(SCNGeometrySourceSemanticVertex,3,0),source(SCNGeometrySourceSemanticNormal,3,12),source(SCNGeometrySourceSemanticTexcoord,2,24)] elements:@[tri]];
        geometry.firstMaterial=materials[material];
        if ([material isEqualToString:@"Asphalt"]) {
            // A translucent, full-scale aggregate layer breaks up the reflected scene.
            SCNMaterial *aggregate=[materials[material] copy];
            aggregate.transparency=.74;aggregate.transparencyMode=SCNTransparencyModeAOne;
            aggregate.writesToDepthBuffer=NO;geometry.firstMaterial=aggregate;
        }
        SCNNode *node=[SCNNode nodeWithGeometry:geometry];node.name=material;
        if ([material isEqualToString:@"Asphalt"]){node.position=SCNVector3Make(0,.004,0);node.renderingOrder=-2;}
        if(isCar>=2){
            SCNNode *base=templates[name];if(!base){base=[SCNNode node];templates[name]=base;}
            [base addChildNode:node];return;
        }
        SCNNode *parent=isCar ? (wheels[name] ?: shell) : groups[name];
        if (!parent) {parent=child(world.rootNode,name);groups[name]=parent;}
        [parent addChildNode:node];
    }
}
void poseWorld(const Frame &f) {
    car.position=SCNVector3Make(f.x,0,f.z);car.eulerAngles=SCNVector3Make(0,-f.heading,0);
    shell.eulerAngles=SCNVector3Make(f.pitch,0,f.lean);
    for (NSString *name in wheels) {
        simd_quatf turn=simd_quaternion([name hasPrefix:@"front"] ? -f.steer*.40f : 0.f, (simd_float3){0,1,0});
        wheels[name].simdOrientation=simd_mul(turn,simd_quaternion(-f.wheel,(simd_float3){1,0,0}));
    }
    eye.position=SCNVector3Make(f.cameraX,f.cameraY,f.cameraZ);
    [eye lookAt:SCNVector3Make(f.targetX,1.05,f.targetZ)];
}


struct Actor {float x,z,h,scale;int type,model,pose,active;};
extern "C" void ssActors(const Actor *a,int count,float x,float z,float h){
    if(residents.count==0){
        visualState.assign(count,-1);
        for(int i=0;i<count;i++)[residents addObject:NSNull.null];
        NSArray *colors=@[@"236a9b",@"e3d2ac",@"dfbe26",@"9b3644",@"718a78",@"4d5263"];
        for(int i=0;i<6;i++){
            SCNNode *base=[templates[@"traffic"] clone];
            for(SCNNode *n in base.childNodes)if([n.name isEqualToString:@"Paint"]){
                n.geometry=[n.geometry copy];SCNMaterial *m=[n.geometry.firstMaterial copy];m.diffuse.contents=rgb(colors[i]);n.geometry.firstMaterial=m;
            }
            templates[[NSString stringWithFormat:@"car%d",i]]=base;
        }
    }
    float sx=sin(h),cz=cos(h);
    for(int i=0;i<count;i++){
        const Actor &p=a[i];float dx=p.x-x,dz=p.z-z,dist=dx*dx+dz*dz;
        bool visible=p.active && dist<(p.type==2?135*135:230*230) && (dist<400 || dx*sx-dz*cz>=-15);
        id entry=residents[i];SCNNode *n=entry==NSNull.null?nil:entry;
        if(!visible){if(n && !n.hidden)n.hidden=YES;continue;}
        if(!n){
            n=p.type==1?[templates[[NSString stringWithFormat:@"car%d",p.model]] clone]:[SCNNode node];
            n.categoryBitMask=p.type==2?2:1;[world.rootNode addChildNode:n];residents[i]=n;
        }
        n.hidden=NO;
        if(p.type==2 && visualState[i]!=p.pose){
            n.geometry=templates[[NSString stringWithFormat:@"p%d_%d",p.model,p.pose]].childNodes.firstObject.geometry;
            visualState[i]=p.pose;
        }
        n.position=SCNVector3Make(p.x,p.type==2?.14:0,p.z);
        n.eulerAngles=SCNVector3Make(0,-p.h+(p.type==2?M_PI:0),0);
        n.scale=SCNVector3Make(p.scale,p.scale,p.scale);
    }
}
