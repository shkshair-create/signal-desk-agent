"""Bounded scan retry. Never retries rejected content or sends anything itself."""


def run_scan(scan):
    for attempt in range(2):
        try:
            status, draft = scan()
        except (OSError, TimeoutError):
            status, draft = 'scan_network_error', None
        if status not in ('no_fresh_sources', 'no_drafter', 'scan_network_error'):
            break
    return status, draft
