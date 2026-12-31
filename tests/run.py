"""Check the installable R3D-Kipper ZIP with Python 3.10+ and Lua."""
from json import loads
from math import isclose
from pathlib import Path, PurePosixPath
from shutil import which
from struct import unpack_from
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PACKAGE = ROOT / "build" / "FS25_R3DKipper.zip"
SIDES = ("Rear", "Left", "Right")
LUA_CASES = (
    ("R3DTruckSound", "check_truck_sound"),
    ("R3DTruckDrive", "check_truck_drive"),
    ("R3DTruckHud", "check_truck_hud"),
    ("R3DTruckWipe", "truck_wipe_check"),
    ("R3DTruckPto", "check_truck_pto", "1.010", "0.615", "1"),
    ("R3DSideHold", "check_side_hold", "rigid"),
)


def read_xml(archive, name):
    return ET.fromstring(archive.read(name))


def check_archive(archive):
    names = {path.relative_to(ROOT / "mod").as_posix(): path
             for path in (ROOT / "mod").rglob("*") if path.is_file()
             and not any(part.startswith(".") for part in path.relative_to(ROOT / "mod").parts)}
    assert len(archive.namelist()) == len(names), "ZIP entry count"
    assert set(archive.namelist()) == names.keys(), "ZIP contents differ from mod/"
    assert archive.testzip() is None, "ZIP CRC check failed"
    for name, path in names.items():
        raw = archive.read(name)
        assert raw and raw == path.read_bytes(), name
        if name.endswith(".dds"):
            assert raw.startswith(b"DDS "), name
        if name.endswith(".ogg"):
            assert raw.startswith(b"OggS"), name

    desc = read_xml(archive, "modDesc.xml")
    assert desc.findtext("author") == "R3D42", "Unexpected mod author"
    assert desc.findtext("version") == "1.0.0.0", "Unexpected mod version"
    assert desc.findtext("title/de") == desc.findtext("title/en") == "R3D-Kipper"
    assert desc.find("multiplayer").get("supported") == "false"
    assert desc.findtext("iconFilename") in names
    kind, = desc.findall("vehicleTypes/type")
    assert kind.get("parent") == "tractor" and kind.get("name") == "r3dKipper"
    specs = desc.findall("specializations/specialization")
    assert {spec.get("className") for spec in specs} == {case[0] for case in LUA_CASES}
    assert [spec.get("filename") for spec in specs] == [spec.get("className") + ".lua" for spec in specs]
    assert all(spec.get("filename") in names for spec in specs)
    assert [spec.get("name") for spec in kind.findall("specialization")] == [
        *(spec.get("name") for spec in specs[:-1]),
        "fillVolume", "dischargeable", "trailer", specs[-1].get("name"),
    ]

    item, = desc.findall("storeItems/storeItem")
    vehicle = read_xml(archive, item.get("xmlFilename"))
    assert vehicle.get("type") == kind.get("name")
    assert vehicle.findtext("storeData/name") == "R3D-Kipper"
    assert vehicle.findtext("storeData/image") in names
    model = read_xml(archive, vehicle.findtext("base/filename"))
    assert model.find("Shapes").get("externalShapesFile") in names
    for node in model.findall("Files/File"):
        name = node.get("filename")
        if not name.startswith("$data/"):
            path = PurePosixPath(name)
            assert (path.with_suffix(".dds").as_posix() if path.suffix == ".png" else name) in names, name

    return vehicle, model


def check_mappings(vehicle, model):
    scene = model.find("Scene")
    nodes = scene.findall(".//*[@nodeId]")
    by_name = {node.get("name"): node for node in nodes}
    assert len(nodes) == len(by_name) == len({node.get("nodeId") for node in nodes})
    for mapping in vehicle.findall("i3dMappings/i3dMapping"):
        root, path = mapping.get("node").split(">")
        node = scene[int(root)]
        for index in filter(None, path.split("|")):
            node = node[int(index)]
        assert node is by_name[mapping.get("id")], mapping.attrib
    return by_name


def check_wheels(vehicle, nodes):
    brands = ["CONTINENTAL", "MICHELIN", "BKT", "ALLIANCE"]
    configs = vehicle.findall("wheels/wheelConfigurations/wheelConfiguration")
    assert [config.get("brand") for config in configs] == brands * 2
    save_ids = ["CONTINENTAL_4X2", "MICHELIN_XM47_405", "BKT_FL693M_500", "ALLIANCE_398_445"]
    assert [config.get("saveId") for config in configs] == save_ids + ["TANDEM_" + name for name in save_ids]
    steering = vehicle.findall("wheels/ackermannSteeringConfigurations/ackermannSteering")
    assert len(steering) == 6

    wheels_front = ["wheelFrontLeftReprPhys", "wheelFrontRightReprPhys"]
    wheels_back = ["wheelBack01Left", "wheelBack01Right", "wheelBack02Left", "wheelBack02Right"]
    for index, config in enumerate(configs):
        tandem = index >= 4
        wheels = config.find("wheels")
        assert wheels.get("differentialIndex") == ("2" if tandem else "1")
        steer = steering[int(wheels.get("ackermannSteeringIndex", "1")) - 1]
        assert steer.get("rotCenterNode") == ("tandemCenter" if tandem else "steeringCenterNode")
        assert steer.get("rotMax") == ["45", "45", "35", "32"][index % 4]
        physics = wheels.findall("wheel/physics")
        assert [node.get("repr") for node in physics] == wheels_front + wheels_back[:4 if tandem else 2]
        assert all(node.get("repr") in nodes for node in physics)
        assert [node.get("rotSpeed") for node in physics] == ["1", "1"] + ["0"] * (len(physics) - 2)
        assert [node.get("isLeft") for node in wheels] == ["true", "false"] * (3 if tandem else 2)
        if tandem:
            for back, middle in zip(wheels[2:4], wheels[4:]):
                assert back.attrib == middle.attrib
                rear_physics = dict(back.find("physics").attrib)
                rear_physics["repr"] = rear_physics["repr"].replace("Back01", "Back02")
                assert rear_physics == middle.find("physics").attrib
        assert {change.get("node"): change.get("visibilityActive") for change in config.findall("objectChange")} == {
            "FW_SoloFenders": str(not tandem).lower(),
            "FW_Toolbox": str(not tandem).lower(),
            "FW_Tandem": str(tandem).lower(),
        }

    for name, expected in (("wheelsBack01", -1.790077), ("wheelsBack02", -0.518),
                           ("tandemCenter", -1.1540385), ("steeringCenterNode", -1.79)):
        z = float(nodes[name].get("translation").split()[2])
        assert isclose(z, expected, abs_tol=0.00001), name

    # These are the base game's differential graphs. Lua tests exercise the
    # replacement graphs for rear drive and automatic all-wheel drive.
    groups = vehicle.findall("motorized/differentialConfigurations/differentialConfiguration")
    assert len(groups) == 2
    for group, axles in zip(groups, (2, 3)):
        entries = group.findall("differentials/differential")
        assert len(entries) == 2 * axles - 1
        assert [(d.get("wheelIndex1"), d.get("wheelIndex2")) for d in entries[:axles]] == [
            (str(2 * i + 1), str(2 * i + 2)) for i in range(axles)
        ]
        branch_links = [(d.get("differentialIndex1"), d.get("differentialIndex2")) for d in entries[axles:]]
        assert branch_links == ([("1", "2")] if axles == 2 else [("2", "3"), ("1", "4")])


def check_engines(archive, vehicle, nodes):
    engines = vehicle.findall("motorized/motorConfigurations/motorConfiguration")
    assert len(engines) == 3
    for index, (engine, badge, hp) in enumerate(zip(engines, ("2660", "2670", "2680"), ("600", "700", "780")), 1):
        assert (engine.get("name"), engine.get("hp")) == ("R3D " + badge, hp)
        assert engine.get("consumerConfigurationIndex", "1") == str(index)
        node = "FW_Typ" + badge
        assert engine.find("objectChange").attrib == {
            "node": node, "visibilityActive": "true", "visibilityInactive": "false"
        }
        assert node in nodes
        motor = engine.find("motor")
        assert (motor.get("maxForwardSpeed"), motor.get("maxBackwardSpeed")) == ("70", "15")
        assert len(engine.findall("transmission/forwardGear")) == 12
        assert len(engine.findall("transmission/backwardGear")) == 4

    consumers = vehicle.findall("motorized/consumerConfigurations/consumerConfiguration")
    assert len(consumers) == 3
    for config in consumers:
        assert [(node.get("fillType"), node.get("fillUnitIndex")) for node in config] == [
            ("diesel", "1"), ("def", "2"), ("air", "3")
        ]
    assert [option.get("saveId") for option in vehicle.findall("design4Configurations/design4Configuration")] == [
        "CUMMINS855", "MBV10"
    ]
    assert vehicle.find("base/sounds").get("filename") == "sounds/Cummins855.xml"
    for bank, sample_count in (("Cummins855", 12), ("MBV10", 7)):
        sounds = read_xml(archive, f"sounds/{bank}.xml")
        samples = {node.get("file") for node in sounds.iter() if node.get("file")}
        assert len(samples) == sample_count and samples <= set(archive.namelist()), bank


def check_body(vehicle, nodes):
    configs = vehicle.findall("configurationSets/configurationSet")
    units = vehicle.findall("fillUnit/fillUnitConfigurations/fillUnitConfiguration")
    volumes = vehicle.findall("fillVolume/fillVolumeConfigurations/fillVolumeConfiguration")
    assert len(configs) == len(units) == len(volumes) == 2
    for index, (config, unit, volume, capacity, mesh) in enumerate(
        zip(configs, units, volumes, ("15000", "20000"), ("fillVolume", "fillHigh")), 1
    ):
        assert {item.get("name"): item.get("index") for item in config} == {
            "fillUnit": str(index), "fillVolume": str(index)
        }
        fill = unit.findall("fillUnits/fillUnit")
        assert [node.get("fillTypes") for node in fill] == ["diesel", "def", "air", None]
        assert fill[3].get("capacity") == capacity and fill[3].get("fillTypeCategories") == "BULK"
        fill_volume, = volume.findall("volumes/volume")
        assert fill_volume.get("node") == mesh and fill_volume.get("fillUnitIndex") == "4"
        assert nodes[mesh].get("shapeId")

    changes = {node.get("node"): node for node in units[1].findall("objectChange")}
    assert not units[0].findall("objectChange")
    for name in ("TopBed", "TopLeft", "TopRight", "TopRear"):
        assert nodes[name].get("visibility") == "false"
        assert (changes[name].get("visibilityActive"), changes[name].get("visibilityInactive")) == ("true", "false")
    for side in (*SIDES, "Front"):
        node = changes["wallUpper" + side]
        assert (node.get("compoundChildActive"), node.get("compoundChildInactive")) == ("true", "false")
    for name in ("exactFillRootNode", "fillAutoAimTarget"):
        active = float(changes[name].get("translationActive").split()[1])
        inactive = float(changes[name].get("translationInactive").split()[1])
        assert isclose(active - inactive, 0.5), name

    tips = vehicle.findall("trailer/trailerConfigurations/trailerConfiguration/trailer/tipSide")
    outlets = vehicle.findall("dischargeable/dischargeNode")
    assert len(tips) == len(outlets) == len(SIDES)
    for index, (side, tip, outlet) in enumerate(zip(SIDES, tips, outlets), 1):
        animation = "tipAnimation" + side
        assert tip.get("dischargeNodeIndex") == str(index)
        assert tip.find("animation").get("name") == animation
        assert outlet.get("node") == "discharge" + side
        assert outlet.get("unloadInfoIndex") == str(index)
        assert outlet.get("emptySpeed") == "2900" and outlet.get("fillUnitIndex") == "4"
        assert outlet.get("allowAIDischarge") == str(index == 1).lower()
        parts = vehicle.findall(f"animations/animation[@name='{animation}']/part[@node='discharge{side}']")
        rates = [float(part.get("endTipSideEmptyFactor")) for part in parts]
        assert len(rates) == 13 and rates == sorted(rates) and rates[0] == 0.02 and rates[-1] == 1.0
        assert float(parts[0].get("endTime")) == 4.2 and float(parts[-1].get("endTime")) == 7.2

    assert vehicle.find("base/components").get("maxMass") == "26000"
    assert [joint.get("jointType") for joint in vehicle.findall("attacherJoints//attacherJoint")] == [
        "trailer", "trailerLow"
    ]
    hoses = vehicle.findall("connectionHoses/target")
    assert len(hoses) == 7
    pto = vehicle.find("powerTakeOffs/output")
    assert pto.get("outputNode") == "ptoBack"
    assert all(node.get("attacherJointIndices") == "1 2" for node in (*hoses, pto))

    for group, count in (("baseColor", 12), ("designColor", 13), ("designColor2", 12), ("rimColor", 5),
                         ("design", 4), ("design2", 2), ("design3", 2), ("design4", 2)):
        assert len(vehicle.findall(f"{group}Configurations/{group}Configuration")) == count, group


def green_channel(dds, width, x, y):
    """Read the green channel of one pixel from a DXT5 color block."""
    offset = 128 + (y // 4 * (width // 4) + x // 4) * 16
    color0, color1, selectors = unpack_from("<HHI", dds, offset + 8)
    green0, green1 = (((color >> 5) & 63) * 255 // 63 for color in (color0, color1))
    greens = (green0, green1, (2 * green0 + green1) // 3, (green0 + 2 * green1) // 3)
    return greens[selectors >> (2 * (y % 4 * 4 + x % 4)) & 3]


def check_hud(archive):
    for name, width, axles in (("r3dTruckHud.dds", 2048, (139, 174)),
                               ("r3dKipperTandemHud.dds", 512, (134, 162, 183))):
        raw = archive.read(name)
        assert raw[84:88] == b"DXT5" and unpack_from("<II", raw, 12) == (1024, width), name
        assert len(raw) >= 128 + width * 1024, name
        for awd in (False, True):
            for axle, y in enumerate(axles):
                for x in (55, 145):
                    # Sample the lit tread around its dark center groove.
                    row = int(2.5 * y) + 512 * awd
                    green = max(green_channel(raw, width, x, row + dy) for dy in range(-6, 7))
                    assert (green > 145) == (awd or axle > 0), (name, awd, axle, x)


def check_lua(archive, lua):
    with TemporaryDirectory() as work:
        for name, case, *args in LUA_CASES:
            script = Path(work) / (name + ".lua")
            script.write_bytes(archive.read(script.name))
            result = subprocess.check_output([lua, HERE / (case + ".lua"), script, *args], text=True)
            if name == "R3DSideHold":
                assert loads(result)["simulated_runs"] == 12
            print(f"{name} OK", flush=True)


def run():
    if not __debug__:
        raise SystemExit("Run tests with assertions enabled.")
    lua = which("lua")
    if lua is None:
        raise SystemExit("Install Lua and make the lua command available on PATH.")
    if not PACKAGE.is_file():
        raise SystemExit(f"Run build.py first. Missing package {PACKAGE}")
    with ZipFile(PACKAGE) as archive:
        vehicle, model = check_archive(archive)
        nodes = check_mappings(vehicle, model)
        check_wheels(vehicle, nodes)
        check_engines(archive, vehicle, nodes)
        check_body(vehicle, nodes)
        check_hud(archive)
        print("ZIP, I3D, wheels, differential graphs, engines, bodies, tip sides and HUD OK", flush=True)
        check_lua(archive, lua)


if __name__ == "__main__":
    run()
