#!/usr/bin/env bash
# Add a tenant with its people, or manage them, on a Kubernetes cluster (15.8c, TKS-08 to TKS-14).
#
# Usage: helm/bin/tenant.sh [-n <namespace>] [-r <release>] [--context <context>] <command> [arguments]
#
#   add <tenant> [--sample <name>] [--users atlas|all]
#                  make the tenant and <tenant>_atlas, its administrator; --users all adds <tenant>_steward and
#                  <tenant>_scientist; --sample loads that sample into a new tenant
#   user <tenant> add <username> [--role atlas|steward|scientist] [--email <address>]
#   user <tenant> remove <username>
#   admin <tenant> add|remove <username>
#   trust <tenant> on|off
#   samples        the samples you can name with --sample
#   list           the tenants, their state, trust and sample
#   remove <tenant>
#
#   -n <namespace>   the release's namespace (default: the context's)
#   -r <release>     the release's name (default: atlas)
#   --context <ctx>  the kubectl context (default: the current one)
#
# Each person the command makes gets a temporary password, printed once below: they set their own at the
# first sign-in (DD-701). Pass it on and keep no copy.
#
# The script runs the server's command `python -m aurelius_atlas_server.provisioning` once, as a Job made from
# the release's operators CronJob, which already holds what the command needs: the server's image and
# settings, the provisioning client's secret and the labels the store admits (DD-730). It needs kubectl and
# openssl alone. For `add` and `user add` it generates the passwords here, hands them to the Job in a Secret
# that lives only while the Job runs, and prints them on this terminal alone: never in the Job's output, the
# cluster's logs or Loki (DD-728). It deletes the Job and the Secret on every way out, Ctrl-C included.
#
# The release must serve tenancy (atlas-server.tenancy.enabled), or it has no operators CronJob.
set -euo pipefail

usage() {
    sed -n '3,20p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

NAMESPACE=""
RELEASE=atlas
CONTEXT=""
while (($#)); do
    case $1 in
        -n | --namespace)
            NAMESPACE=${2:?-n needs a namespace}
            shift 2
            ;;
        -r | --release)
            RELEASE=${2:?-r needs a release}
            shift 2
            ;;
        --context)
            CONTEXT=${2:?--context needs a context}
            shift 2
            ;;
        *) break ;;
    esac
done
if (($# == 0)); then
    usage
    exit 2
fi
for arg in "$@"; do
    if [[ $arg == --passwords-from || $arg == --passwords-from=* ]]; then
        echo "tenant.sh sets --passwords-from itself: leave it out" >&2
        exit 2
    fi
done

POLL=${TENANT_SCRIPT_POLL:-2}
TIMEOUT=${TENANT_SCRIPT_TIMEOUT:-1800}

KUBECTL=(kubectl)
[[ -z $CONTEXT ]] || KUBECTL+=(--context "$CONTEXT")
[[ -z $NAMESPACE ]] || KUBECTL+=(-n "$NAMESPACE")
kc() { "${KUBECTL[@]}" "$@"; }

# A JSON string of $1: the script has no jq, and arguments may hold quotes.
json_string() {
    local s=$1
    s=${s//\\/\\\\}
    s=${s//\"/\\\"}
    printf '"%s"' "$s"
}

# A password the realm's policy accepts (length 12, an upper and a lower case letter, a digit, a special
# character): 32 characters of base64, drawn again until each class is in it.
password() {
    local p
    while :; do
        p=$(openssl rand -base64 24)
        if [[ $p =~ [A-Z] && $p =~ [a-z] && $p =~ [0-9] && $p =~ [+/] ]]; then
            printf '%s' "$p"
            return
        fi
    done
}

# ── The operators CronJob (TKS-09) ───────────────────────────────────────
cronjob=$(kc get cronjob -l "app.kubernetes.io/name=atlas-server,app.kubernetes.io/instance=$RELEASE" \
    -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}' | grep -e '-operators$' | head -n 1 || true)
if [[ -z $cronjob ]]; then
    echo "No operators CronJob for the release $RELEASE${NAMESPACE:+ in $NAMESPACE}: is tenancy on" \
        "(atlas-server.tenancy.enabled)? Nothing was made." >&2
    exit 1
fi

# ── The users the command may make, and their passwords (TKS-11) ─────────
users=()
case $1 in
    add)
        if [[ -n ${2:-} && ${2:-} != -* ]]; then
            users=("$2_atlas")
            all=false
            for ((i = 3; i <= $#; i++)); do
                [[ ${!i} == --users=all ]] && all=true
                if [[ ${!i} == --users ]]; then
                    next=$((i + 1))
                    [[ ${!next:-} == all ]] && all=true
                fi
            done
            if $all; then users+=("$2_steward" "$2_scientist"); fi
        fi
        ;;
    user)
        if [[ ${3:-} == add && -n ${4:-} && ${4:-} != -* ]]; then users=("$4"); fi
        ;;
esac
declare -A passwords=()
for u in "${users[@]}"; do passwords[$u]=$(password); done

# ── The Job and its Secret, deleted on every way out (TKS-10, TKS-12) ────
job="${cronjob%-operators}-tenant-$(openssl rand -hex 3)"
# shellcheck disable=SC2329 # the EXIT trap calls it
cleanup() {
    kc delete job "$job" --ignore-not-found --wait=false > /dev/null 2>&1 || true
    if ((${#users[@]})); then kc delete secret "$job" --ignore-not-found > /dev/null 2>&1 || true; fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

command=(python -m aurelius_atlas_server.provisioning "$@")
if ((${#users[@]})); then
    # The passwords travel on stdin, never as an argument of a call.
    json="{"
    for u in "${users[@]}"; do json+="$(json_string "$u"): $(json_string "${passwords[$u]}"),"; done
    json="${json%,}}"
    printf '%s' "$json" | kc create secret generic "$job" --from-file=passwords.json=/dev/stdin > /dev/null
    kc label secret "$job" app.kubernetes.io/managed-by=tenant.sh > /dev/null
    command+=(--passwords-from /passwords/passwords.json)
fi

args=""
for a in "${command[@]}"; do args+="$(json_string "$a"),"; done
patch='[{"op":"replace","path":"/spec/template/spec/containers/0/command","value":['"${args%,}"']},'
patch+='{"op":"add","path":"/spec/backoffLimit","value":0}'
if ((${#users[@]})); then
    patch+=',{"op":"add","path":"/spec/template/spec/volumes/-","value":{"name":"passwords","secret":{"secretName":'"$(json_string "$job")"'}}}'
    patch+=',{"op":"add","path":"/spec/template/spec/containers/0/volumeMounts/-","value":{"name":"passwords","mountPath":"/passwords","readOnly":true}}'
fi
patch+=']'

kc create job "$job" --from="cronjob/$cronjob" --dry-run=client -o json |
    kc patch --local -f - --type=json -p "$patch" -o json |
    kc create -f - > /dev/null
echo "Running the command as the Job $job" >&2

# ── Wait, print, and exit with the command's code (TKS-10) ───────────────
started=$SECONDS
state=""
while :; do
    state=$(kc get job "$job" -o jsonpath='{.status.succeeded}/{.status.failed}')
    [[ $state == 1/* || $state == */1 ]] && break
    if ((SECONDS - started >= TIMEOUT)); then
        echo "The Job $job did not end within ${TIMEOUT}s" >&2
        exit 1
    fi
    sleep "$POLL"
done

output=$(kc logs "job/$job" 2>&1 || true)
printf '%s\n' "$output"

made=()
for u in "${users[@]}"; do
    if grep -qE "^[[:space:]]*$(printf '%s' "$u" | sed 's/[][\.*^$+?(){}|/]/\\&/g') \([a-z]+\): made$" <<< "$output"; then
        made+=("$u")
    fi
done
if ((${#made[@]})); then
    printf '\nTemporary passwords, shown once: pass each on and keep no copy.\n'
    for u in "${made[@]}"; do printf '  %s  %s\n' "$u" "${passwords[$u]}"; done
fi

code=$(kc get pods -l "job-name=$job" -o jsonpath='{.items[0].status.containerStatuses[0].state.terminated.exitCode}' 2> /dev/null || true)
if [[ $state == 1/* ]]; then
    exit 0
fi
exit "${code:-1}"
