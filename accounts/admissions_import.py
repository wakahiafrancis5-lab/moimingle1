import csv, io, re
from .models import AdmissionRecord, normalize_adm

ALIASES = {
    "admission_number": {"admission_number", "admission", "admission_no", "admissionno", "admission_num", "adm_no", "adm", "regno", "reg_no", "reg", "registration_number", "registration_no"},
    "full_name": {"full_name", "fullname", "name", "names", "student_name", "student"},
    "course": {"course", "programme", "program", "programme_name"},
}
VALID = re.compile(r"^[A-Z0-9/\-\.]+$")


def _norm(h):
    return re.sub(r"[^a-z0-9]+", "_", h.lower()).strip("_")


def parse(raw: bytes):
    text = raw.decode("utf-8-sig", errors="replace")
    first = next((ln for ln in text.splitlines() if ln.strip()), "")
    delim = max(",;\t", key=first.count) if first else ","
    rows = [[c.strip() for c in r] for r in csv.reader(io.StringIO(text), delimiter=delim)]
    return [r for r in rows if any(r)]


def import_csv(raw: bytes, update=True):
    rows = parse(raw)
    res = {"added": 0, "updated": 0, "unchanged": 0, "dupes": 0, "invalid": [], "invalid_count": 0, "total": 0}
    if not rows:
        return res
    header = [_norm(c) for c in rows[0]]
    idx = {}
    for key, aliases in ALIASES.items():
        for i, h in enumerate(header):
            if h in aliases:
                idx[key] = i
                break
    if "admission_number" in idx:
        data, start = rows[1:], 2
    else:
        idx, data, start = {"admission_number": 0, "full_name": 1, "course": 2}, rows, 1

    def cell(r, key):
        i = idx.get(key)
        return r[i].strip() if i is not None and i < len(r) else ""

    existing = AdmissionRecord.objects.in_bulk(field_name="admission_number")
    seen, new, changed = set(), [], []
    for n, r in enumerate(data, start):
        adm = normalize_adm(cell(r, "admission_number"))
        if not adm:
            continue
        res["total"] += 1
        if "/" not in adm or len(adm) > 30 or not VALID.match(adm):
            res["invalid_count"] += 1
            if len(res["invalid"]) < 15:
                res["invalid"].append({"row": n, "value": adm[:40]})
            continue
        if adm in seen:
            res["dupes"] += 1
            continue
        seen.add(adm)
        name, course = cell(r, "full_name")[:150], cell(r, "course")[:120]
        rec = existing.get(adm)
        if rec is None:
            new.append(AdmissionRecord(admission_number=adm, full_name=name, course=course))
        elif update and ((name and name != rec.full_name) or (course and course != rec.course)):
            rec.full_name = name or rec.full_name
            rec.course = course or rec.course
            changed.append(rec)
        else:
            res["unchanged"] += 1
    if new:
        AdmissionRecord.objects.bulk_create(new, batch_size=200)
    if changed:
        AdmissionRecord.objects.bulk_update(changed, ["full_name", "course"], batch_size=200)
    res["added"], res["updated"] = len(new), len(changed)
    return res
