"""Interchangeable frame fittings. Dimensions in road coordinates (+X left)."""
from rails_tandem import LEADING

PAINT = 'truckRahmenlack'
BLACK = 'truckKunststoff'
ALLOY = 'truckAluminium'


def toolbox(g):
    # Both doors face out. The shorter right tank leaves another 275 mm.
    g.part('Toolbox')
    for sign, center in ((1, LEADING), (-1, LEADING+.275/2)):
        _box(g, sign, center)


def _box(g, s, z):
    for d in (-.344, .344):
        g.box(PAINT, (s*.501, .647, z+d), (.114, .488, .084), .009)
        g.box(PAINT, (s*.805, .319, z+d), (.668, .046, .078), .007)
        g.rod(PAINT, (s*.476, .75, z+d), (s*.536, .75, z+d), .045)
    g.box(BLACK, (s*.859, .636, z), (.604, .599, 1.032), .036)
    g.box('truckGummi', (s*1.162, .636, z), (.022, .573, 1.01), .010)
    g.box(BLACK, (s*1.184, .636, z), (.045, .598, 1.032), .019)
    # Raised pressing with a narrow border and two flush paddle latches.
    g.box(BLACK, (s*1.211, .597, z), (.022, .343, .92), .011)
    for y in (.478, .597, .716):
        g.box(BLACK, (s*1.224, y, z), (.013, .029, .812), .006)
    for d in (-.337, .337):
        g.box(ALLOY, (s*1.208, .838, z+d), (.014, .094, .145), .006)
        g.box(BLACK, (s*1.216, .837, z+d), (.009, .074, .121), .004)
        g.box(ALLOY, (s*1.223, .849, z+d), (.012, .038, .096), .005)
        g.rod('truckGummi', (s*1.229, .85, z+d), (s*1.232, .85, z+d), .009)
        g.box(ALLOY, (s*1.204, .382, z+d), (.012, .041, .126), .004)
        g.rod(ALLOY, (s*1.195, .351, z+d-.086), (s*1.195, .351, z+d+.086), .017)


def tandem(g):
    # Through-drive housing around the extended propshaft, axle tubes and
    # spring packs. The game supplies tyres, rims and moving wheel colliders.
    g.part('Tandem')
    z = LEADING
    g.rod(PAINT, (-.767,.55,z), (.767,.55,z), .076, 16)
    g.rod(PAINT, (0,.55,z-.15), (0,.55,z+.15), .167, 24)
    g.rod(PAINT, (0,.55,z-.12), (0,.55,z-.095), .181, 24)
    for s in (-1,1):
        g.rod(PAINT, (s*.52,.55,z), (s*.634,.55,z), .177, 24)
        g.rod(PAINT, (s*.51,.55,z), (s*.537,.55,z), .184, 24)
        for i in range(4):
            g.box(PAINT, (s*.417,.645+i*.014,z), (.105,.014,.61+.113*i), .003)
        for d in (-.455,.455):
            g.box(PAINT, (s*.417,.715,z+d), (.139,.161,.112), .014)
            g.rod(ALLOY, (s*.487,.692,z+d), (s*.496,.692,z+d), .027, 6)
        for d in (-.088,.088):
            g.rod(PAINT, (s*.462,.444,z+d), (s*.462,.711,z+d), .012)
        g.box(PAINT, (s*.417,.45,z), (.13,.032,.217), .006)
