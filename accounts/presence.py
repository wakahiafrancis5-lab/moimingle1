"""In-process presence tracking (fine for one server process: localhost / single Railway instance)."""
CONNS = {}


def add(uid):
    CONNS[uid] = CONNS.get(uid, 0) + 1
    return CONNS[uid] == 1


def remove(uid):
    n = CONNS.get(uid, 0) - 1
    if n <= 0:
        CONNS.pop(uid, None)
        return True
    CONNS[uid] = n
    return False


def is_online(uid):
    return CONNS.get(uid, 0) > 0
