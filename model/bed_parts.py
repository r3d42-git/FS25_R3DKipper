"""Three-way tipper fittings and functional meshes in unscaled GIANTS space."""
import math
import box_body
from mechanics import SEAT, SK30


def hydraulics(g, body=SK30, front_seat=2.65):
    x, base, z_ram = body.ram
    y = body.eye[1]-base
    stroke = round(y-.182, 4)
    # Four corner ball seats support the two possible longitudinal pivots
    # and the aft cross-axis. The selected side remains seated during lift.
    for z in (body.pins['Rear'][2], front_seat):
        for s in (-1, 1):
            g.part('Chassis')
            g.box('frame',(s*.802,1.306,z),(.808,.093,.106),.012)
            if body is SK30:
                g.rod('frame',(s*.484,1.248,z),(s*1.14,1.302,z),.039,8)
            g.rod('frame',(s*1.17,1.327,z),(s*1.17,SEAT-.042,z),.064,20)
            # Turned seat and spherical head; the ball lifts out with the deck.
            g.rod('steel',(s*1.17,SEAT-.051,z),(s*1.17,SEAT-.039,z),.046,20)
            g.part('Bed')
            g.rod('frame',(s*1.17,SEAT+.022,z),(s*1.17,1.544,z),.031,20)
            for i in range(11):
                lat=math.pi*(i/10-.5)
                ring=[(s*1.17+.039*math.cos(lat)*math.cos(j*math.tau/16),
                       SEAT+.039*math.sin(lat),z+.039*math.cos(lat)*math.sin(j*math.tau/16))
                      for j in range(16)]
                if i:
                    for k in range(16):
                        g.face('steel',(prev[k-1],ring[k-1],ring[k],prev[k]))
                prev=ring
    g.part('Bed')
    # The compact five-stage cylinder has a smaller head. Keep the
    # mounting plate above its pin even at maximum lateral inclination.
    compact = body.stages == 5
    plate = .016 if compact else .036
    g.box('frame', (x, 1.62-plate/2, z_ram), (.70, plate, .273), .006 if compact else .008)
    for sign in (-1, 1):
        offset = .07 if compact else .092
        g.box('frame', (x+sign*offset, 1.55, z_ram), (.042, .136, .175), .018)
    g.part('Chassis')
    for s in (-1,1):
        g.rod('steel', (x+s*.119,base,z_ram), (x+s*.274,base,z_ram), .048, 20)
    g.part('Ram')
    g.rod('frame',(0,-.048,0),(0,stroke,0),.142,40)
    for ring_y in (.02,stroke-.06,stroke):
        g.rod('frame',(0,ring_y-.025,0),(0,ring_y+.016,0),.156,40)
    for i in range(1,body.stages+1):
        g.part('Tube'+str(i))
        r = .135-.021*i
        top = stroke+.01+i*.029
        g.rod('silver',(0,.012 if compact else .047,0),(0,top,0),r,36)
        g.rod('steel',(0,top-.014,0),(0,top,0),r+.011,36)
    neck, head, pin = (.029, .040, .019) if compact else (.046, .055, .027)
    half, span = (.043, .096) if compact else (.064, .126)
    g.rod('steel',(0,stroke+.12,0),(0,y,0),neck,20)
    g.rod('steel',(-half,y,0),(half,y,0),head,24)
    g.rod('silver',(-span,y,0),(span,y,0),pin,16)


def latches(g, body=SK30):
    # Hook fingers sit just outside the bottom hinge pins. Each bank opens
    # independently, rotating down and out before the selected wall moves.
    for side, (x, y, z) in body.catches.items():
        lateral = side != 'Rear'
        ribs = body.ribs if lateral else box_body.END_RIBS
        def local(u, h, d):
            if lateral:
                return (math.copysign(abs(x)+d, x), y+h, u)
            return (u, y+h, z-d)
        g.part('lock'+side)
        length = max(ribs)+.097
        g.rod('steel',local(-length,0,0),local(length,0,0),.009,10)
        for u in ribs:
            g.part('Bed')
            for offset in (-.066,.066):
                g.rod('panel',local(u+offset-.012,0,0),local(u+offset+.012,0,0),.019,12)
            g.part('lock'+side)
            for a,b in [((0,0),(.040,.024)),((.040,.024),(.087,.030)),((.087,.030),(.097,.027))]:
                g.rod('panel',local(u,*a),local(u,*b),.010,8)
