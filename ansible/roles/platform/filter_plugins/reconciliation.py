"""Elapsed time budgets shared by the localhost reconciliation tasks."""

from time import monotonic

from ansible.errors import AnsibleFilterError


def deadline(seconds):
    return monotonic() + int(seconds)


def remaining(end):
    return max(0, float(end) - monotonic())


def request_timeout(end):
    seconds = int(remaining(end))
    if seconds < 1:
        # Ansible uses zero to disable the timeout.
        raise AnsibleFilterError("Reconciliation deadline expired")
    return min(15, seconds)


def retry_exhausted(end):
    # Ansible fixes the task timeout across retries. Reserve both the sleep
    # and a full request rather than starting an attempt that could overrun.
    return remaining(end) < 5 + 15


class FilterModule:
    def filters(self):
        return {
            "platform_deadline": deadline,
            "platform_remaining": remaining,
            "platform_request_timeout": request_timeout,
            "platform_retry_exhausted": retry_exhausted,
        }
