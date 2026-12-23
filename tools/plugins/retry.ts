export interface RetryOptions {
    readonly attempts?: number;
    readonly delaySeconds?: number;
    readonly label: string;
}

/**
 * Wrap a shell command in a bounded retry loop. Registries can fail a
 * just-accepted manifest with a transient 404 before Helm applies the tag.
 */
export function retryCommand(command: string, { attempts = 4, delaySeconds = 10, label }: RetryOptions): string {
    return (
        `{ attempt=1; while ! ${command}; do ` +
        `if [ "$attempt" -ge ${attempts} ]; then exit 1; fi; ` +
        `echo "::warning::${label} failed (attempt $attempt/${attempts}); ` +
        `retrying in $((attempt * ${delaySeconds}))s"; ` +
        `sleep $((attempt * ${delaySeconds})); attempt=$((attempt + 1)); ` +
        `done; }`
    );
}
