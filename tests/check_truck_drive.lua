-- GIANTS callbacks and differential graph test double for the truck.
local file = assert(arg[1], "usage: lua check_truck_drive.lua path/to/R3DTruckDrive.lua")
local vehicleType = {events = {}, overrides = {}}
Motorized, Wheels = {}, {}
SpecializationUtil = {
    hasSpecialization = function(wanted, specs)
        for _, spec in ipairs(specs) do
            if spec == wanted then return true end
        end
        return false
    end,
    registerEventListener = function(target, name, spec) target.events[name] = assert(spec[name]) end,
    registerOverwrittenFunction = function(target, name, fn) target.overrides[name] = fn end,
}

local graphs = {}
function removeAllDifferentials(node)
    local graph = assert(graphs[node])
    graph.entries = {}
    graph.removals = graph.removals + 1
end

function addDifferential(node, first, firstWheel, second, secondWheel, torque, maxRatio)
    local graph = assert(graphs[node]).entries
    assert(firstWheel == secondWheel)
    if firstWheel then
        assert(first > 0 and second > 0)
    else
        assert(first ~= second and first >= 0 and second >= 0 and first < #graph and second < #graph)
    end
    for _, entry in ipairs(graph) do
        if entry[3] == firstWheel then
            assert(first ~= entry[1] and first ~= entry[2] and second ~= entry[1] and second ~= entry[2])
        end
    end
    graph[#graph + 1] = {first, second, firstWheel, torque, maxRatio}
end

function getWheelShapeAxleSpeed(node, shape)
    assert(node.physics.wheelShape == shape and shape > 0)
    return node.axleSpeed
end

function getWheelShapeSlip(node, shape)
    assert(node.physics.wheelShape == shape and shape > 0)
    return node.slip, .9
end

dofile(file)
local Drive = R3DTruckDrive
assert(Drive.prerequisitesPresent({Motorized, Wheels}))
assert(not Drive.prerequisitesPresent({Motorized}))
Drive.registerEventListeners(vehicleType)
Drive.registerOverwrittenFunctions(vehicleType)

local function diff(first, second, wheels, torque, ratio)
    return {diffIndex1 = first, diffIndex2 = second, diffIndex1IsWheel = wheels,
        diffIndex2IsWheel = wheels, torqueRatio = torque, maxSpeedRatio = ratio}
end

local function vehicle(node, server, multiplayer, differentialIndex)
    g_currentMission = {missionDynamicInfo = {isMultiplayer = multiplayer}}
    local graph = {entries = {}, removals = 0}
    graphs[node] = graph
    local front = diff(1, 2, true, .49, 1.4)
    local rear = diff(3, 4, true, .51, 1.5)
    local configurations = {
        {front, rear, diff(0, 1, false, .52, 1.4)},
        {front, rear, diff(5, 6, true, .47, 1.6), diff(1, 2, false, .53, 1.7), diff(0, 3, false, .54, 1.8)},
    }
    local v = {isServer = server, isAddedToPhysics = false, wheels = {}, graph = graph,
        running = false, load = 0, speed = 0, updates = 0,
        spec_motorized = {motorizedNode = node, motor = {}, differentials = configurations[differentialIndex or 1]}}
    for i = 1, differentialIndex == 2 and 6 or 4 do
        local w = {axleSpeed = 4, slip = 0,
            physics = {wheelShape = 10 + i, hasGroundContact = true, radius = .5}}
        w.node = w
        v.wheels[i] = w
    end
    function v:getWheelFromWheelIndex(i) return self.wheels[i] end
    function v:getIsMotorStarted() return self.running end
    function v:getLastSpeed() return self.speed end
    function v:getMotorLoadPercentage() return self.load end
    function v:updateMotorProperties()
        self.updates = self.updates + 1
        assert(self.isServer and self.isAddedToPhysics)
    end
    vehicleType.events.onLoad(v)
    return v
end

local function insert(v, succeed)
    local function original(self, marker)
        assert(marker == "insert" and self == v)
        if not succeed then return false end
        self.isAddedToPhysics = true
        -- A native XML graph is present before the specialization runs.
        self.graph.entries = {{"native front"}, {"native rear"}, {"native center"}}
        if #self.spec_motorized.differentials == 5 then
            self.graph.entries = {{"native front"}, {"native rear"}, {"native middle"},
                {"native tandem"}, {"native center"}}
        end
        return true
    end
    assert(vehicleType.overrides.addToPhysics(v, original, "insert") == succeed)
end

local function remove(v)
    local function original(self, marker)
        assert(marker == "remove" and self == v)
        self.isAddedToPhysics = false
        self.graph.entries = {}
        return true
    end
    assert(vehicleType.overrides.removeFromPhysics(v, original, "remove"))
end

local function check(v, awd, updates)
    assert(v.r3dTruckDrive.awd == awd, "wrong drive state")
    assert(v.updates == updates and v.graph.removals == updates, "wrong rebuild count")
    if awd == nil then return end
    local entries, wheels = v.graph.entries, v.wheels
    local function axle(entry, left, right, torque, ratio)
        assert(entry[1] == wheels[left].physics.wheelShape and entry[2] == wheels[right].physics.wheelShape)
        assert(entry[3] and entry[4] == torque and entry[5] == ratio)
    end
    local function split(entry, first, second, torque, ratio)
        assert(entry[1] == first and entry[2] == second and not entry[3])
        assert(entry[4] == torque and entry[5] == ratio)
    end
    local tandem = #wheels == 6
    assert(v.r3dTruckDrive.tandem == tandem, "HUD axle count disagrees with drivetrain")
    local rear = awd and 2 or 1
    assert(#entries == rear + (tandem and 2 or 0) + (awd and 1 or 0))
    if awd then
        axle(entries[1], 1, 2, .49, 1.4)
    end
    axle(entries[rear], 3, 4, .51, 1.5)
    if tandem then
        axle(entries[rear + 1], 5, 6, .47, 1.6)
        split(entries[rear + 2], rear - 1, rear, .53, 1.7)
    end
    if awd then
        if tandem then
            split(entries[5], 0, 3, .54, 1.8)
        else
            split(entries[3], 0, 1, .52, 1.4)
        end
    end
end

local tick = vehicleType.events.onUpdate
local v = vehicle(100, true, false)
insert(v, false)
tick(v, 3000)
check(v, nil, 0)
local savedWheel = v.wheels[1]
v.wheels[1] = nil
insert(v, true)
tick(v, 3000)
check(v, nil, 0)
assert(v.graph.entries[1][1] == "native front")
v.wheels[1] = savedWheel
savedWheel.physics.wheelShape = 0
tick(v, 3000)
check(v, nil, 0)
savedWheel.physics.wheelShape = 11
tick(v, 16)
check(v, false, 1)
v.running, v.load = true, .90
tick(v, 2500)
check(v, false, 1)
v.load = .91
tick(v, 2499)
check(v, false, 1)
v.load = .90
tick(v, 1)
v.load = .91
tick(v, 2499)
check(v, false, 1)
tick(v, 1)
check(v, true, 2)

v.load = .75
tick(v, 5000)
check(v, true, 2)
v.load = .74
tick(v, 4999)
check(v, true, 2)
v.wheels[3].slip = .08
tick(v, 1)
v.wheels[3].slip = .079
tick(v, 4999)
check(v, true, 2)
tick(v, 1)
check(v, false, 3)

-- Only longitudinal slip of a grounded, overspeeding rear wheel engages AWD.
v.wheels[1].slip = .8
v.wheels[3].slip = .10
v.wheels[4].slip = .5
v.wheels[4].physics.hasGroundContact = false
tick(v, 16)
check(v, false, 3)
v.wheels[4].physics.hasGroundContact = true
v.wheels[4].axleSpeed = .5
tick(v, 16)
check(v, false, 3)
v.wheels[4].axleSpeed = 4
v.speed = 7.3
tick(v, 16)
check(v, false, 3)
v.speed = 7.1
tick(v, 16)
check(v, true, 4)

v.running = false
v.isClient = true
local lid = {angle = math.rad(-82)}
v.spec_motorized.exhaustFlaps = {{node=lid}}
function setRotation(node,x,y,z)
    assert(node == lid and x == 0 and y == 0)
    node.angle = z
end
vehicleType.events.onStopMotor(v)
assert(lid.angle == 0)
check(v, false, 5)
v.running, v.speed = true, -7.3
v.wheels[4].axleSpeed, v.wheels[4].slip = -4, -.5
tick(v, 16)
check(v, false, 5)
v.speed = -7.1
tick(v, 16)
check(v, true, 6)

remove(v)
check(v, nil, 6)
tick(v, 6000)
check(v, nil, 6)
for i, w in ipairs(v.wheels) do w.physics.wheelShape = 20 + i end
insert(v, true)
check(v, true, 7)
v.spec_motorized.motorizedNode = 0
tick(v, 5000)
check(v, nil, 7)
v.spec_motorized.motorizedNode = 100
tick(v, 16)
check(v, true, 8)
v.running = false
tick(v, 16)
check(v, false, 9)

remove(v)
insert(v, true)
check(v, false, 10)
local foreign = vehicle(200, true, false)
foreign.spec_motorized.differentials[1].diffIndex1 = 2
insert(foreign, true)
tick(foreign, 16)
check(foreign, nil, 0)
assert(foreign.graph.entries[1][1] == "native front")

for _, mp in ipairs({{false, true}, {true, true}, {false, false}}) do
    for index = 1, 2 do
        local inactive = vehicle(300, mp[1], mp[2], index)
        insert(inactive, true)
        tick(inactive, 5000)
        assert(inactive.r3dTruckDrive == nil and inactive.graph.removals == 0)
        assert(#inactive.graph.entries == (index == 1 and 3 or 5))
        assert(inactive.graph.entries[1][1] == "native front")
    end
end

local tandem = vehicle(400, true, false, 2)
tandem.wheels[6].physics.wheelShape = 0
insert(tandem, true)
check(tandem, nil, 0)
assert(#tandem.graph.entries == 5 and tandem.graph.entries[1][1] == "native front")
tandem.wheels[6].physics.wheelShape = 16
tick(tandem, 16)
check(tandem, false, 1)
tandem.running, tandem.load = true, .95
tick(tandem, 2499)
check(tandem, false, 1)
tick(tandem, 1)
check(tandem, true, 2)
tandem.load, tandem.wheels[5].slip = .5, .08
tick(tandem, 5000)
check(tandem, true, 2)
tandem.wheels[5].slip = 0
tick(tandem, 4999)
check(tandem, true, 2)
tick(tandem, 1)
check(tandem, false, 3)

for i = 3, 6 do
    local wheel = tandem.wheels[i]
    wheel.slip, wheel.physics.hasGroundContact = .12, false
    tick(tandem, 16)
    check(tandem, false, (i - 3) * 2 + 3)
    wheel.physics.hasGroundContact = true
    tick(tandem, 16)
    check(tandem, true, (i - 3) * 2 + 4)
    wheel.slip = 0
    tick(tandem, 5000)
    check(tandem, false, (i - 3) * 2 + 5)
end
tandem.wheels[6].slip = .12
tick(tandem, 16)
check(tandem, true, 12)
remove(tandem)
check(tandem, nil, 12)
for i, w in ipairs(tandem.wheels) do w.physics.wheelShape = 30 + i end
insert(tandem, true)
check(tandem, true, 13)
tandem.running = false
vehicleType.events.onStopMotor(tandem)
check(tandem, false, 14)

local foreignTandem = vehicle(500, true, false, 2)
foreignTandem.spec_motorized.differentials[4].diffIndex1 = 0
insert(foreignTandem, true)
tick(foreignTandem, 16)
check(foreignTandem, nil, 0)
assert(#foreignTandem.graph.entries == 5 and foreignTandem.graph.entries[1][1] == "native front")
print("R3D truck automatic drive checks passed for 4×2/4×4 and 6×4/6×6")
