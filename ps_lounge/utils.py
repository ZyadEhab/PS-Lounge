import csv
import time


def get_current_time_str():
    return time.strftime("%Y-%m-%d %I:%M:%S %p")


def session_set(page, key, value):
    if hasattr(page.session, "set"):
        page.session.set(key, value)
    else:
        page.session.store.set(key, value)


def session_get(page, key):
    if hasattr(page.session, "get"):
        return page.session.get(key)
    return page.session.store.get(key)


def write_rows_to_csv(names, rows):
    filename = f"Shift_Report_{time.strftime('%Y%m%d_%H%M%S')}.csv"
    with open(filename, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(names)
        writer.writerows(rows)
    return filename
