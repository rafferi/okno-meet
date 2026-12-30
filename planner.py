"""Find common meeting starts on a 15-minute UTC grid."""

import argparse
import json
import re
from datetime import UTC, date, datetime, time, timedelta, timezone
from html import escape
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

STEP = timedelta(minutes=15)


def interval(day, start, end, zone):
    def parse(value):
        if not re.fullmatch(r"\d\d:\d\d", value):
            raise ValueError("Время задаётся в формате ЧЧ:ММ")
        return datetime.combine(day, time.fromisoformat(value), zone).astimezone(UTC)

    left, right = parse(start), parse(end)
    if left >= right:
        raise ValueError("Конец интервала должен быть позже начала")
    return left, right


def schedules(data):
    days = sorted({date.fromisoformat(day) for day in data["days"]})
    if not days or not data["people"] or not data["title"].strip():
        raise ValueError("Нужны даты, участники и название")
    calendars = {}
    for person in data["people"]:
        name = person["name"].strip()
        if not name or name in calendars:
            raise ValueError("Имена должны быть непустыми и уникальными")
        label = person["zone"]
        if not re.fullmatch(r"UTC[+-]\d{1,2}", label):
            raise ValueError("Укажите смещение, например UTC+3")
        offset = int(label[3:])
        if not -12 <= offset <= 14:
            raise ValueError("Смещение вне диапазона UTC−12…UTC+14")
        zone = timezone(timedelta(hours=offset))
        shifts = [interval(day, *person["work"], zone) for day in days]
        busy = [
            interval(date.fromisoformat(d), a, b, zone) for d, a, b in person["busy"]
        ]
        calendars[name] = (label, zone, shifts, busy)
    return calendars


def find_slots(calendars, minutes):
    if not 1 <= minutes <= 1440:
        raise ValueError("Длительность должна быть от 1 до 1440 минут")
    duration = timedelta(minutes=minutes)
    common = None
    for _, _, shifts, busy in calendars.values():
        available = {}
        for left, right in shifts:
            start = left + (-(left - left.replace(hour=0, minute=0)) % STEP)
            while start + duration <= right:
                end = start + duration
                if not any(a < end and start < b for a, b in busy):
                    # Prefer the largest minimum margin from any shift boundary.
                    available[start] = min(start - left, right - end)
                start += STEP
        if common is None:
            common = available
        else:
            common = {
                t: min(score, available[t])
                for t, score in common.items()
                if t in available
            }
    return sorted(common, key=lambda t: (-common[t], t))


def calendar_event(title, start, end):
    def stamp(value):
        return value.strftime("%Y%m%dT%H%M%SZ")

    summary = title.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")
    summary = " ".join(summary.splitlines())
    uid = uuid5(NAMESPACE_URL, f"{title}/{start}/{end}")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Okno//Meet//RU",
        "BEGIN:VEVENT",
        f"UID:{uid}@okno",
        "DTSTAMP:" + stamp(datetime.now(UTC)),
        "DTSTART:" + stamp(start),
        "DTEND:" + stamp(end),
        "SUMMARY:" + summary,
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    folded = []
    for line in lines:
        part = ""
        for char in line:
            if len((part + char).encode()) > 75:
                folded.append(part)
                part = " "
            part += char
        folded.append(part)
    return "\r\n".join(folded) + "\r\n"


def report(data, minutes):
    calendars = schedules(data)
    slots = find_slots(calendars, minutes)
    options = "".join(
        f'<option value="{i}">{escape(n)} · {label}</option>'
        for i, (n, (label, *_)) in enumerate(calendars.items())
    )
    rows = []
    for index, start in enumerate(slots):
        end = start + timedelta(minutes=minutes)
        times = []
        for name, (_, zone, *_) in calendars.items():
            local = start.astimezone(zone)
            finish = end.astimezone(zone)
            times.append(
                f'<span data-day="{local:%d.%m.%Y}">{escape(name)} '
                f"<b>{local:%H:%M}–{finish:%H:%M}</b></span>"
            )
        event = calendar_event(data["title"], start, end)
        rows.append(
            f"<article><strong>{'★ Лучший вариант' if not index else ''}</strong>"
            "<h2></h2><div>" + "".join(times) + "</div>"
            f'<button data-ics="{escape(event)}">В календарь ↓</button></article>'
        )
    template = Path(__file__).with_name("report.html").read_text(encoding="utf-8")
    fields = {
        "minutes": str(minutes),
        "count": str(len(rows)),
        "options": options,
        "rows": "".join(rows),
        "title": escape(data["title"]),
    }
    return re.sub(r"\{\{(\w+)\}\}", lambda match: fields[match[1]], template)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--minutes", type=int, default=45)
    parser.add_argument("--output", type=Path, default=Path("dist/index.html"))
    args = parser.parse_args()
    try:
        result = report(
            json.loads(args.source.read_text(encoding="utf-8")), args.minutes
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(result, encoding="utf-8")
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as error:
        parser.error(str(error))
    print(f"Отчёт сохранён в {args.output}")


if __name__ == "__main__":
    main()
