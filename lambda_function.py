import json
import urllib.request
import urllib.parse


def get_json(url):
    with urllib.request.urlopen(url, timeout=8) as r:
        return json.loads(r.read().decode())


def target_ach(aqi):
    # air changes per hour we want, based on how bad the air is
    if aqi <= 50: return 0
    if aqi <= 100: return 2
    if aqi <= 150: return 3
    if aqi <= 200: return 4
    if aqi <= 300: return 5
    return 6


def speed_label(f):
    if f <= 0: return "Off"
    if f <= 0.3: return "Low"
    if f <= 0.6: return "Medium"
    if f <= 0.85: return "High"
    return "Turbo"


def in_range(h, start, end):
    if start == end: return True
    if start < end: return start <= h < end
    return h >= start or h < end


def lambda_handler(event, context):
    q = event.get("queryStringParameters") or {}
    city = q.get("city", "Delhi")
    try:
        watts = float(q.get("watts", 50))
        cadr = float(q.get("cadr", 250))
        tariff = float(q.get("tariff", 8))
        area = float(q.get("area", 150))
        home_from = int(q.get("home_from", 18))
        home_to = int(q.get("home_to", 9))
    except ValueError:
        return resp(400, {"error": "Please enter numbers only"})

    try:
        geo = get_json("https://geocoding-api.open-meteo.com/v1/search?count=1&name="
                       + urllib.parse.quote(city))
        place = geo["results"][0]
        aq = get_json("https://air-quality-api.open-meteo.com/v1/air-quality"
                      f"?latitude={place['latitude']}&longitude={place['longitude']}"
                      "&hourly=us_aqi&current=us_aqi&timezone=auto")
        times = aq["hourly"]["time"]
        vals = aq["hourly"]["us_aqi"]
        cur = aq["current"]["time"][:13]
        cur_aqi = aq["current"]["us_aqi"]
    except Exception as e:
        return resp(502, {"error": "Could not fetch air quality for that city",
                          "detail": str(e)})

    idx = next((i for i, t in enumerate(times) if t[:13] == cur), 0)

    volume = max(area * 0.0929 * 2.7, 1)   # room volume in cubic metres
    max_ach = cadr / volume                # air changes per hour at full speed

    hours = []
    last = None
    cost = 0.0
    worst_target = 0
    for i in range(idx, min(idx + 24, len(times))):
        v = vals[i]
        estimated = False
        if v is None:                      # missing data: reuse the last known value
            v = last if last is not None else cur_aqi
            estimated = True
        last = v
        hour = int(times[i][11:13])

        target = target_ach(v)
        worst_target = max(worst_target, target)
        frac = min(1.0, target / max_ach) if target else 0
        if frac > 0:
            frac = max(frac, 0.2)

        home = in_range(hour, home_from, home_to)
        if not home:                       # nobody home: halve the fan, or off if air is ok
            frac = frac * 0.5 if v > 150 else 0
        if in_range(hour, 22, 6) and v <= 300:   # quiet cap at night
            frac = min(frac, 0.5)

        power_kw = watts * (0.1 + 0.9 * frac ** 2) / 1000 if frac > 0 else 0
        cost += power_kw * tariff
        hours.append({
            "time": f"{hour:02d}:00",
            "aqi": round(float(v)),
            "speed": speed_label(frac),
            "home": home,
            "estimated": estimated,
        })

    blocks = []
    for h in hours:
        if blocks and blocks[-1]["speed"] == h["speed"]:
            blocks[-1]["to"] = h["time"]
        else:
            blocks.append({"from": h["time"], "to": h["time"], "speed": h["speed"]})

    baseline = watts / 1000 * tariff * len(hours)
    return resp(200, {
        "city": place["name"],
        "data_time_local": times[idx],
        "hours": hours,
        "blocks": blocks,
        "plan_cost": round(cost, 2),
        "always_full_cost": round(baseline, 2),
        "saved": round(baseline - cost, 2),
        "max_ach": round(max_ach, 1),
        "undersized": worst_target > max_ach,
        "worst_target_ach": worst_target,
        "attribution": "Air quality data by Open-Meteo (CAMS)",
    })


def resp(code, body):
    return {
        "statusCode": code,
        "headers": {"Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*"},
        "body": json.dumps(body),
    }
