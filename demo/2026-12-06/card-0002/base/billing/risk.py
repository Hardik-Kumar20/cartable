"""Stand-in for the risk-scoring service.

In production this is an HTTP call that takes 20 to 50 ms. Here it waits
for the same time and approves every event.
"""

import time


def screen(event):
    time.sleep(0.03)
    return True
