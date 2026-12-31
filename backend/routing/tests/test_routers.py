import pytest

from routing.exceptions import NoRouteError
from routing.services import osrm, valhalla

STOPS = [(38.5, -120.2), (40.0, -121.0), (43.252, -126.453)]

# (38.5, -120.2), (40.7, -120.95), (43.252, -126.453)
SHAPE = "_izlhA~rlgdF_{geC~ywl@_kwzCn`{nI"


def capture_request(monkeypatch, router, response):
    request = {}

    def fake_request(service, method, url, **kwargs):
        request.update(url=url, **kwargs)
        return response

    monkeypatch.setattr(router, "request_json", fake_request)
    return request


def test_valhalla_sends_the_gross_weight_and_reads_truck_steps(monkeypatch):
    trip = {
        "legs": [
            {
                "shape": SHAPE,
                "maneuvers": [
                    {
                        "begin_shape_index": 0,
                        "end_shape_index": 1,
                        "length": 100,
                        "time": 7200,
                        "street_names": ["I 5 North"],
                    },
                    {
                        "begin_shape_index": 1,
                        "end_shape_index": 2,
                        "length": 300,
                        "time": 18_000,
                        "street_names": ["Main Street", "US 101"],
                    },
                    {"begin_shape_index": 2, "end_shape_index": 2, "length": 0, "time": 0},
                ],
            }
        ]
    }
    response = {"trip": trip, "alternates": [{"trip": trip}]}
    request = capture_request(monkeypatch, valhalla, (200, response))
    paths = valhalla.fetch_paths(STOPS, load_lb=45_000, alternates=2)

    truck = request["json"]["costing_options"]["truck"]
    assert truck["weight"] == pytest.approx(36.3)
    assert [location.get("type") for location in request["json"]["locations"]] == [
        None,
        "through",
        None,
    ]
    assert len(paths) == 2
    assert paths[0].miles == [0, 100, 400]
    assert paths[0].seconds == [0, 7200, 25_200]
    assert paths[0].road_miles == {"I-5": 100, "US-101": 300}


def test_osrm_uses_lng_lat_order_and_converts_meters(monkeypatch):
    step = {
        "geometry": SHAPE,
        "distance": 160_934.4,
        "duration": 7200,
        "ref": "I 80; US 40",
        "name": "",
    }
    request = capture_request(monkeypatch, osrm, (200, {"routes": [{"legs": [{"steps": [step]}]}]}))
    path = osrm.fetch_paths(STOPS[:2], load_lb=0)[0]

    assert request["url"].endswith("/-120.2,38.5;-121.0,40.0")
    assert path.distance_miles == pytest.approx(100)
    assert path.driving_seconds == pytest.approx(7200)
    assert path.road_miles == {"I-80": pytest.approx(100)}


@pytest.mark.parametrize("router", [valhalla, osrm])
def test_bad_request_means_no_route(monkeypatch, router):
    capture_request(monkeypatch, router, (400, {}))
    with pytest.raises(NoRouteError):
        router.fetch_paths(STOPS, load_lb=0)
