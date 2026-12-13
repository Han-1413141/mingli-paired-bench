"""Time-based chart calculation retained from the retired French birth archive."""

from datetime import datetime, timezone


def make_charts(clock):
    from mingli_paired.natal_migration import geometry, natal_chart, positions

    utc = datetime.fromisoformat(clock["nominal_utc"]).replace(tzinfo=timezone.utc)
    t, asc, ayan, nodes = geometry(utc, clock["chart_lat"], clock["chart_lon"])
    longitudes = positions(t)
    return {
        track: natal_chart(track, asc, ayan, nodes, longitudes)
        for track in ("western", "jyotish")
    }


if __name__ == "__main__":
    raise SystemExit("法国档案年龄卷 v1 已退役。现行赛事选卷见 docs/china-time.md。")
