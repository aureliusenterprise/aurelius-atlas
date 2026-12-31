import { Observable, catchError, defer, of, shareReplay, tap, throwError } from "rxjs";

type QueryEntry<T> = {
    observable?: Observable<T>;
    value?: T;
    hasValue: boolean;
};

/**
 * A small success cache with request coalescing. Entries are replaced as whole
 * objects: a response from an entry invalidated or cleared while in flight no
 * longer has a current entry to write back into.
 */
export class CachedQuery<T> {
    private readonly entries = new Map<string, QueryEntry<T>>();

    read(key: string, load: () => Observable<T>, onSuccess?: (value: T) => void): Observable<T> {
        const remembered = this.entries.get(key);
        if (remembered?.hasValue) {
            return of(remembered.value as T);
        }
        if (remembered?.observable !== undefined) {
            return remembered.observable;
        }

        const entry: QueryEntry<T> = { hasValue: false };
        this.entries.set(key, entry);
        const observable = defer(load).pipe(
            tap((value) => {
                if (this.entries.get(key) !== entry) {
                    return;
                }
                entry.value = value;
                entry.hasValue = true;
                onSuccess?.(value);
            }),
            catchError((error: unknown) => {
                if (this.entries.get(key) === entry) {
                    this.entries.delete(key);
                }
                return throwError(() => error);
            }),
            shareReplay({ bufferSize: 1, refCount: false }),
        );
        entry.observable = observable;

        return observable;
    }

    invalidate(key: string): void {
        this.entries.delete(key);
    }

    clear(): void {
        this.entries.clear();
    }
}
