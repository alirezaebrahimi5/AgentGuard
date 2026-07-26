"use client";

/**
 * Holds a freshly generated API key for the length of the browsing session.
 *
 * Only a hash of the key is stored server-side, so the dashboard can never look one up —
 * a rotation is the single moment the plaintext exists. Keeping it here lets the SDK page
 * paste the real key into its examples instead of a `agk_…` placeholder the user has to
 * fix by hand, and lets Settings and the SDK page agree about what was just issued.
 *
 * Memory only, deliberately: localStorage or sessionStorage would leave a live credential
 * on disk for any script on the page to read. A refresh loses it, which is the correct
 * trade — the user was told to copy it.
 */

import { useEffect, useState } from "react";

let revealedKey: string | null = null;
const listeners = new Set<(key: string | null) => void>();

export function setRevealedKey(key: string | null): void {
  revealedKey = key;
  listeners.forEach((notify) => notify(key));
}

export function getRevealedKey(): string | null {
  return revealedKey;
}

/** Subscribe to the key revealed by the most recent rotation in this session. */
export function useRevealedKey(): string | null {
  const [key, setKey] = useState<string | null>(revealedKey);

  useEffect(() => {
    listeners.add(setKey);
    // A rotation on another page may have landed between render and subscribe.
    setKey(revealedKey);
    return () => {
      listeners.delete(setKey);
    };
  }, []);

  return key;
}
