"""Network and dispatch charts for logistics."""

from math import isfinite, log2, sqrt
from typing import Any

import pandas as pd
import pydeck as pdk

from utils.charts import SHIP_COLORS
from utils.formatting import percent


def network_map(hubs: pd.DataFrame, lanes: pd.DataFrame, elevated: bool) -> pdk.Deck | None:
    """Draw a schematic link per factory/city pair, with a representative city endpoint."""
    factories: list[dict[str, Any]] = []
    routes = []
    max_hub = hubs.volume.max()
    for hub in hubs.dropna(subset=["fx", "fy"]).to_dict("records"):
        factories.append({
            "origin": [hub["fx"], hub["fy"]], "factory": hub["Factory"],
            "radius": 6 + 9 * sqrt(hub["volume"] / max_hub),
            "info": f"{hub['Factory']} · {hub['volume']:,} đơn · Trong mốc {percent(hub['within'])}",
        })
    valid = lanes.dropna(subset=["fx", "fy", "lon", "lat"]).head(24)
    max_volume = valid.volume.max()
    for lane in valid.to_dict("records"):
        color = [255, 150, 56, 218] if lane["within"] < 80 else [75, 142, 255, 185]
        km = f" · {lane['km']:,.0f} km" if isfinite(lane["km"]) else ""
        routes.append({
            "origin": [lane["fx"], lane["fy"]], "target": [lane["lon"], lane["lat"]],
            "factory": lane["Factory"], "destination": lane["Destination"],
            "weight": 1 + 5 * lane["volume"] / max_volume, "color": color,
            "info": f"{lane['Factory']} → {lane['Destination']}\n{lane['volume']:,} đơn · Trong mốc {percent(lane['within'])}{km}",
        })
    points = [f["origin"] for f in factories] + [r["target"] for r in routes]
    if not points:
        return None
    west, south = map(min, zip(*points))
    east, north = map(max, zip(*points))
    span = max(east - west, (north - south) * 1.6, 4)
    for hub in factories:
        # Pull boundary labels inward when focusing on a single route.
        offset = (hub["origin"][0] - (west + east) / 2) / span
        hub["label_offset"] = [-40 if offset > 0.42 else 40 if offset < -0.42 else 0, -23]
    view = pdk.ViewState(
        longitude=(west + east) / 2, latitude=(south + north) / 2,
        zoom=log2(360 / span) - (0.5 if elevated else 0.33), pitch=35 if elevated else 0,
    )
    layers = [
        pdk.Layer(
            "ArcLayer", id="routes", data=routes, pickable=True, auto_highlight=True,
            get_source_position="origin", get_target_position="target",
            get_source_color="color", get_target_color="color",
            get_width="weight", get_height=0.45 if elevated else 0,
        ),
        pdk.Layer(
            "ScatterplotLayer", id="cities", data=routes, get_position="target",
            get_radius=4, radius_units='"pixels"', get_fill_color="color",
            stroked=True, get_line_color=[238, 245, 255], line_width_min_pixels=1, pickable=True,
        ),
        pdk.Layer(
            "ScatterplotLayer", id="hubs", data=factories, get_position="origin",
            get_radius="radius", radius_units='"pixels"', billboard=True, get_fill_color=[44, 111, 246, 225],
            stroked=True, get_line_color=[216, 235, 255], line_width_min_pixels=2,
            pickable=True, auto_highlight=True,
        ),
        pdk.Layer(
            "TextLayer", id="names", data=factories, get_text="factory", get_position="origin",
            visible=not elevated, get_pixel_offset="label_offset", get_color=[255, 255, 255], get_size=13,
            background=True, get_background_color=[11, 31, 58, 215], background_padding=[4, 2],
        ),
    ]
    return pdk.Deck(layers, initial_view_state=view, map_style="dark", tooltip={"text": "{info}"})


def trend(rates: pd.DataFrame) -> dict[str, Any]:
    return {
        "grid": {"left": 4, "right": 34, "top": 40, "bottom": 5},
        "dataset": {"source": rates},
        "tooltip": {"trigger": "axis", "valueFormatter": "%.1f%%"},
        "legend": {"type": "scroll", "top": 0, "left": 0, "itemWidth": 15},
        "xAxis": {"type": "category", "boundaryGap": False, "axisLabel": {"hideOverlap": True}},
        "yAxis": {"type": "value", "min": 0, "max": 100, "axisLabel": {"formatter": "{value}%"}},
        "series": [
            {
                "type": "line", "name": mode, "encode": {"x": "Ngày đặt", "y": mode},
                "itemStyle": {"color": SHIP_COLORS.get(mode, "#2563EB")},
                "showSymbol": rates[mode].count() <= 10, "symbolSize": 6,
                "connectNulls": True,
            }
            for mode in rates.columns[1:]
        ],
    }


def distribution(orders: pd.DataFrame, limit: int) -> dict[str, Any]:
    days = orders["Shipping Days"].dropna().astype(int)
    bins = days.value_counts().sort_index().rename_axis("Ngày").reset_index(name="Số đơn")
    bins["Trong mốc"] = bins["Số đơn"].where(bins["Ngày"] <= limit, 0)
    bins["Vượt mốc"] = bins["Số đơn"].where(bins["Ngày"] > limit, 0)
    bins["Ngày"] = bins["Ngày"].astype(str)
    return {
        "grid": {"left": 4, "right": 10, "top": 40, "bottom": 5},
        "dataset": {"source": bins},
        "tooltip": {"trigger": "axis", "valueFormatter": "%,d đơn"},
        "legend": {"top": 0, "left": 0, "itemWidth": 15},
        "xAxis": {"type": "category", "name": "Số ngày", "nameLocation": "middle", "nameGap": 30},
        "yAxis": {"type": "value", "minInterval": 1},
        "series": [
            {
                "type": "bar", "name": name, "stack": "orders", "barMaxWidth": 44,
                "itemStyle": {"color": color}, "encode": {"x": "Ngày", "y": name},
            }
            for name, color in (("Trong mốc", "#2563EB"), ("Vượt mốc", "#F97316"))
        ],
    }


def shipment_flow(orders: pd.DataFrame) -> dict[str, Any]:
    """The three columns represent factories, shipping modes and dispatch windows."""
    nodes = []
    links = []
    columns = ["Factory", "Ship Mode", "Status"]
    for depth, column in enumerate(columns):
        for name in orders[column].dropna().unique():
            color = SHIP_COLORS.get(name, "#8596B0")
            if column == "Status":
                color = "#F97316" if name.startswith("Trên") else "#059669"
                if name == "Thiếu ngày xuất":
                    color = "#94A3B8"
            nodes.append({"name": name, "depth": depth, "itemStyle": {"color": color}})
    for source, target in zip(columns, columns[1:]):
        counts = orders.groupby([source, target]).size().reset_index(name="volume")
        for start, end, count in counts.itertuples(index=False, name=None):
            links.append({"source": start, "target": end, "value": int(count)})
    return {
        "tooltip": {"trigger": "item", "valueFormatter": "%,d đơn"},
        "series": [{
            "type": "sankey", "data": nodes, "links": links,
            "left": 4, "right": 115, "top": 12, "bottom": 12, "nodeWidth": 13, "nodeGap": 24,
            "selectedMode": "single", "draggable": False, "emphasis": {"focus": "adjacency"},
            "lineStyle": {"color": "gradient", "opacity": 0.3, "curveness": 0.5},
            "label": {"fontSize": 12, "overflow": "break", "width": 108},
        }],
    }
