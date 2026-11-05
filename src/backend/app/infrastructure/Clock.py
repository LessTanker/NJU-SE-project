import time


class Clock:
    def nowMilliseconds(self):
        return time.time_ns() // 1_000_000
