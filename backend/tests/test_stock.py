import nadiroforge.sw_tools as _bridge  # önce köprü yüklenmeli (döngüsel içe aktarma)
from nadiroforge.sw_xbatch import stock_cylinder, stock_size


def test_cylinder_detect_and_size():
    dims = [60.0, 60.02, 120.0]
    assert stock_cylinder(dims, [(2, 60.0), (2, 20.0)]) == (2, 60.02)
    assert stock_cylinder(dims, [(0, 60.0)]) is None          # eksen uyuşmuyor
    assert stock_cylinder([80, 50, 12], [(2, 16.0)]) is None   # delikli plaka kutu kalır
    assert stock_cylinder([80, 50, 12], None)[0] == 2           # zorla: en yakın iki ölçü
    r = stock_size(dims, {"allowance_mm": 1, "axis_allowance": {"x": 2, "z": 3}, "round_to": 5}, (2, 60.02))
    assert r["shape"] == "cyl" and r["d"] == 65 and r["l"] == 125 and r["size"] == "Ø65 x 125"


def test_box_axis_allowance():
    r = stock_size([100, 40, 10], {"axis_allowance": {"x": 5, "y": 0, "z": 2}}, None)
    assert (r["l"], r["w"], r["h"]) == (105, 40, 12) and r["size"] == "105 x 40 x 12"
    r = stock_size([10, 40, 100], {"sorted": False}, None)
    assert (r["l"], r["w"], r["h"]) == (10, 40, 100)


assert _bridge
