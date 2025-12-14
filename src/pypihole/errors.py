class PiHoleError(Exception):
    pass


class PiHoleAuthError(PiHoleError):
    pass


class PiHoleNotFoundError(PiHoleError):
    pass


class PiHoleConflictError(PiHoleError):
    pass

