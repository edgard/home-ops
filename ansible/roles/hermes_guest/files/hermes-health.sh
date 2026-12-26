#!/bin/bash
set -euo pipefail

# Read only counters and status codes. Keep tokens and response bodies out of the report.
available() {
    stat -f -c '%a %b' "$1" | awk '$2 > 0 {printf "%.6f", $1 / $2}'
}

root=0
projects=0
gateway=0
if test -w /home/hermes; then root=$(available /); fi
if /usr/local/bin/hermes-check-projects && test -w /srv/projects; then
    projects=$(available /srv/projects)
fi
if systemctl --user is-active --quiet hermes-gateway.service; then
    code=$(curl -q --noproxy '*' -s --max-time 5 -o /dev/null -w '%{http_code}' http://127.0.0.1:9120/ || true)
    case "$code" in 200|302|303|307|308|401|403) gateway=1 ;; esac
fi
boot=$(awk '$1 == "btime" {print $2}' /proc/stat)
test "$boot" -gt 0

curl -q --noproxy '*' -fsS --max-time 10 -o /dev/null --data-binary @- \
    http://victoria-metrics.platform-system.svc.cluster.local:8428/api/v1/import/prometheus <<EOF
home_ops_hermes_boot_time_seconds{instance="hermes"} $boot
home_ops_hermes_gateway_up{instance="hermes"} $gateway
home_ops_hermes_filesystem_avail_ratio{instance="hermes",mountpoint="/"} $root
home_ops_hermes_filesystem_avail_ratio{instance="hermes",mountpoint="/srv/projects"} $projects
EOF
