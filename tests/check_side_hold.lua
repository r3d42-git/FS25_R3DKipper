-- Run the packaged specialization against a small lateral dynamics fixture.
-- Two limiting cases: the entire rig slides, or the kingpin stays fixed.
local output, lines = print, {}
local rigid = arg[2] == "rigid"
local rear, front = rigid and -1.790077 or -2.36, rigid and 3.066002 or 3.25
local height = rigid and .94 or .75
function print(line) lines[#lines+1] = line end
Trailer, Wheels = {TIPSTATE_CLOSING=3}, {}
SpecializationUtil = {
    hasSpecialization=function(kind, list) return list[kind] end,
    registerEventListener=function(events, name, class) events[name]=assert(class[name]) end
}
dofile(arg[1])
assert(R3DSideHold.prerequisitesPresent({[Trailer]=true, [Wheels]=true}))
assert(not R3DSideHold.prerequisitesPresent({[Trailer]=true}))
local events = {}
R3DSideHold.registerEventListeners(events)
local driver = {speed=0, pedal=0, cruise=0}
function driver:getLastSpeed() return self.speed end
function driver:getAxisForward() return self.pedal end
function driver:getCruiseControlAxis() return self.cruise end
local b = {isServer=true, attached=true, isAddedToPhysics=true, components={{node=7}},
    spec_trailer={}, tip=Trailer.TIPSTATE_CLOSING, mass=5.4, along=0, contact={true,true,true,true}}
if rigid then b.spec_motorized = {} end
function b:getAttacherVehicle() assert(not rigid) return self.attached and driver end
function b:getRootVehicle() return driver end
function b:getTipState() return self.tip end
function b:getWheelFromWheelIndex(i) return {physics={hasGroundContact=self.contact[i]}} end

local nx, nz = math.cos(1.13), -math.sin(1.13)
local function close(a,b) assert(math.abs(a-b)<1e-7) end
function getMass(node) assert(node==7) return b.mass end
function localDirectionToWorld(node,x,y,z)
    assert(node==7 and x==0 and y==0 and z==1)
    return -nz,0,nx
end
function localToWorld(node,x,y,z)
    assert(node==7 and x==0)
    local offset = b.offset
    if z==front then
        close(y,rigid and .94 or 1.212)
        if b.pivot then offset=0 end
    else
        close(y,height)
        close(z,rear)
    end
    return 345+nx*offset-nz*(z+b.along), 120+y, -208+nz*offset+nx*(z+b.along)
end
local function point(node,x,y,z)
    local a,b,c = localToWorld(node,0,height,rear)
    close(x,a) close(y,b) close(z,c)
end
function getVelocityAtWorldPos(node,x,y,z)
    point(node,x,y,z)
    return nx*b.speed, .03, nz*b.speed
end
local calls=0
function addImpulse(node,ix,iy,iz,x,y,z,isLocal)
    point(node,x,y,z)
    assert(isLocal==false and iy==0)
    close(ix*nz-iz*nx,0)
    local delta=(ix*nx+iz*nz)/b.mass
    assert(math.abs(delta)<=1.2*math.min(b.dt,40)*.001+1e-8)
    b.speed=b.speed+delta*(b.pivot and 1.45 or .5)
    calls=calls+1
end
local function start(side)
    b.offset,b.speed=0,0
    b.spec_trailer.currentTipSideIndex=side
    events.onStopTipping(b)
end
local function tick(dt)
    b.dt=dt
    events.onUpdateTick(b,dt)
end
local runs,peak=0,0
for _,pivot in ipairs({true,false}) do
    b.pivot=pivot
    for _,dt in ipairs({16,33,50}) do
        for _,side in ipairs({2,3}) do
            b.mass=pivot and 5.4 or 5.74
            start(side)
            local before,observed=calls,0
            tick(dt)
            assert(calls==before)
            -- A two-second lateral disturbance of 0.1 m/s², then free decay.
            for step=1,math.floor(11900/dt) do
                if step*dt<=2000 then b.speed=b.speed+(side==2 and 1 or -1)*.1*dt*.001 end
                observed=math.max(observed,math.abs(b.offset))
                tick(dt)
                b.offset=b.offset+b.speed*dt*.001
                peak=math.max(peak,math.abs(b.offset))
            end
            assert(calls>before and math.abs(b.offset)<.002)
            assert(b.r3dSideHold and observed>0)
            close(b.r3dSideHold.maxAxle,observed)
            close(b.r3dSideHold.maxPin,pivot and 0 or b.r3dSideHold.maxAxle)
            b.spec_trailer.currentTipSideIndex=nil
            events.onEndTipping(b)
            assert(lines[#lines]:find(side==2 and "left closed" or "right closed"))
            assert(not b.r3dSideHold)
            runs=runs+1
        end
    end
end
assert(peak<.01)

local before=calls
local function inactive()
    b.offset=.05
    tick(16)
    assert(not b.r3dSideHold and calls==before)
end
start(1) inactive()
b.isServer=false start(2) inactive() b.isServer=true
driver.speed=.3 start(2) driver.speed=0 inactive()
for _,pedal in ipairs({-1,1}) do
    start(3) driver.pedal=pedal inactive() driver.pedal=0 inactive()
end
start(2) driver.cruise=1 inactive() driver.cruise=0
start(2) driver.speed=.6 inactive() driver.speed=0
start(3) b.along=.12 inactive() b.along=0
start(2) b.contact[2],b.contact[4]=false,false inactive() b.contact[2],b.contact[4]=true,true
if not rigid then start(2) b.attached=false inactive() b.attached=true end
start(2) b.isAddedToPhysics=false inactive() b.isAddedToPhysics=true
start(3) b.tip=0 inactive() b.tip=3
start(2) b.speed=.8 inactive()
start(3) b.offset=1 tick(16) inactive()
start(3) events.onStartTipping(b) inactive()
start(2) tick(15000) inactive()
if rigid then
    b.spec_wheels={wheels={1,2,3,4,5,6}}
    b.contact={false,false,false,false,true,true}
    start(2) b.offset=.01 tick(16)
    assert(b.r3dSideHold and calls==before+1)
    b.contact[6]=false tick(16)
    assert(not b.r3dSideHold and calls==before+1)
end
output(string.format('{"simulated_runs":%d,"peak_mm":%.2f}',runs,peak*1000))
