import datetime
import math
import os
import swisseph as swe

# Siliguri, West Bengal coordinates: (longitude, latitude, elevation in meters)
SILIGURI = (88.4285, 26.7100, 124.0)
IST_OFFSET_DAYS = 5.5 / 24.0
EPHE_FLAG = swe.FLG_MOSEPH  # Built-in Moshier ephemeris (no external files needed)

# Set to False to exclude monthly Purnima, Amavasya, and Ekadashi markers
INCLUDE_TITHI_MARKERS = True

# (Bengali name, English transliteration) indexed by Rashi: 0=Mesha .. 11=Meena
MONTHS = [
    ("বৈশাখ", "Boishakh"),      # 0: Mesha (Apr)
    ("জ্যৈষ্ঠ", "Jyoishtho"),    # 1: Vrishabha (May)
    ("আষাঢ়", "Asharh"),         # 2: Mithuna (Jun)
    ("শ্রাবণ", "Shraban"),       # 3: Karka (Jul)
    ("ভাদ্র", "Bhadro"),         # 4: Simha (Aug)
    ("আশ্বিন", "Ashwin"),        # 5: Kanya (Sep)
    ("কার্তিক", "Kartik"),        # 6: Tula (Oct)
    ("অগ্রহায়ণ", "Agrahayan"),   # 7: Vrishchika (Nov)
    ("পৌষ", "Poush"),            # 8: Dhanu (Dec)
    ("মাঘ", "Magh"),             # 9: Makara (Jan)
    ("ফাল্গুন", "Falgun"),        # 10: Kumbha (Feb)
    ("চৈত্র", "Chaitra"),         # 11: Meena (Mar)
]

# Major West Bengal lunar festivals: (amanta_month 0=Chaitra..11=Phalguna, tithi 1..30, rule, bn, en)
WB_LUNAR_FESTIVALS = [
    # Magha (10)
    (10, 5,  "purvahna",  "সরস্বতী পূজা",        "Saraswati Puja"),
    (10, 29, "nishitha",  "মহাশিবরাত্রি",        "Maha Shivaratri"),
    # Phalguna (11)
    (11, 15, "sunrise",   "দোল পূর্ণিমা",         "Dol Purnima"),
    # Chaitra (0)
    (0,  9,  "madhyahna", "রাম নবমী",           "Ram Navami"),
    # Vaishakha (1)
    (1,  3,  "sunrise",   "অক্ষয় তৃতীয়া",        "Akshaya Tritiya"),
    (1,  15, "sunrise",   "বুদ্ধ পূর্ণিমা",        "Buddha Purnima"),
    # Jyeshtha (2)
    (2,  6,  "sunrise",   "জামাই ষষ্ঠী",         "Jamai Shashthi"),
    (2,  15, "sunrise",   "স্নানযাত্রা",          "Snana Yatra"),
    # Ashadha (3)
    (3,  2,  "sunrise",   "রথযাত্রা",            "Rath Yatra"),
    (3,  15, "sunrise",   "গুরু পূর্ণিমা",         "Guru Purnima"),
    # Shravana (4)
    (4,  15, "sunrise",   "রাখী পূর্ণিমা",         "Raksha Bandhan"),
    (4,  23, "sunrise",   "জন্মাষ্টমী",          "Janmashtami"),
    # Bhadrapada (5)
    (5,  30, "aparahna",  "মহালয়া",            "Mahalaya"),
    # Ashwin (6)
    (6,  6,  "sunrise",   "মহাষষ্ঠী",            "Maha Shashthi"),
    (6,  7,  "sunrise",   "মহাসপ্তমী",           "Maha Saptami"),
    (6,  8,  "sunrise",   "মহাষ্টমী",            "Maha Ashtami"),
    (6,  9,  "sunrise",   "মহানবমী",            "Maha Navami"),
    (6,  10, "sunrise",   "বিজয়া দশমী",         "Vijaya Dashami"),
    (6,  15, "nishitha",  "কোজাগরী লক্ষ্মী পূজা",  "Kojagari Lakshmi Puja"),
    (6,  30, "nishitha",  "কালী পূজা",           "Kali Puja"),
    # Kartika (7)
    (7,  2,  "madhyahna", "ভাই ফোঁটা",          "Bhai Phonta"),
    (7,  9,  "sunrise",   "জগদ্ধাত্রী পূজা",      "Jagaddhatri Puja"),
    (7,  15, "sunrise",   "রাস পূর্ণিমা",         "Raas Purnima"),
]

BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_SUN_CACHE = {}


def to_bn(n: int) -> str:
    return str(n).translate(BN_DIGITS)


def sun_tropical_lon(jd_ut: float) -> float:
    pos, _ = swe.calc_ut(jd_ut, swe.SUN, EPHE_FLAG)
    return pos[0] % 360.0


def moon_tropical_lon(jd_ut: float) -> float:
    pos, _ = swe.calc_ut(jd_ut, swe.MOON, EPHE_FLAG)
    return pos[0] % 360.0


def sidereal_sun_lon(jd_ut: float) -> float:
    pos, _ = swe.calc_ut(jd_ut, swe.SUN, EPHE_FLAG | swe.FLG_SIDEREAL)
    return pos[0] % 360.0


def jd_to_ist_date(jd_ut: float) -> datetime.date:
    y, m, d, _ = swe.revjul(jd_ut + IST_OFFSET_DAYS)
    return datetime.date(y, m, d)


def sunrise_sunset_jd(d: datetime.date):
    """Apparent upper-limb sunrise and sunset (UT Julian Days) for Siliguri."""
    if d in _SUN_CACHE:
        return _SUN_CACHE[d]
    jd_00_ist = swe.julday(d.year, d.month, d.day, 0.0) - IST_OFFSET_DAYS
    _, sr = swe.rise_trans(
        jd_00_ist, swe.SUN, swe.CALC_RISE, SILIGURI, 0.0, 0.0, EPHE_FLAG
    )
    _, ss = swe.rise_trans(
        sr[0], swe.SUN, swe.CALC_SET, SILIGURI, 0.0, 0.0, EPHE_FLAG
    )
    _SUN_CACHE[d] = (sr[0], ss[0])
    return sr[0], ss[0]


def find_sankranti_jd(year: int, rashi_idx: int) -> float:
    """Find UT Julian Day when Lahiri sidereal Sun crosses rashi_idx * 30°."""
    target = (rashi_idx * 30.0) % 360.0
    approx_month = ((rashi_idx - 9) % 12) + 1
    jd_mid = swe.julday(year, approx_month, 15, 0.0)
    lo, hi = jd_mid - 5.0, jd_mid + 5.0

    for _ in range(55):
        mid = 0.5 * (lo + hi)
        diff = ((sidereal_sun_lon(mid) - target + 180.0) % 360.0) - 180.0
        if diff < 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def bengali_month_start_date(year: int, rashi_idx: int) -> datetime.date:
    """West Bengal Bishuddha Siddhanta midnight (Nishitha) rule for Siliguri."""
    jd_sank = find_sankranti_jd(year, rashi_idx)
    ist_date = jd_to_ist_date(jd_sank)

    sr_ist, _ = sunrise_sunset_jd(ist_date)
    vara_date = (
        ist_date - datetime.timedelta(days=1) if jd_sank < sr_ist else ist_date
    )

    _, ss_vara = sunrise_sunset_jd(vara_date)
    sr_next, _ = sunrise_sunset_jd(vara_date + datetime.timedelta(days=1))
    nishitha = 0.5 * (ss_vara + sr_next)

    offset = 1 if jd_sank <= nishitha else 2
    return vara_date + datetime.timedelta(days=offset)


def build_days(start_year: int, end_year: int):
    """Build daily Bengali solar records across [start_year, end_year]."""
    transitions = [
        (bengali_month_start_date(start_year - 1, 8), 8, (start_year - 1) - 593)
    ]

    rashi_order = [9, 10, 11, 0, 1, 2, 3, 4, 5, 6, 7, 8]
    for yr in range(start_year, end_year + 1):
        for rashi in rashi_order:
            bangabda = yr - 594 if rashi in (9, 10, 11) else yr - 593
            transitions.append((bengali_month_start_date(yr, rashi), rashi, bangabda))

    transitions.append(
        (bengali_month_start_date(end_year + 1, 9), 9, (end_year + 1) - 594)
    )

    range_start = datetime.date(start_year, 1, 1)
    range_end = datetime.date(end_year, 12, 31)
    days = []

    for i in range(len(transitions) - 1):
        m_start, rashi, bangabda = transitions[i]
        next_start = transitions[i + 1][0]
        bn_name, en_name = MONTHS[rashi]
        cur = m_start
        bn_day = 1
        while cur < next_start:
            if range_start <= cur <= range_end:
                is_last = (cur + datetime.timedelta(days=1)) == next_start
                days.append({
                    "date": cur,
                    "rashi": rashi,
                    "is_last": is_last,
                    "bn_day": bn_day,
                    "bn_month": bn_name,
                    "en_month": en_name,
                    "bangabda": bangabda,
                })
            cur += datetime.timedelta(days=1)
            bn_day += 1
    return days


def find_phase_near(jd_approx: float, target_deg: float) -> float:
    lo, hi = jd_approx - 2.0, jd_approx + 2.0
    for _ in range(45):
        mid = 0.5 * (lo + hi)
        elong = (moon_tropical_lon(mid) - sun_tropical_lon(mid)) % 360.0
        diff = ((elong - target_deg + 180.0) % 360.0) - 180.0
        if diff < 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def find_new_moons(start_date: datetime.date, end_date: datetime.date):
    synodic = 29.530588861
    jd_start = swe.julday(start_date.year, start_date.month, start_date.day, 0.0)
    jd_end = swe.julday(end_date.year, end_date.month, end_date.day, 0.0)
    k0 = math.floor((jd_start - 35.0 - 2451550.2597) / synodic)
    k1 = math.ceil((jd_end + 35.0 - 2451550.2597) / synodic)
    return [find_phase_near(2451550.2597 + k * synodic, 0.0) for k in range(k0, k1 + 1)]


def find_tithi_window(nm_start: float, nm_end: float, tithi_num: int):
    def solve_elong(target_deg: float) -> float:
        lo, hi = nm_start, nm_end
        for _ in range(45):
            mid = 0.5 * (lo + hi)
            elong = (moon_tropical_lon(mid) - sun_tropical_lon(mid)) % 360.0
            diff = ((elong - target_deg + 180.0) % 360.0) - 180.0
            if diff < 0.0:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    t_start = nm_start if tithi_num == 1 else solve_elong((tithi_num - 1) * 12.0)
    t_end = nm_end if tithi_num == 30 else solve_elong(tithi_num * 12.0)
    return t_start, t_end


def day_kalas(d: datetime.date):
    sr, ss = sunrise_sunset_jd(d)
    sr_next, _ = sunrise_sunset_jd(d + datetime.timedelta(days=1))
    dinamana = ss - sr
    ratrimana = sr_next - ss
    return {
        "sunrise": sr,
        "sunset": ss,
        "purvahna": (sr, sr + 0.4 * dinamana),
        "madhyahna": (sr + 0.4 * dinamana, sr + 0.6 * dinamana),
        "aparahna": (sr + 0.6 * dinamana, sr + 0.8 * dinamana),
        "nishitha": (ss + 0.4667 * ratrimana, ss + 0.5333 * ratrimana),
    }


def overlap(a1: float, a2: float, b1: float, b2: float) -> float:
    return max(0.0, min(a2, b2) - max(a1, b1))


def pick_festival_date(t_start: float, t_end: float, rule: str) -> datetime.date:
    d0 = jd_to_ist_date(t_start) - datetime.timedelta(days=1)
    candidates = [d0 + datetime.timedelta(days=i) for i in range(4)]

    if rule == "sunrise":
        for d in candidates:
            sr = day_kalas(d)["sunrise"]
            if t_start <= sr < t_end:
                return d
        return max(
            candidates,
            key=lambda d: overlap(
                t_start, t_end, day_kalas(d)["sunrise"], day_kalas(d)["sunset"]
            ),
        )

    return max(
        candidates,
        key=lambda d: overlap(t_start, t_end, *day_kalas(d)[rule]),
    )


def build_festivals_map(start_year: int, end_year: int, days):
    """Map datetime.date -> list of {'bn', 'en', 'kind'} festival records."""
    range_start = datetime.date(start_year, 1, 1)
    range_end = datetime.date(end_year, 12, 31)
    fmap = {}

    def add_entry(d: datetime.date, bn: str, en: str, kind: str):
        if not (range_start <= d <= range_end):
            return
        bucket = fmap.setdefault(d, [])
        if not any(item["en"] == en for item in bucket):
            bucket.append({"bn": bn, "en": en, "kind": kind})

    # 1. Solar West Bengal festivals
    for day in days:
        d = day["date"]
        rashi = day["rashi"]
        if rashi == 8 and day["is_last"]:
            add_entry(d, "পৌষ সংক্রান্তি", "Poush Sankranti", "festival")
        elif rashi == 11 and day["is_last"]:
            add_entry(d, "চৈত্র সংক্রান্তি", "Chaitra Sankranti", "festival")
        elif rashi == 0 and day["bn_day"] == 1:
            add_entry(d, "পহেলা বৈশাখ", "Pohela Boishakh", "festival")
        elif rashi == 0 and day["bn_day"] == 25:
            add_entry(d, "রবীন্দ্র জয়ন্তী", "Rabindra Jayanti", "festival")
        elif rashi == 4 and day["is_last"]:
            add_entry(d, "বিশ্বকর্মা পূজা", "Vishwakarma Puja", "festival")

    # 2. Lunar West Bengal festivals (Amanta months; Adhika Masa skipped for annual pujas)
    new_moons = find_new_moons(range_start, range_end)
    for i in range(len(new_moons) - 1):
        nm0, nm1 = new_moons[i], new_moons[i + 1]
        r0 = int(math.floor(sidereal_sun_lon(nm0) / 30.0))
        r1 = int(math.floor(sidereal_sun_lon(nm1) / 30.0))
        is_adhika = (r0 == r1)
        amanta_month = (r0 + 1) % 12

        if not is_adhika:
            for fm, ft, rule, bn, en in WB_LUNAR_FESTIVALS:
                if fm == amanta_month:
                    ts, te = find_tithi_window(nm0, nm1, ft)
                    fdate = pick_festival_date(ts, te, rule)
                    kind = (
                        "purnima_fest"
                        if ft == 15
                        else ("amavasya_fest" if ft == 30 else "festival")
                    )
                    add_entry(fdate, bn, en, kind)

        # 3. Optional Purnima, Amavasya, and Ekadashi markers
        if INCLUDE_TITHI_MARKERS:
            markers = [
                (11, "একাদশী", "Ekadashi", None),
                (15, "পূর্ণিমা", "Purnima", "purnima_fest"),
                (26, "একাদশী", "Ekadashi", None),
                (30, "অমাবস্যা", "Amavasya", "amavasya_fest"),
            ]
            for ft, bn, en, skip_kind in markers:
                ts, te = find_tithi_window(nm0, nm1, ft)
                mdate = pick_festival_date(ts, te, "sunrise")
                existing = fmap.get(mdate, [])
                if skip_kind and any(x["kind"] == skip_kind for x in existing):
                    continue
                add_entry(mdate, bn, en, "tithi")

    return fmap


def escape_ics(text: str) -> str:
    """Escape TEXT values strictly per RFC 5545 (required by Apple Calendar)."""
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def fold_ics_line(line: str, limit: int = 75) -> str:
    """Fold content lines to <= 75 UTF-8 octets per RFC 5545."""
    if len(line.encode("utf-8")) <= limit:
        return line
    chunks, cur, cur_len = [], "", 0
    for ch in line:
        ch_len = len(ch.encode("utf-8"))
        if cur_len + ch_len > limit:
            chunks.append(cur)
            cur = " " + ch
            cur_len = 1 + ch_len
        else:
            cur += ch
            cur_len += ch_len
    if cur:
        chunks.append(cur)
    return "\r\n".join(chunks)


def write_ics(path: str, cal_name: str, cal_color: str, uid_prefix: str, events):
    dtstamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Siliguri West Bengal Bengali Calendar Feed//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{escape_ics(cal_name)}",
        "X-WR-TIMEZONE:Asia/Kolkata",
        f"X-APPLE-CALENDAR-COLOR:{cal_color}",
        "REFRESH-INTERVAL;VALUE=DURATION:P1W",
        "X-PUBLISHED-TTL:P1W",
    ]

    for g_date, summary, desc in events:
        next_date = g_date + datetime.timedelta(days=1)
        dtstart = g_date.strftime("%Y%m%d")
        dtend = next_date.strftime("%Y%m%d")
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid_prefix}-{dtstart}@siliguri-bengali-calendar",
            f"DTSTAMP:{dtstamp}",
            f"DTSTART;VALUE=DATE:{dtstart}",
            f"DTEND;VALUE=DATE:{dtend}",
            f"SUMMARY:{escape_ics(summary)}",
            f"DESCRIPTION:{escape_ics(desc)}",
            "TRANSP:TRANSPARENT",
            "STATUS:CONFIRMED",
            "END:VEVENT",
        ])

    lines.append("END:VCALENDAR")
    content = "\r\n".join(fold_ics_line(line) for line in lines) + "\r\n"
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(content)


def build_event_lists(days, fmap, english: bool):
    date_events = []
    fest_events = []
    combined_events = []

    for item in days:
        d = item["date"]
        bn_d = to_bn(item["bn_day"])
        bn_y = to_bn(item["bangabda"])
        base_label = (
            f"{item['bn_day']} {item['en_month']}"
            if english
            else f"{bn_d} {item['bn_month']}"
        )
        base_desc = (
            f"{bn_d} {item['bn_month']} {bn_y} বঙ্গাব্দ\n"
            f"{item['bn_day']} {item['en_month']} {item['bangabda']} (Siliguri, West Bengal)"
        )

        day_fests = fmap.get(d, [])
        fest_labels = [f["en"] if english else f["bn"] for f in day_fests]
        fest_detail = ", ".join(f"{f['bn']} ({f['en']})" for f in day_fests)

        # 1. Dates-only feed
        date_events.append((d, base_label, base_desc))

        # 2. Festivals-only feed
        if day_fests:
            fest_summary = " · ".join(fest_labels)
            fest_desc = f"{fest_detail}\n{base_desc}"
            fest_events.append((d, fest_summary, fest_desc))

        # 3. Combined feed (dates + festivals)
        if day_fests:
            comb_summary = f"{base_label} · {', '.join(fest_labels)}"
            comb_desc = f"{base_desc}\nFestivals: {fest_detail}"
        else:
            comb_summary = base_label
            comb_desc = base_desc
        combined_events.append((d, comb_summary, comb_desc))

    return date_events, fest_events, combined_events


def main():
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    os.makedirs("_site", exist_ok=True)

    now_ist = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    )
    start_year = now_ist.year - 1
    end_year = now_ist.year + 5

    days = build_days(start_year, end_year)
    fmap = build_festivals_map(start_year, end_year, days)

    bn_dates, bn_fests, bn_comb = build_event_lists(days, fmap, english=False)
    en_dates, en_fests, en_comb = build_event_lists(days, fmap, english=True)

    # Bengali script feeds
    write_ics("_site/bengali-calendar.ics", "Bengali Calendar (Siliguri)", "#6E7781", "slg-bn-date", bn_dates)
    write_ics("_site/bengali-festivals.ics", "Bengali Festivals (Siliguri)", "#D9463E", "slg-bn-fest", bn_fests)
    write_ics("_site/bengali-combined.ics", "Bengali Calendar & Festivals", "#2563EB", "slg-bn-comb", bn_comb)

    # English script feeds
    write_ics("_site/bengali-calendar-en.ics", "Bengali Calendar (Siliguri - EN)", "#6E7781", "slg-en-date", en_dates)
    write_ics("_site/bengali-festivals-en.ics", "Bengali Festivals (Siliguri - EN)", "#D9463E", "slg-en-fest", en_fests)
    write_ics("_site/bengali-combined-en.ics", "Bengali Calendar & Festivals (EN)", "#2563EB", "slg-en-comb", en_comb)

    index_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Siliguri Bengali Calendar ICS Feeds</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, system-ui, sans-serif; max-width: 680px; margin: 2.5rem auto; padding: 0 1rem; line-height: 1.5; color: #1f2937; }}
    h1 {{ margin-bottom: 0.25rem; }}
    .meta {{ color: #6b7280; margin-top: 0; }}
    .card {{ border: 1px solid #e5e7eb; border-radius: 10px; padding: 1rem 1.25rem; margin: 1rem 0; }}
    .row {{ display: flex; justify-content: space-between; align-items: center; gap: 0.75rem; padding: 0.5rem 0; border-bottom: 1px solid #f3f4f6; flex-wrap: wrap; }}
    .row:last-child {{ border-bottom: none; }}
    a.btn {{ display: inline-block; background: #111827; color: #fff; text-decoration: none; padding: 0.35rem 0.75rem; border-radius: 6px; font-size: 0.875rem; }}
    a.raw {{ color: #4b5563; font-size: 0.85rem; margin-left: 0.5rem; }}
  </style>
</head>
<body>
  <h1>Bengali Calendar Feeds (Siliguri, WB)</h1>
  <p class="meta">Bishuddha Siddhanta &middot; Rolling range <strong>{start_year}&ndash;{end_year}</strong> ({len(days)} days, {len(bn_fests)} festival/tithi days) &middot; Updated {now_ist.strftime("%Y-%m-%d %H:%M IST")}</p>

  <div class="card">
    <h3>Bengali Script (বাংলা)</h3>
    <div class="row">
      <div><strong>Daily Dates Only</strong> (১৬ পৌষ)</div>
      <div><a class="btn apple-sub" data-file="bengali-calendar.ics" href="bengali-calendar.ics">Subscribe in Apple Calendar</a><a class="raw" href="bengali-calendar.ics">.ics</a></div>
    </div>
    <div class="row">
      <div><strong>West Bengal Festivals</strong> (দুর্গা পূজা, কালী পূজা...)</div>
      <div><a class="btn apple-sub" data-file="bengali-festivals.ics" href="bengali-festivals.ics">Subscribe in Apple Calendar</a><a class="raw" href="bengali-festivals.ics">.ics</a></div>
    </div>
    <div class="row">
      <div><strong>Combined (Dates + Festivals)</strong></div>
      <div><a class="btn apple-sub" data-file="bengali-combined.ics" href="bengali-combined.ics">Subscribe in Apple Calendar</a><a class="raw" href="bengali-combined.ics">.ics</a></div>
    </div>
  </div>

  <div class="card">
    <h3>English Script</h3>
    <div class="row">
      <div><strong>Daily Dates Only</strong> (16 Poush)</div>
      <div><a class="btn apple-sub" data-file="bengali-calendar-en.ics" href="bengali-calendar-en.ics">Subscribe in Apple Calendar</a><a class="raw" href="bengali-calendar-en.ics">.ics</a></div>
    </div>
    <div class="row">
      <div><strong>West Bengal Festivals</strong> (Durga Puja, Kali Puja...)</div>
      <div><a class="btn apple-sub" data-file="bengali-festivals-en.ics" href="bengali-festivals-en.ics">Subscribe in Apple Calendar</a><a class="raw" href="bengali-festivals-en.ics">.ics</a></div>
    </div>
    <div class="row">
      <div><strong>Combined (Dates + Festivals)</strong></div>
      <div><a class="btn apple-sub" data-file="bengali-combined-en.ics" href="bengali-combined-en.ics">Subscribe in Apple Calendar</a><a class="raw" href="bengali-combined-en.ics">.ics</a></div>
    </div>
  </div>

  <script>
    const base = window.location.host + window.location.pathname.replace(/[^/]*$/, "");
    document.querySelectorAll("a.apple-sub").forEach((el) => {{
      el.href = "webcal://" + base + el.dataset.file;
    }});
  </script>
</body>
</html>
"""
    with open("_site/index.html", "w", encoding="utf-8") as f:
        f.write(index_html)

    print(
        f"Generated {len(days)} days and {len(bn_fests)} festival/tithi entries "
        f"({start_year}-{end_year}) for Siliguri into _site/"
    )


if __name__ == "__main__":
    main()
