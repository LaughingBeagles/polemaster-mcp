"""
star_catalog.py — South Celestial Pole star catalog for PoleMaster frame annotation.
All coordinates are J2000 decimal degrees.
"""

SOUTH_POLE_STARS = [
    {
        "name": "Sigma Octantis",
        "designation": "sig Oct",
        "ra_deg": 317.195,
        "dec_deg": -88.9564,
        "magnitude": 5.42,
        "role": "pole_star",
        "notes": "South Celestial Pole star — ~1deg from true pole",
    },
    {
        "name": "HIP 104382",
        "designation": "HIP 104382",
        "ra_deg": 317.876,
        "dec_deg": -87.605,
        "magnitude": 6.01,
        "role": "pattern",
        "notes": "PoleMaster southern pattern star A",
    },
    {
        "name": "HIP 94013",
        "designation": "HIP 94013",
        "ra_deg": 286.898,
        "dec_deg": -87.930,
        "magnitude": 6.38,
        "role": "pattern",
        "notes": "PoleMaster southern pattern star B",
    },
    {
        "name": "HIP 18724",
        "designation": "HIP 18724",
        "ra_deg": 59.990,
        "dec_deg": -87.449,
        "magnitude": 6.54,
        "role": "pattern",
        "notes": "PoleMaster southern pattern star C",
    },
    {
        "name": "HIP 48952",
        "designation": "HIP 48952",
        "ra_deg": 150.022,
        "dec_deg": -87.363,
        "magnitude": 6.59,
        "role": "pattern",
        "notes": "PoleMaster southern pattern star D",
    },
    {
        "name": "Delta Octantis",
        "designation": "del Oct",
        "ra_deg": 299.028,
        "dec_deg": -84.428,
        "magnitude": 4.32,
        "role": "reference",
        "notes": "Brightest star near SCP — good orientation anchor",
    },
    {
        "name": "Chi Octantis",
        "designation": "chi Oct",
        "ra_deg": 306.370,
        "dec_deg": -87.608,
        "magnitude": 5.27,
        "role": "reference",
        "notes": "Nearby reference star",
    },
    {
        "name": "Tau Octantis",
        "designation": "tau Oct",
        "ra_deg": 329.839,
        "dec_deg": -87.479,
        "magnitude": 5.49,
        "role": "reference",
        "notes": "Nearby reference star",
    },
]

def get_stars_by_role(role):
    return [s for s in SOUTH_POLE_STARS if s["role"] == role]

def get_all_stars():
    return SOUTH_POLE_STARS

def get_pole_star():
    for s in SOUTH_POLE_STARS:
        if s["role"] == "pole_star":
            return s
    raise ValueError("Pole star not found in catalog")
