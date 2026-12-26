// Test the stores/auth module.
import { createPinia, defineStore, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createActor, fromCallback, fromPromise, waitFor } from "xstate";

import { oAuthMachine } from "@/stores/auth";
import { useStoreMachine } from "@/use";

const VITE_OAUTH_CLIENT_ID = "oauth.ida.development";

const signedInMachine = (actors) =>
  oAuthMachine.provide({
    actors: {
      generateChallenge: fromPromise(async () => ({
        codeVerifier: "verifier",
        codeChallenge: "challenge",
      })),
      fetchAuthorization: fromPromise(async () => "code"),
      fetchTokens: fromPromise(async () => ({ idToken: "id-token" })),
      fetchUser: fromPromise(async () => ({ username: "editor" })),
      checkTokens: fromCallback(() => {}),
      ...actors,
    },
  });

const signIn = async (actor) => {
  actor.start();
  await waitFor(actor, (snapshot) => snapshot.matches({ no: "authenticate" }), { timeout: 1000 });
  actor.send({ type: "LOGIN" });
  await waitFor(actor, (snapshot) => snapshot.matches({ yes: "authorized" }), { timeout: 1000 });
};

describe("the auth store", () => {
  beforeEach(() => {
    vi.stubEnv("VITE_OAUTH_CLIENT_ID", VITE_OAUTH_CLIENT_ID);
    setActivePinia(createPinia());
  });

  it("initializes the auth store correctly for the PKCE flow", () => {
    const actor = createActor(oAuthMachine);
    actor.start();

    actor.subscribe((snapshot) => {
      expect(snapshot.value).toStrictEqual({ no: "authenticate" });
      expect(snapshot.context.clientId).toBe(VITE_OAUTH_CLIENT_ID);
      expect(snapshot.context.codeVerifier).not.toBeNull();
      expect(snapshot.context.codeChallenge).not.toBeNull();
    });
  });

  it("signs the editor out locally when a refresh and then the logout are refused", async () => {
    const actor = createActor(
      signedInMachine({
        fetchRefresh: fromCallback(({ sendBack }) => {
          sendBack({ type: "FAILED", error: { message: "Unable to refresh token" } });
        }),
        fetchLogout: fromPromise(async () => {
          throw new Error("Unable to logout");
        }),
      }),
    );
    await signIn(actor);

    actor.send({ type: "REFRESH" });
    const snapshot = await waitFor(actor, (s) => s.matches({ no: "reauthenticate" }), {
      timeout: 1000,
    });

    expect(snapshot.context.idToken).toBeNull();
    expect(snapshot.context.user).toBeNull();
  });

  it("initializes the auth store correctly via xstore", () => {
    const useAuthStore = defineStore(oAuthMachine.id, () => useStoreMachine(oAuthMachine));
    const store = useAuthStore();

    store.actor.subscribe((snapshot) => {
      expect(snapshot.value).toStrictEqual({ no: "authenticate" });
      expect(snapshot.context.clientId).toBe(VITE_OAUTH_CLIENT_ID);
      expect(snapshot.context.codeVerifier).not.toBeNull();
      expect(snapshot.context.codeChallenge).not.toBeNull();
    });
  });
});
